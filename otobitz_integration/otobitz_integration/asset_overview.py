"""Aset Tetap page (page/asset_overview), ported from the auto_trust site (90159ab; user 2026-12-01: "dashboard assets samain"): the company's fixed assets in one view: what they cost, what is left of
it, the depreciation month by month (booked and to come), per category / location, the assets themselves and
what needs someone's action."""

import frappe
from frappe.utils import add_days, add_months, flt, get_first_day, getdate, today

ENDING_DAYS = 180  # an asset whose last depreciation falls within: "ends soon"


@frappe.whitelist()
def get_overview(location: str | None = None) -> dict:
	frappe.has_permission("Asset", "read", throw=True)
	company = frappe.defaults.get_user_default("Company")
	filters = {"company": company, "docstatus": ["<", 2], "status": ["not in", ["Sold", "Scrapped"]]}
	if location:
		filters["location"] = location
	assets = frappe.get_all(
		"Asset",
		filters,
		[
			"name", "asset_name", "asset_category", "location", "status", "docstatus", "purchase_date",
			"net_purchase_amount", "additional_asset_cost", "value_after_depreciation", "custodian",
			"opening_number_of_booked_depreciations",
		],
		order_by="value_after_depreciation desc",
	)
	submitted = [a for a in assets if a.docstatus == 1]
	schedules = _schedules([a.name for a in submitted])
	# each asset's life in months (its finance book)
	lives = {
		b.parent: b.total_number_of_depreciations * (b.frequency_of_depreciation or 1)
		for b in frappe.get_all(
			"Asset Finance Book",
			{"parent": ["in", [a.name for a in submitted] or [""]], "parenttype": "Asset"},
			["parent", "total_number_of_depreciations", "frequency_of_depreciation"],
		)
	}
	now = getdate(today())

	rows = []
	for a in submitted:
		gross = flt(a.net_purchase_amount) + flt(a.additional_asset_cost)
		plan = schedules.get(a.name, [])
		booked = [r for r in plan if r.journal_entry]
		end = plan[-1].schedule_date if plan else None
		rows.append({
			"name": a.name, "asset_name": a.asset_name, "category": a.asset_category, "location": a.location,
			"status": a.status, "purchase_date": a.purchase_date, "gross": gross,
			# months used: before the books (opening) and booked since
			"book": flt(a.value_after_depreciation), "life": lives.get(a.name) or len(plan),
			"life_used": (a.opening_number_of_booked_depreciations or 0) + len(booked), "end": end,
			# its own depreciation a month: the next month to book (a first month prorated is not its pace), else the last
			"monthly": _pace(plan),
		})

	gross = sum(r["gross"] for r in rows)
	book = sum(r["book"] for r in rows)
	return {
		"company": company,
		"as_of": now,
		"locations": frappe.get_all("Location", {"is_group": 0}, pluck="name", order_by="name"),
		"totals": {"gross": gross, "book": book, "depreciated": gross - book, "count": len(rows),
		           "drafts": len(assets) - len(submitted)},
		"months": _months(schedules, now),
		"by_category": _group(rows, "category"),
		"by_location": _group(rows, "location"),
		"assets": rows,
		"attention": _attention(rows, [a for a in assets if a.docstatus == 0], location, now),
	}


def _schedules(assets):
	"""{asset: its active schedule's rows, oldest first}"""
	if not assets:
		return {}
	parents = {
		s.name: s.asset
		for s in frappe.get_all("Asset Depreciation Schedule", {"asset": ["in", assets], "docstatus": 1, "status": "Active"}, ["name", "asset"])
	}
	out = {}
	for r in frappe.get_all(
		"Depreciation Schedule",
		{"parent": ["in", list(parents)], "parenttype": "Asset Depreciation Schedule"},
		["parent", "schedule_date", "depreciation_amount", "journal_entry"],
		order_by="schedule_date asc",
	):
		out.setdefault(parents[r.parent], []).append(r)
	return out


def _pace(plan):
	"""An asset's depreciation a month: its next unbooked month after the first, else its last booked"""
	rest = [r for r in plan if not r.journal_entry]
	pick = rest[1] if len(rest) > 1 and len(rest) == len(plan) else (rest[0] if rest else (plan[-1] if plan else None))
	return flt(pick.depreciation_amount) if pick else 0


def _months(schedules, now):
	"""The last 12 months and the next 3: what was booked, what is planned (every asset's together)"""
	start = get_first_day(add_months(now, -11))
	keys = [get_first_day(add_months(start, i)) for i in range(15)]
	months = {k: {"month": k, "booked": 0.0, "planned": 0.0} for k in keys}
	for plan in schedules.values():
		for r in plan:
			key = get_first_day(r.schedule_date)
			if key in months:
				months[key]["booked" if r.journal_entry else "planned"] += flt(r.depreciation_amount)
	current = get_first_day(now)
	return [dict(m, current=m["month"] == current) for m in months.values()]


def _group(rows, key):
	groups = {}
	for r in rows:
		g = groups.setdefault(r[key] or "—", {"name": r[key] or "—", "gross": 0.0, "book": 0.0, "count": 0})
		g["gross"] += r["gross"]
		g["book"] += r["book"]
		g["count"] += 1
	return sorted(groups.values(), key=lambda g: -g["book"])


def _attention(rows, drafts, location, now):
	"""What needs someone: out of order / under repair, ending soon, not submitted yet"""
	items = []
	repairs = {
		r.asset: r
		for r in frappe.get_all(
			"Asset Repair", {"docstatus": ["<", 2], "repair_status": "Pending"}, ["name", "asset", "failure_date", "description"]
		)
	}
	by_name = {r["name"]: r for r in rows}
	for asset, repair in repairs.items():
		r = by_name.get(asset)
		if not r:
			continue
		items.append({
			"kind": "repair", "asset": asset, "asset_name": r["asset_name"], "location": r["location"],
			"since": repair.failure_date, "note": (repair.description or "").strip(), "doctype": "Asset Repair", "docname": repair.name,
		})
	for r in rows:
		if r["status"] == "Out of Order" and r["name"] not in repairs:
			items.append({"kind": "broken", "asset": r["name"], "asset_name": r["asset_name"], "location": r["location"],
			              "doctype": "Asset", "docname": r["name"]})
		if r["end"] and getdate(r["end"]) <= getdate(add_days(now, ENDING_DAYS)):
			items.append({"kind": "ending", "asset": r["name"], "asset_name": r["asset_name"], "location": r["location"],
			              "since": r["end"], "doctype": "Asset", "docname": r["name"]})
	for d in drafts:
		items.append({"kind": "draft", "asset": d.name, "asset_name": d.asset_name, "location": d.location,
		              "since": d.purchase_date, "amount": flt(d.net_purchase_amount), "doctype": "Asset", "docname": d.name})
	return items


@frappe.whitelist()
def get_schedule(asset: str) -> dict:
	"""One asset's depreciation: what was booked before the books (opening), the months booked and those to come"""
	doc = frappe.get_doc("Asset", asset)
	doc.check_permission("read")
	plan = _schedules([asset]).get(asset, [])
	booked = [r for r in plan if r.journal_entry]
	rest = [r for r in plan if not r.journal_entry]
	gross = flt(doc.net_purchase_amount) + flt(doc.additional_asset_cost)
	return {
		"asset": asset,
		"asset_name": doc.asset_name,
		"gross": gross,
		"book": flt(doc.value_after_depreciation),
		"opening": {"months": doc.opening_number_of_booked_depreciations or 0, "amount": flt(doc.opening_accumulated_depreciation)},
		"booked": {"months": len(booked), "amount": sum(flt(r.depreciation_amount) for r in booked)},
		"rest": {"months": len(rest), "amount": sum(flt(r.depreciation_amount) for r in rest)},
		"start": plan[0].schedule_date if plan else None,
		"end": plan[-1].schedule_date if plan else None,
		"recent": [{"date": r.schedule_date, "amount": flt(r.depreciation_amount), "journal_entry": r.journal_entry} for r in booked[-3:]],
		"next": [{"date": r.schedule_date, "amount": flt(r.depreciation_amount)} for r in rest[:3]],
		"schedule": frappe.db.get_value("Asset Depreciation Schedule", {"asset": asset, "docstatus": 1, "status": "Active"}),
	}
