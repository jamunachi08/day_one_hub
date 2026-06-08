# Day One Hub

A Frappe/ERPNext employee-onboarding app. It orchestrates the full new-hire
journey (offer accepted -> day one -> first week) on top of ERPNext HR, and
keeps every department (HR, Manager, IT, Facilities/Security) working from a
single case record.

> Translated from a ServiceNow HRSD handover spec into native Frappe. The
> "background connection" to ERPNext is implemented with document hooks on the
> `Employee` doctype plus scheduled background jobs — no external middleware.

## What it gives you

| Concept (ServiceNow)        | Implementation (Frappe)                          |
| --------------------------- | ------------------------------------------------ |
| HRSD Lifecycle Event        | `Onboarding Case` + workflow + `Onboarding Task` |
| Scripted REST API (HRIS in) | whitelisted `push_new_hire()` endpoint           |
| RESTMessageV2 (fulfil. out) | background jobs in `tasks.py` (`notify_*` stubs) |
| Employee Center             | `/onboarding` portal page (New Hire Home)        |
| GlideRecordSecure           | Frappe ORM with role permissions                 |
| Activity sets / templates   | `Onboarding Template` + task rows                 |

## Install

```bash
# on your bench
bench get-app day_one_hub /path/to/day_one_hub      # or git url
bench --site yoursite.local install-app day_one_hub
bench --site yoursite.local migrate
```

## Background connection to ERPNext

1. **On new hire** — `Employee.after_insert` enqueues `create_case_for_employee`
   (so case creation never blocks the HR user saving the record).
2. **Hourly** — `sync_case_progress` recomputes % complete and readiness from
   task status; flips the case to *Ready for Day One* when all must-have tasks
   close.
3. **Daily** — `escalate_overdue_tasks` flags overdue/blocked tasks, raises SLA
   warnings, and posts outbound fulfilment notifications (`notify_*` stubs you
   wire to IAM / LMS / e-signature).
