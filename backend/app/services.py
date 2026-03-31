from datetime import datetime, timedelta, timezone

from .models import Lead


def branch_trial_state(branch):
    now = datetime.now(timezone.utc)
    trial_deadline = branch.trial_start_date + timedelta(hours=72)
    locked = now > trial_deadline and not branch.manual_unlock
    return {
        "hours_elapsed": round((now - branch.trial_start_date).total_seconds() / 3600, 2),
        "banner": "red" if locked else "orange",
        "lockout": locked,
    }


def ingest_gmb_leads(branch_id: int, count: int = 1):
    leads = []
    for _ in range(max(1, count)):
        leads.append(
            Lead(
                branch_id=branch_id,
                source="GMB",
                status="Warm",
                funnel_stage="TOFU",
            )
        )
    return leads
