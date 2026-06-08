app_name = "day_one_hub"
app_title = "Day One Hub"
app_publisher = "Neotec Integrated Solution"
app_description = "Employee onboarding orchestration for ERPNext"
app_email = "support@neotec.ai"
app_license = "MIT"

# --------------------------------------------------------------------------
# Background connection to ERPNext HR
# --------------------------------------------------------------------------
doc_events = {
    "Employee": {
        "after_insert": "day_one_hub.employee_hooks.on_employee_insert",
    },
}

scheduler_events = {
    "hourly": [
        "day_one_hub.tasks.sync_case_progress",
    ],
    "daily": [
        "day_one_hub.tasks.escalate_overdue_tasks",
    ],
}

# --------------------------------------------------------------------------
# New-hire facing portal page
# --------------------------------------------------------------------------
website_route_rules = [
    {"from_route": "/onboarding", "to_route": "onboarding"},
]

# Roles + sample template ship as fixtures on install
fixtures = [
    {"dt": "Role", "filters": [["name", "in", ["Day One Hub Agent"]]]},
]

# --------------------------------------------------------------------------
# After install: create role + a default onboarding template
# --------------------------------------------------------------------------
after_install = "day_one_hub.setup.after_install"
