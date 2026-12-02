"""PO / PI Approval Workflow: a submitted document's status is ERPNext's own (user 2026-12-01: "perbaiki").

The workflows (imogi_finance fixtures/workflow.json) set `status` on each submitted state ("To Receive and Bill" /
"Unpaid"). ERPNext works a submitted Purchase Order / Invoice's status out itself (received, billed, paid), and status
cannot be changed after submit: approving / rejecting a PO already received / billed or a PI already paid failed with
"Not allowed to change Status after submission" (the form's buttons and the Approval inbox alike). The forced status
is dropped from those states, after every migrate (the fixture may bring it back); the Draft state's is kept."""

import frappe

WORKFLOWS = ("PO Approval Workflow", "PI Approval Workflow")


def drop_forced_status():
	rows = frappe.get_all(
		"Workflow Document State",
		filters={"parent": ["in", WORKFLOWS], "parenttype": "Workflow", "doc_status": ["in", ["1", "2"]], "update_field": "status"},
		pluck="name",
	)
	for name in rows:
		frappe.db.set_value("Workflow Document State", name, {"update_field": None, "update_value": None}, update_modified=False)
	if rows:
		for workflow in WORKFLOWS:
			frappe.clear_document_cache("Workflow", workflow)
			frappe.clear_cache(doctype=frappe.db.get_value("Workflow", workflow, "document_type"))
		frappe.cache.delete_value("workflow")
	return len(rows)
