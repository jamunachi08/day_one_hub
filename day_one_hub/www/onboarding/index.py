import frappe
from frappe import _

no_cache = 1


def get_context(context):
    user = frappe.session.user
    if user == "Guest":
        frappe.throw(_("Please log in to view your onboarding."), frappe.PermissionError)

    employee = frappe.db.get_value("Employee", {"user_id": user}, "name")
    context.no_case = True
    if not employee:
        context.message = _("No employee record is linked to your account yet.")
        return context

    case = frappe.db.get_value("Onboarding Case", {"employee": employee}, "name")
    if not case:
        context.message = _("Your onboarding hasn't started yet. Check back soon.")
        return context

    doc = frappe.get_doc("Onboarding Case", case)
    context.no_case = False
    context.case = doc
    context.tasks = frappe.get_all(
        "Onboarding Task", filters={"onboarding_case": case},
        fields=["name", "subject", "category", "status", "priority",
                "due_date", "must_have"],
        order_by="due_date asc")
    context.my_tasks = [t for t in context.tasks if t.category == "New Hire"]
    return context
