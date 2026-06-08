import frappe
from frappe.model.document import Document
from frappe.utils import add_days, getdate, nowdate


class OnboardingCase(Document):
    def validate(self):
        self.recompute_summary()

    def on_update(self):
        # keep child task employee link in sync if employee changed
        pass

    # ------------------------------------------------------------------
    # Template -> tasks
    # ------------------------------------------------------------------
    def apply_template(self, template_name=None):
        """Generate Onboarding Task records from a template. Idempotent: skips
        if the case already has tasks."""
        template_name = template_name or self.template or self.resolve_template()
        if not template_name:
            frappe.msgprint("No matching onboarding template found.")
            return
        self.template = template_name

        if frappe.db.exists("Onboarding Task", {"onboarding_case": self.name}):
            return  # already provisioned

        template = frappe.get_doc("Onboarding Template", template_name)
        doj = getdate(self.date_of_joining or nowdate())
        for row in template.tasks:
            task = frappe.new_doc("Onboarding Task")
            task.update({
                "onboarding_case": self.name,
                "subject": row.subject,
                "category": row.category,
                "assigned_role": row.assigned_role,
                "priority": row.priority,
                "must_have": row.must_have,
                "due_date": add_days(doj, row.offset_days or 0),
            })
            task.insert(ignore_permissions=True)
        self.recompute_summary()
        self.db_update()

    def resolve_template(self):
        """Best-match active template by company/department/designation/branch."""
        filters = {"is_active": 1}
        ors = []
        for field, value in (
            ("department", self.department),
            ("designation", self.designation),
            ("branch", self.branch),
            ("company", self.company),
        ):
            if value:
                ors.append([field, "in", [value, ""]])
        rows = frappe.get_all("Onboarding Template", filters=filters,
                              or_filters=ors, pluck="name", limit=1)
        return rows[0] if rows else None

    # ------------------------------------------------------------------
    # Progress / readiness
    # ------------------------------------------------------------------
    def recompute_summary(self):
        tasks = frappe.get_all(
            "Onboarding Task", filters={"onboarding_case": self.name},
            fields=["status", "must_have"])
        total = len(tasks)
        done = sum(1 for t in tasks if t.status == "Completed")
        blocked = sum(1 for t in tasks if t.status == "Blocked")
        open_ = sum(1 for t in tasks if t.status in ("Open", "In Progress"))

        self.total_tasks = total
        self.completed_tasks = done
        self.blocked_tasks = blocked
        self.open_tasks = open_
        self.progress = round((done / total) * 100, 1) if total else 0

        must_have = [t for t in tasks if t.must_have]
        must_done = all(t.status == "Completed" for t in must_have) if must_have else False
        self.readiness = 1 if (total and must_done) else 0

        if self.status not in ("Cancelled", "Completed"):
            if total and done == total:
                self.status = "Completed"
            elif self.readiness:
                self.status = "Ready for Day One"
            elif blocked:
                self.status = "Blocked"
            elif done or open_ < total:
                self.status = "In Progress"
