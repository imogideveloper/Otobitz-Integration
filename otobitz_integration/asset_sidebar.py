"""The Assets sidebar's "Dashboard" opens the "Aset Tetap" page (page/asset_overview: book value, what needs action,
the depreciation month by month, per category / location, the assets), as the auto_trust site's sidebar.py
SIDEBAR_RELINKS (user 2026-12-01). ERPNext's standard "Asset" dashboard can't be laid out as this.

The "Assets" Workspace Sidebar is ERPNext's standard record, written again when ERPNext is updated, so this runs on
every migrate (after_migrate). Idempotent; only that one link changes. Not exported to ERPNext's files
(flags.in_import)."""

import frappe

SIDEBAR = "Assets"
LABEL = "Dashboard"
# (ERPNext's link type, its link): pointed to our page instead
THEIRS = [("Dashboard", "Asset"), ("Dashboard", "Aset")]
OUR_TYPE, OURS = "Page", "asset-overview"


def relink_asset_dashboard():
	if not frappe.db.exists("Workspace Sidebar", SIDEBAR) or not frappe.db.exists("Page", OURS):
		return
	doc = frappe.get_doc("Workspace Sidebar", SIDEBAR)
	changed = False
	for row in doc.items:
		if row.type == "Link" and row.label == LABEL and (row.link_type, row.link_to) in THEIRS:
			row.link_type, row.link_to = OUR_TYPE, OURS
			changed = True
	if not changed:
		return
	frappe.flags.in_import = True  # don't export to erpnext/workspace_sidebar in developer_mode
	try:
		doc.save(ignore_permissions=True)
	finally:
		frappe.flags.in_import = False
	frappe.clear_cache()
