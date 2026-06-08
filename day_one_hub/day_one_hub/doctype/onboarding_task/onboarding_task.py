import frappe
from frappe.model.document import Document
from frappe.utils import now_datetime


class OnboardingTask(Document):
    def validate(self):
        if self.status == "Completed" and not self.completed_on:
            self.completed_on = now_datetime()
        if self.status != "Completed":
            self.completed_on = None

    def on_update(self):
        # roll status changes up to the parent case (background-safe)
        if self.onboarding_case:
            case = frappe.get_doc("Onboarding Case", self.onboarding_case)
            case.recompute_summary()
            case.db_update()
