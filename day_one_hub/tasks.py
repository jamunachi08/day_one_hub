"""Scheduled background jobs (wired in hooks.py scheduler_events).

These are the Frappe stand-ins for ServiceNow Flow Designer schedules +
RESTMessageV2 outbound calls.
"""
import frappe
from frappe.utils import getdate, nowdate


def sync_case_progress():
    """Hourly: recompute progress/readiness on every live case."""
    cases = frappe.get_all(
        "Onboarding Case",
        filters={"status": ["not in", ["Completed", "Cancelled"]]},
        pluck="name")
    for name in cases:
        doc = frappe.get_doc("Onboarding Case", name)
        before = (doc.status, doc.readiness)
        doc.recompute_summary()
        doc.db_update()
        if (doc.status, doc.readiness) != before and doc.readiness:
            _notify_day_one_ready(doc)
    frappe.db.commit()


def escalate_overdue_tasks():
    """Daily: flag overdue must-have tasks, raise SLA warnings, fire outbound
    fulfilment notifications for still-open IT/Facilities/Security work."""
    today = getdate(nowdate())
    overdue = frappe.get_all(
        "Onboarding Task",
        filters={"status": ["in", ["Open", "In Progress"]],
                 "due_date": ["<", today]},
        fields=["name", "subject", "category", "assigned_role",
                "assigned_to", "onboarding_case", "must_have"])
    for t in overdue:
        recipient = t.assigned_to or _role_owner(t.assigned_role)
        if recipient:
            _create_todo(recipient, t)
        # outbound fulfilment ping (wire to your real systems)
        if t.category in ("IT", "Facilities", "Security"):
            notify_fulfilment_system(t.category, t.name, t.onboarding_case)
    frappe.db.commit()


# ---------------------------------------------------------------- helpers
def _role_owner(role):
    if not role:
        return None
    users = frappe.get_all("Has Role", filters={"role": role, "parenttype": "User"},
                           pluck="parent", limit=1)
    return users[0] if users else None


def _create_todo(user, task):
    if frappe.db.exists("ToDo", {"reference_type": "Onboarding Task",
                                 "reference_name": task.name, "allocated_to": user}):
        return
    frappe.get_doc({
        "doctype": "ToDo", "allocated_to": user, "priority": "High",
        "reference_type": "Onboarding Task", "reference_name": task.name,
        "description": f"Overdue onboarding task: {task.subject}",
    }).insert(ignore_permissions=True)


def _notify_day_one_ready(case):
    frappe.publish_realtime("day_one_ready", {"case": case.name})
    # TODO: email/Teams the manager + HR here.


# ---------------------------------------------------------------- outbound stubs
def notify_fulfilment_system(category, task, case):
    """Outbound RESTMessageV2 equivalent. Wire each branch to your real
    IAM / facilities / security / e-signature / LMS endpoint via requests."""
    # import requests
    # requests.post(ENDPOINTS[category], json={"task": task, "case": case}, timeout=10)
    frappe.logger("day_one_hub").info(
        f"[fulfilment] {category} -> task={task} case={case}")
