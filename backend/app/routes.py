from datetime import datetime, timezone
import os

from flask import Blueprint, jsonify, request

from .extensions import db
from .models import GymOwner, GymBranch, Lead, LeadFilter, WhatsAppMessage
from .services import branch_trial_state, ingest_gmb_leads

api = Blueprint("api", __name__)


def _admin_guard():
    token = request.headers.get("X-Admin-Token")
    if token != os.getenv("SUPER_ADMIN_TOKEN", "super-admin"):
        return jsonify({"error": "unauthorized"}), 401
    return None


def _branch_guard(branch):
    state = branch_trial_state(branch)
    if state["lockout"]:
        return jsonify({"error": "trial_expired", "banner": "red"}), 402
    return None


@api.post("/owners")
def create_owner():
    data = request.get_json(force=True)
    owner = GymOwner(email=data["email"], google_refresh_token=data.get("google_refresh_token"))
    db.session.add(owner)
    db.session.commit()
    return jsonify({"id": owner.id, "email": owner.email}), 201


@api.post("/branches")
def create_branch():
    data = request.get_json(force=True)
    branch = GymBranch(
        owner_id=data["owner_id"],
        name=data["name"],
        upi_id=data["upi_id"],
        trial_start_date=datetime.now(timezone.utc),
        is_active=True,
    )
    db.session.add(branch)
    db.session.commit()
    return jsonify({"id": branch.id, "name": branch.name, "upi_id": branch.upi_id}), 201


@api.get("/status/<int:branch_id>")
def branch_status(branch_id: int):
    branch = GymBranch.query.get_or_404(branch_id)
    return jsonify(branch_trial_state(branch))


@api.post("/integrations/gmb/pull/<int:branch_id>")
def gmb_pull(branch_id: int):
    branch = GymBranch.query.get_or_404(branch_id)
    blocked = _branch_guard(branch)
    if blocked:
        return blocked

    count = int(request.args.get("count", "1"))
    leads = ingest_gmb_leads(branch_id, count)
    db.session.add_all(leads)
    db.session.commit()
    return jsonify({"ingested": len(leads), "branch_id": branch_id})


@api.post("/webhooks/meta-ads")
def meta_ads_webhook():
    payload = request.get_json(force=True)
    branch = GymBranch.query.get_or_404(payload["branch_id"])
    blocked = _branch_guard(branch)
    if blocked:
        return blocked

    db.session.add(LeadFilter(branch_id=branch.id, payload=payload))
    db.session.add(
        Lead(
            branch_id=branch.id,
            source="Meta",
            status=payload.get("status", "Hot"),
            funnel_stage=payload.get("funnel_stage", "TOFU"),
        )
    )
    db.session.commit()
    return jsonify({"ok": True}), 202


@api.post("/webhooks/whatsapp")
def whatsapp_webhook():
    payload = request.get_json(force=True)
    branch = GymBranch.query.get_or_404(payload["branch_id"])
    db.session.add(
        WhatsAppMessage(
            branch_id=branch.id,
            sender=payload.get("sender", "unknown"),
            message=payload.get("message", ""),
        )
    )
    db.session.commit()
    return jsonify({"ok": True, "branch_id": branch.id}), 202


@api.post("/payments/verify")
def verify_payment():
    payload = request.get_json(force=True)
    branch = GymBranch.query.get_or_404(payload["branch_id"])
    if payload.get("upi_id") != branch.upi_id:
        return jsonify({"verified": False, "error": "upi_mismatch"}), 400

    branch.manual_unlock = True
    branch.is_active = True
    db.session.commit()
    return jsonify({"verified": True, "branch_id": branch.id})


@api.get("/branches/<int:branch_id>/funnel")
def funnel(branch_id: int):
    GymBranch.query.get_or_404(branch_id)
    rows = (
        db.session.query(Lead.funnel_stage, db.func.count(Lead.id))
        .filter(Lead.branch_id == branch_id)
        .group_by(Lead.funnel_stage)
        .all()
    )
    data = {"TOFU": 0, "MOFU": 0, "BOFU": 0}
    for stage, count in rows:
        data[stage] = count
    return jsonify(data)


@api.get("/admin/inspect")
def admin_inspect():
    blocked = _admin_guard()
    if blocked:
        return blocked

    owners = []
    total_leads = Lead.query.count()
    for owner in GymOwner.query.all():
        branches = []
        for branch in GymBranch.query.filter_by(owner_id=owner.id).all():
            status = branch_trial_state(branch)
            leads_count = Lead.query.filter_by(branch_id=branch.id).count()
            branches.append(
                {
                    "id": branch.id,
                    "name": branch.name,
                    "is_active": branch.is_active,
                    "manual_unlock": branch.manual_unlock,
                    "payment_status": "paid" if branch.manual_unlock else "pending",
                    "leads": leads_count,
                    "trial": status,
                }
            )
        owners.append({"id": owner.id, "email": owner.email, "branches": branches})

    return jsonify({"global_metrics": {"total_leads": total_leads}, "owners": owners})


@api.post("/admin/override-payment/<int:branch_id>")
def admin_override_payment(branch_id: int):
    blocked = _admin_guard()
    if blocked:
        return blocked

    branch = GymBranch.query.get_or_404(branch_id)
    branch.manual_unlock = True
    branch.is_active = True
    db.session.commit()
    return jsonify({"ok": True, "branch_id": branch.id})
