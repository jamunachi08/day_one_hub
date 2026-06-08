import frappe
from frappe.model.document import Document


class OnboardingTemplate(Document):
    def validate(self):
        if not self.tasks:
            frappe.msgprint("Add at least one task to this template.")
