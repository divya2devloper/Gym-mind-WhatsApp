from datetime import datetime, timedelta, timezone

from app import create_app
from app.extensions import db
from app.models import GymBranch, GymOwner


def make_branch(client):
    owner = client.post("/owners", json={"email": "owner@example.com"}).get_json()
    branch = client.post(
        "/branches",
        json={"owner_id": owner["id"], "name": "Main", "upi_id": "main@upi"},
    ).get_json()
    return owner, branch


def test_payment_verification_matches_branch_upi():
    app = create_app(testing=True)
    with app.test_client() as client:
        _, branch = make_branch(client)

        bad = client.post("/payments/verify", json={"branch_id": branch["id"], "upi_id": "wrong@upi"})
        assert bad.status_code == 400

        ok = client.post("/payments/verify", json={"branch_id": branch["id"], "upi_id": "main@upi"})
        assert ok.status_code == 200
        assert ok.get_json()["verified"] is True


def test_status_lockout_after_72_hours():
    app = create_app(testing=True)
    with app.app_context():
        owner = GymOwner(email="lock@example.com")
        db.session.add(owner)
        db.session.flush()
        branch = GymBranch(
            owner_id=owner.id,
            name="Expired",
            upi_id="expired@upi",
            trial_start_date=datetime.now(timezone.utc) - timedelta(hours=73),
        )
        db.session.add(branch)
        db.session.commit()
        branch_id = branch.id

    with app.test_client() as client:
        status = client.get(f"/status/{branch_id}")
        assert status.status_code == 200
        payload = status.get_json()
        assert payload["lockout"] is True
        assert payload["banner"] == "red"


def test_admin_inspect_protected_and_reports_metrics():
    app = create_app(testing=True)
    with app.test_client() as client:
        _, branch = make_branch(client)
        client.post("/integrations/gmb/pull/1")
        unauthorized = client.get("/admin/inspect")
        assert unauthorized.status_code == 401

        authorized = client.get("/admin/inspect", headers={"X-Admin-Token": "super-admin"})
        assert authorized.status_code == 200
        body = authorized.get_json()
        assert body["global_metrics"]["total_leads"] >= 1
        assert body["owners"][0]["branches"][0]["id"] == branch["id"]
