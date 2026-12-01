"""Menu "P&L per Cost Center" di sidebar "Financial Reports" bawaan ERPNext, tepat di bawah "Profit and Loss",
seperti di situs auto_trust (permintaan User 2026-12-01).

Sidebar "Financial Reports" adalah record standar ERPNext yang bisa ditulis ulang saat ERPNext diperbarui, jadi
dipasang ulang di setiap migrate (after_migrate). Idempoten; hanya menyisipkan satu baris, menu lain tidak diubah.
Tidak mengekspor ke file ERPNext (flags.in_import).
"""

import frappe

SIDEBAR = "Financial Reports"
AFTER = "Profit and Loss Statement"
REPORT = "Profit and Loss per Cost Center"
LABEL = "P&L per Cost Center"

FIELDS = (
	"type", "label", "link_to", "link_type", "icon", "child", "indent", "collapsible", "keep_closed",
	"show_arrow", "url", "filters", "route_options", "navigate_to_tab",
)


def ensure_pl_per_cost_center_link():
	if not frappe.db.exists("Workspace Sidebar", SIDEBAR) or not frappe.db.exists("Report", REPORT):
		return
	doc = frappe.get_doc("Workspace Sidebar", SIDEBAR)
	items = list(doc.items)
	if any(r.type == "Link" and r.link_type == "Report" and r.link_to == REPORT for r in items):
		return

	pos = next(
		(n + 1 for n, r in enumerate(items) if r.type == "Link" and r.link_type == "Report" and r.link_to == AFTER),
		None,
	)
	if pos is None:
		return  # susunan ERPNext berubah (tanpa Profit and Loss): jangan menebak posisi

	rows = [r.as_dict() for r in items]
	row = {f: rows[pos - 1].get(f) for f in FIELDS}
	row.update({"label": LABEL, "link_to": REPORT, "url": None, "filters": None, "route_options": None})
	rows.insert(pos, row)

	doc.set("items", [])
	for r in rows:
		doc.append("items", {f: r.get(f) for f in FIELDS})
	frappe.flags.in_import = True  # jangan ekspor ke file erpnext/workspace_sidebar saat developer_mode
	try:
		doc.save(ignore_permissions=True)
	finally:
		frappe.flags.in_import = False
	frappe.clear_cache()
