"""One-off: PO approval as Odoo (user 2026-12-02: "daniel aja").

Before c2b6911 every submitted PO - the OtoBitz-synced ones too - went to the Approval Setting's approvers
(prod: L1 Daniel, L2 Nur): ~1,900 POs stuck at Pending Approval, ~2,400 open ToDos. This puts it right:

1. Approval Setting purchase lines: level 1 only (level 2 / 3 approvers removed).
2. Synced POs (custom_otobitz_order_number set) Pending Approval: Approved, as a synced PO is now on submit;
   Confirmation Date = the PO's creation when empty.
3. Manual POs Pending Approval: still waiting on level 1 (Daniel) - levels 2 / 3 dropped from their route;
   one already past level 1 (Daniel approved, waiting on level 2): Approved.
4. Open approval ToDos of POs no longer waiting on that user: closed.

Dry run by default (counts only, nothing written):
	bench --site SITE execute otobitz_integration.po_approval_cleanup.run
	bench --site SITE execute otobitz_integration.po_approval_cleanup.run --kwargs "{'dry_run': 0}"
"""

import json

import frappe
from frappe.utils import cint, now_datetime

PURCHASE = "Purchase (RFQ/PO)"
LATER_LEVELS = (2, 3)


def run(dry_run=1):
	dry_run = cint(dry_run)
	report = {"dry_run": bool(dry_run)}

	# 1. Approval Setting purchase lines: level 1 only
	lines = frappe.get_all(
		"Approval Line",
		filters={"parenttype": "Approval Setting", "applies_to": PURCHASE},
		or_filters={"level_2_user": ["is", "set"], "level_3_user": ["is", "set"]},
		fields=["name", "parent", "level_1_user", "level_2_user", "level_3_user"],
	)
	report["setting_lines_trimmed"] = [f"{l.parent}: keep L1 {l.level_1_user}, drop {l.level_2_user or ''} {l.level_3_user or ''}".strip() for l in lines]

	pending = frappe.get_all(
		"Purchase Order",
		filters={"docstatus": 1, "approval_status": "Pending Approval"},
		fields=["name", "creation", "custom_otobitz_order_number", "current_level", "custom_confirmation_date"],
	)
	synced = [p for p in pending if p.custom_otobitz_order_number]
	manual = [p for p in pending if not p.custom_otobitz_order_number]
	past_level_1 = [p for p in manual if cint(p.current_level) > 1]
	waiting_level_1 = [p for p in manual if cint(p.current_level) <= 1]
	report.update(
		synced_to_approved=len(synced),
		manual_past_level_1_to_approved=len(past_level_1),
		manual_still_waiting_level_1=len(waiting_level_1),
		manual_still_waiting_level_1_names=[p.name for p in waiting_level_1][:50],
	)

	# 4. open approval ToDos no longer wanted: every PO's, except a manual PO's level-1 approver's
	keep = {(p.name, u) for p in waiting_level_1 for u in [frappe.db.get_value("Purchase Order", p.name, "level_1_user")] if u}
	todos = frappe.get_all(
		"ToDo",
		filters={"reference_type": "Purchase Order", "status": "Open", "description": ["like", "%Approve%"]},
		fields=["name", "reference_name", "allocated_to"],
	)
	to_close = [t for t in todos if (t.reference_name, t.allocated_to) not in keep]
	report.update(open_approval_todos=len(todos), todos_to_close=len(to_close), todos_kept=len(todos) - len(to_close))

	if dry_run:
		return report

	for l in lines:
		frappe.db.set_value(
			"Approval Line",
			l.name,
			{**{f"level_{n}_user": None for n in LATER_LEVELS}, **{f"level_{n}_{f}": 0 for n in LATER_LEVELS for f in ("min_amount", "max_amount")}},
			update_modified=False,
		)
	for p in synced:
		frappe.db.set_value(
			"Purchase Order",
			p.name,
			{"approval_status": "Approved", "current_level": 0, "custom_confirmation_date": p.custom_confirmation_date or p.creation},
			update_modified=False,
		)
	for p in past_level_1:
		frappe.db.set_value(
			"Purchase Order",
			p.name,
			{"approval_status": "Approved", "current_level": 0, "custom_confirmation_date": p.custom_confirmation_date or now_datetime()},
			update_modified=False,
		)
	for p in waiting_level_1:
		frappe.db.set_value("Purchase Order", p.name, {f"level_{n}_user": None for n in LATER_LEVELS}, update_modified=False)

	if to_close:
		frappe.db.sql("update `tabToDo` set status = 'Closed' where name in %(names)s", {"names": [t.name for t in to_close]})
		# the PO's "Assigned To" (_assign): the users still holding an open ToDo on it
		for po in {t.reference_name for t in to_close}:
			still = frappe.get_all("ToDo", filters={"reference_type": "Purchase Order", "reference_name": po, "status": "Open"}, pluck="allocated_to")
			frappe.db.set_value("Purchase Order", po, "_assign", json.dumps(sorted(set(still))), update_modified=False)

	frappe.db.commit()
	frappe.clear_cache(doctype="Approval Setting")
	return report
