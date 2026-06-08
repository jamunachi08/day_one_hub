"""Background connection to ERPNext HR.

`Employee.after_insert` is wired here via hooks.py. It enqueues case creation
so saving an Employee never blocks on onboarding provisioning — the ServiceNow
"lifecycle event auto-start", done the Frappe way.
"""
import frappe


def on_employee_insert(doc, method=None):
    """Fired by ERPNext when a new Employee is created."""
    # only orchestrate active / pending new hires
    if doc.status not in ("Active", None, ""):
        return
    if frappe.db.exists("Onboarding Case", {"employee": doc.name}):
        return
    frappe.enqueue(
        "day_one_hub.employee_hooks.create_case_for_employee",
        queue="default", employee=doc.name, source="Employee Hook",
        enqueue_after_commit=True,
    )


def create_case_for_employee(employee, source="Employee Hook", template=None):
    """Create + provision an onboarding case in the background."""
    if frappe.db.exists("Onboarding Case", {"employee": employee}):
        return frappe.db.get_value("Onboarding Case", {"employee": employee}, "name")

    case = frappe.new_doc("Onboarding Case")
    case.employee = employee
    case.source = source
    if template:
        case.template = template
    case.insert(ignore_permissions=True)
    case.apply_template(template)
    frappe.db.commit()
    return case.name
