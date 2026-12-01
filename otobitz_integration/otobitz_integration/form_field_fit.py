"""Ported from the auto_trust site's form_field_fit.py (90159ab; user 2026-12-01, Asset form "samain"). Form inputs as wide as what they hold (asset_form.js): a link to a small master is as wide as that master's
longest name; a big one (customers, items, addresses: values that can't be foreseen) keeps the column's width."""

import frappe
from frappe.query_builder.functions import Count, Length

SMALL_MASTER = 300  # records: more, and the link keeps the column's width


@frappe.whitelist()
def get_longest_names(doctypes: str | list) -> dict:
	"""{doctype: its longest record name} for the doctypes the user may read with at most SMALL_MASTER records
	(None for the others)."""
	out = {}
	for doctype in frappe.parse_json(doctypes) or []:
		out[doctype] = None
		if not frappe.db.exists("DocType", doctype):
			continue
		meta = frappe.get_meta(doctype)
		# a single or a virtual doctype (RQ Job, a Repost Accounting Ledger's job) has no table to measure
		if meta.issingle or meta.is_virtual:
			continue
		if not frappe.has_permission(doctype, "read"):
			continue
		table = frappe.qb.DocType(doctype)
		count = frappe.qb.from_(table).select(Count("*")).run()[0][0]
		if count > SMALL_MASTER:
			continue
		# (a link showing its record's title: the longest title, that is what it shows)
		shown = meta.title_field if meta.show_title_field_in_link and meta.title_field else "name"
		column = table[shown]
		row = frappe.qb.from_(table).select(column).orderby(Length(column), order=frappe.qb.desc).limit(1).run()
		out[doctype] = (row[0][0] or "") if row else ""
	return out


@frappe.whitelist()
def get_longest_values(doctype: str, fields: str | list) -> dict:
	"""{field: the longest value stored in it} for a form's text fields and its links to big masters (a value never
	stored yet: "")."""
	if not frappe.has_permission(doctype, "read"):
		return {}
	meta = frappe.get_meta(doctype)
	if meta.issingle or meta.istable:
		return {}
	table = frappe.qb.DocType(doctype)
	out = {}
	for fieldname in frappe.parse_json(fields) or []:
		df = meta.get_field(fieldname)
		if not df or df.fieldtype not in ("Data", "Link", "Dynamic Link") or df.is_virtual:
			continue
		# (a link showing its record's title, not the stored name: left the column's width)
		if df.fieldtype == "Link" and frappe.get_meta(df.options).show_title_field_in_link:
			continue
		column = table[fieldname]
		row = frappe.qb.from_(table).select(column).orderby(Length(column), order=frappe.qb.desc).limit(1).run()
		out[fieldname] = (row[0][0] or "") if row else ""
	return out
