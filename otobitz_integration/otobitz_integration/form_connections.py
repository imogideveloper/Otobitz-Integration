# Copyright (c) 2026, Otoexpert and contributors
# For license information, please see license.txt

"""When a document's connections began, for the Asset form's "Transaksi" menu (asset_form.js), as the auto_trust
site's form_connections.py (user 2026-12-01): the menu lists them in the order they began."""

import frappe
from frappe.desk.notifications import get_dynamic_link_filters


@frappe.whitelist()
def get_first_dates(doctype: str, name: str, linked: str | dict | None = None) -> dict:
	"""{connected doctype: when its first document linked to this one was made}"""
	doc = frappe.get_doc(doctype, name)
	doc.check_permission("read")
	links = doc.meta.get_dashboard_data()
	out = {}
	for link_doctype, names in (frappe.parse_json(linked) or {}).items():
		try:
			if names:
				filters = {"name": ["in", names]}
			else:
				fieldname = links.get("non_standard_fieldnames", {}).get(link_doctype, links.get("fieldname"))
				filters = {fieldname: name}
				filters.update(get_dynamic_link_filters(link_doctype, links, fieldname) or {})
			first = frappe.get_list(link_doctype, filters=filters, pluck="creation", order_by="creation asc", limit=1)
			if first:
				out[link_doctype] = first[0]
		except Exception:
			# not readable / not countable this way: left at the end
			continue
	return out
