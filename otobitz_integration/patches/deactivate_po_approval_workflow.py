"""PO approval moves to imogi_finance's Approval Setting (Purchase line, like Odoo's Approval Matrix: Pak Daniel
approves) - user 2026-12-02. The old PO Approval Workflow would make a second approval on top, so it is
deactivated (kept, not deleted: old POs keep their workflow_state). No-op without it."""

import frappe

WORKFLOW = "PO Approval Workflow"


def execute():
	if frappe.db.get_value("Workflow", WORKFLOW, "is_active"):
		frappe.db.set_value("Workflow", WORKFLOW, "is_active", 0, update_modified=False)
		frappe.clear_cache(doctype="Purchase Order")
		frappe.cache.delete_value("workflow")
