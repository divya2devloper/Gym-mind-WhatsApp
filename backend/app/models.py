from datetime import datetime, timezone

from .extensions import db


class GymOwner(db.Model):
    __tablename__ = "gym_owner"

    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(255), unique=True, nullable=False)
    google_refresh_token = db.Column(db.String(512), nullable=True)

    branches = db.relationship("GymBranch", backref="owner", lazy=True)


class GymBranch(db.Model):
    __tablename__ = "gym_branch"

    id = db.Column(db.Integer, primary_key=True)
    owner_id = db.Column(db.Integer, db.ForeignKey("gym_owner.id"), nullable=False)
    name = db.Column(db.String(255), nullable=False)
    upi_id = db.Column(db.String(255), nullable=False, unique=True)
    trial_start_date = db.Column(db.DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc))
    is_active = db.Column(db.Boolean, nullable=False, default=True)
    manual_unlock = db.Column(db.Boolean, nullable=False, default=False)


class Lead(db.Model):
    __tablename__ = "leads"

    id = db.Column(db.Integer, primary_key=True)
    branch_id = db.Column(db.Integer, db.ForeignKey("gym_branch.id"), nullable=False)
    source = db.Column(db.String(10), nullable=False)
    status = db.Column(db.String(10), nullable=False)
    funnel_stage = db.Column(db.String(10), nullable=False)


class LeadFilter(db.Model):
    __tablename__ = "leads_filter"

    id = db.Column(db.Integer, primary_key=True)
    branch_id = db.Column(db.Integer, db.ForeignKey("gym_branch.id"), nullable=False)
    payload = db.Column(db.JSON, nullable=False)


class WhatsAppMessage(db.Model):
    __tablename__ = "whatsapp_message"

    id = db.Column(db.Integer, primary_key=True)
    branch_id = db.Column(db.Integer, db.ForeignKey("gym_branch.id"), nullable=False)
    sender = db.Column(db.String(64), nullable=False)
    message = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc))
