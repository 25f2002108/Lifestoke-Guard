
from extensions import db
from models import AdminActivity


def log_admin_activity(
    actor_id,
    action,
    target_type=None,
    target_id=None,
    details=None
):
    """
    Record an administrative action.

    Call this within the same database transaction as the
    action being recorded.
    """

    activity = AdminActivity(
        actor_id=actor_id,
        action=action,
        target_type=target_type,
        target_id=target_id,
        details=details
    )

    db.session.add(activity)

    return activity
