import frappe

DEFAULT_TASKS = [
    # subject, category, role, priority, must_have, offset_days
    ("Send & sign offer letter", "Documents", "HR User", "High", 1, -7),
    ("Collect ID / Iqama / GOSI docs", "Documents", "HR User", "High", 1, -5),
    ("Create email & ERPNext user", "IT", "System Manager", "High", 1, -2),
    ("Provision laptop & software access", "IT", "System Manager", "High", 1, -1),
    ("Prepare desk / workspace", "Facilities", "Day One Hub Agent", "Medium", 1, -1),
    ("Issue building access / badge", "Security", "Day One Hub Agent", "High", 1, -1),
    ("Manager: confirm day-one readiness", "Manager", "HR Manager", "High", 1, -1),
    ("Assign role-based training", "Training", "HR User", "Medium", 0, 1),
    ("Complete profile & bank details", "New Hire", None, "Medium", 1, -3),
    ("First-week check-in", "HR", "HR User", "Low", 0, 5),
]


def after_install():
    _ensure_role("Day One Hub Agent")
    _ensure_default_template()
    frappe.db.commit()


def _ensure_role(role):
    if not frappe.db.exists("Role", role):
        frappe.get_doc({"doctype": "Role", "role_name": role,
                        "desk_access": 1}).insert(ignore_permissions=True)


def _ensure_default_template():
    name = "Standard Onboarding"
    if frappe.db.exists("Onboarding Template", name):
        return
    doc = frappe.new_doc("Onboarding Template")
    doc.template_name = name
    doc.is_active = 1
    for subject, cat, role, prio, must, off in DEFAULT_TASKS:
        doc.append("tasks", {
            "subject": subject, "category": cat, "assigned_role": role,
            "priority": prio, "must_have": must, "offset_days": off,
        })
    doc.insert(ignore_permissions=True)
