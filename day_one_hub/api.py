"""Whitelisted REST endpoints — the Frappe equivalent of ServiceNow Scripted
REST APIs. Reachable at:

    /api/method/day_one_hub.api.<function>

push_new_hire   -> inbound: external HRIS creates/triggers onboarding
update_task     -> status callback from a fulfilment system (IT/IAM/LMS/...)
get_case_status -> outbound read for dashboards / portal
"""
import frappe
from frappe import _


@frappe.whitelist()
def push_new_hire(employee=None, employee_data=None, template=None):
    """Inbound: an HRIS pushes a new hire.

    Pass either an existing `employee` (ID) or an `employee_data` dict to create
    one in ERPNext first. Returns the onboarding case name.
    """
    if isinstance(employee_data, str):
        employee_data = frappe.parse_json(employee_data)

    if not employee and employee_data:
        emp = frappe.new_doc("Employee")
        emp.update(employee_data)
        emp.insert(ignore_permissions=True)
        employee = emp.name

    if not employee:
        frappe.throw(_("Provide `employee` or `employee_data`."), frappe.ValidationError)

    from day_one_hub.employee_hooks import create_case_for_employee
    case = create_case_for_employee(employee, source="HRIS Push", template=template)
    return {"ok": True, "onboarding_case": case, "employee": employee}


@frappe.whitelist()
def update_task(task, status=None, notes=None):
    """Status callback from a fulfilment system. e.g. IAM posts back
    'Completed' once an account is provisioned."""
    doc = frappe.get_doc("Onboarding Task", task)
    if status:
        doc.status = status
    if notes:
        field = "blocker_notes" if status == "Blocked" else "completion_notes"
        setattr(doc, field, notes)
    doc.save(ignore_permissions=True)
    frappe.db.commit()
    return {"ok": True, "task": doc.name, "status": doc.status}


@frappe.whitelist()
def get_case_status(case=None, employee=None):
    """Outbound read for dashboards / portal."""
    if not case and employee:
        case = frappe.db.get_value("Onboarding Case", {"employee": employee}, "name")
    if not case:
        frappe.throw(_("Case not found."), frappe.DoesNotExistError)

    doc = frappe.get_doc("Onboarding Case", case)
    doc.check_permission("read")
    tasks = frappe.get_all(
        "Onboarding Task", filters={"onboarding_case": doc.name},
        fields=["name", "subject", "category", "status", "priority",
                "due_date", "must_have", "assigned_role"],
        order_by="due_date asc")
    return {
        "case": doc.name, "employee": doc.employee_name,
        "status": doc.status, "progress": doc.progress,
        "ready": bool(doc.readiness), "date_of_joining": str(doc.date_of_joining or ""),
        "summary": {"total": doc.total_tasks, "open": doc.open_tasks,
                    "blocked": doc.blocked_tasks, "completed": doc.completed_tasks},
        "tasks": tasks,
    }
