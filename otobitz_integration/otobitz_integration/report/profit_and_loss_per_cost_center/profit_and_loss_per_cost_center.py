import frappe
from frappe import _
from frappe.utils import add_months, flt, get_first_day, getdate

import erpnext
from erpnext.accounts.report.financial_statements import filter_accounts, filter_out_zero_value_rows

LOWEST_LEVEL = ("Per Cost Center", "Column per Cost Center", None, "")  # old value kept: saved filters
MONTHLY_SUMMARY = "Monthly Summary"


def execute(filters=None):
	"""The Profit and Loss Statement with a column per Cost Center, side by side, to compare them (branches,
	Head Office ...): the cost centers under the one picked (the company's root by default), at its next
	level (groups summed) or its lowest level, those without income / expense in the period left out.
	Monthly Summary view: a row per cost center and a column per month instead, of one figure (Net Profit,
	Total Income or Total Expense)."""
	filters = frappe._dict(filters or {})
	if filters.from_date > filters.to_date:
		frappe.throw(_("From Date must be before To Date"))

	cost_centers = get_cost_center_columns(filters)
	if filters.view == MONTHLY_SUMMARY:
		return get_monthly_summary(filters, cost_centers)

	balances = get_balances(filters, cost_centers)
	cost_centers = [cc for cc in cost_centers if any(key[1] == cc.fieldname for key in balances)]

	columns = get_columns(cost_centers)
	if not cost_centers:
		return columns, []
	data = get_data(filters, cost_centers, balances)
	return set_widths(columns, data), data


def get_cost_center_columns(filters):
	"""The columns: the cost centers under the one picked; several given (a list of cost centers),
	a column each (its cost centers summed)."""
	given = filters.cost_center
	if isinstance(given, str) and given.startswith("["):
		given = frappe.parse_json(given)
	if isinstance(given, (list, tuple)):
		given = [cc for cc in given if cc]
		if len(given) > 1:
			return several_columns(filters, given)
		given = given[0] if given else None
	selected = given or frappe.db.get_value(
		"Cost Center", {"company": filters.company, "is_group": 1, "parent_cost_center": ("in", ("", None))}
	)
	selected = frappe.db.get_value(
		"Cost Center", selected, ["name", "cost_center_name", "lft", "rgt", "is_group"], as_dict=True
	)
	if not selected:
		return []

	if not selected.is_group:
		cost_centers = [selected]
	elif filters.level in LOWEST_LEVEL:
		cost_centers = frappe.get_all(
			"Cost Center",
			filters={"lft": (">", selected.lft), "rgt": ("<", selected.rgt), "is_group": 0},
			fields=["name", "cost_center_name", "lft", "rgt"],
			order_by="lft",
		)
	else:
		cost_centers = frappe.get_all(
			"Cost Center",
			filters={"parent_cost_center": selected.name},
			fields=["name", "cost_center_name", "lft", "rgt"],
			order_by="lft",
		)

	for i, cc in enumerate(cost_centers):
		cc.fieldname = f"cost_center_{i}"
	filters.lft, filters.rgt = selected.lft, selected.rgt
	return cost_centers


def several_columns(filters, names):
	cost_centers = frappe.get_all(
		"Cost Center",
		filters={"name": ("in", names)},
		fields=["name", "cost_center_name", "lft", "rgt"],
		order_by="lft",
	)
	# one inside another: the outer one only (its entries counted once)
	cost_centers = [
		cc for cc in cost_centers if not any(o is not cc and o.lft < cc.lft and cc.rgt < o.rgt for o in cost_centers)
	]
	for i, cc in enumerate(cost_centers):
		cc.fieldname = f"cost_center_{i}"
	if cost_centers:
		filters.lft = min(cc.lft for cc in cost_centers)
		filters.rgt = max(cc.rgt for cc in cost_centers)
	return cost_centers


def get_balances(filters, cost_centers):
	"""{(account, column fieldname): debit - credit} of the income / expense accounts, each cost center's
	entries going to the column (cost center or group) it falls under."""
	if not cost_centers:
		return {}

	rows = frappe.db.sql(
		"""
		select gle.account, cc.lft, sum(gle.debit) - sum(gle.credit) as balance
		from `tabGL Entry` gle
		join `tabCost Center` cc on cc.name = gle.cost_center
		join `tabAccount` acc on acc.name = gle.account
		where gle.company = %(company)s
			and gle.is_cancelled = 0
			and gle.posting_date between %(from_date)s and %(to_date)s
			and gle.voucher_type != 'Period Closing Voucher'
			and acc.report_type = 'Profit and Loss'
			and cc.lft >= %(lft)s and cc.rgt <= %(rgt)s
		group by gle.account, cc.lft
		""",
		filters,
		as_dict=True,
	)

	balances = {}
	for row in rows:
		cc = next((cc for cc in cost_centers if cc.lft <= row.lft <= cc.rgt), None)
		if cc:
			key = (row.account, cc.fieldname)
			balances[key] = balances.get(key, 0.0) + flt(row.balance)
	return balances


def get_accounts(company):
	"""The income / expense accounts as a tree, the cost of goods sold (accounts of type Cost of Goods Sold and
	the groups holding only those) taken out of the expenses as a root of its own (section "COGS"), whatever
	its place in the chart, to show Gross Profit."""
	accounts = frappe.get_all(
		"Account",
		filters={"company": company, "root_type": ("in", ("Income", "Expense"))},
		fields=["name", "account_name", "account_number", "parent_account", "root_type", "account_type", "is_group", "lft", "rgt"],
		order_by="lft",
	)
	leaves = [a for a in accounts if not a.is_group]

	def cogs_only(account):
		under = [a for a in leaves if account.lft <= a.lft and a.rgt <= account.rgt]
		return bool(under) and all(a.account_type == "Cost of Goods Sold" for a in under)

	cogs = {a.name for a in accounts if a.root_type == "Expense" and cogs_only(a)}
	for account in accounts:
		account.section = "COGS" if account.name in cogs else account.root_type
		if account.name in cogs and account.parent_account not in cogs:
			account.parent_account = None
	return filter_accounts(accounts)


def account_label(account):
	return f"{account.account_number} - {account.account_name}" if account.account_number else account.account_name


def get_data(filters, cost_centers, balances):
	"""Income, Total Income, cost of goods sold, Gross Profit (and its margin), expenses, Total Expense, Net
	Profit (and its margin): a column per cost center, the Total first."""
	currency = erpnext.get_company_currency(filters.company)
	accounts, accounts_by_name, parent_children_map = get_accounts(filters.company)
	fieldnames = [cc.fieldname for cc in cost_centers]

	# income shown as credit - debit, expenses as debit - credit: both positive in the normal case
	for account in accounts:
		sign = -1 if account.root_type == "Income" else 1
		for fieldname in fieldnames:
			account[fieldname] = sign * balances.get((account.name, fieldname), 0.0)

	for account in reversed(accounts):
		parent = accounts_by_name.get(account.parent_account)
		if parent:
			for fieldname in fieldnames:
				parent[fieldname] += account[fieldname]

	rows = {"Income": [], "COGS": [], "Expense": []}
	for account in accounts:
		row = {
			"account": account.name,
			"account_name": account_label(account),
			"parent_account": account.parent_account,
			"indent": account.indent,
			"is_group": account.is_group,
			"currency": currency,
			"from_date": filters.from_date,
			"to_date": filters.to_date,
		}
		for fieldname in fieldnames:
			row[fieldname] = flt(account[fieldname], 3)
		row["total"] = sum(row[fieldname] for fieldname in fieldnames)
		row["has_value"] = any(row[fieldname] for fieldname in fieldnames)
		rows[account.section].append(row)

	totals = {
		section: {f: sum(a[f] for a in accounts if a.section == section and not a.parent_account) for f in fieldnames}
		for section in rows
	}
	gross = {f: totals["Income"][f] - totals["COGS"][f] for f in fieldnames}
	net = {f: gross[f] - totals["Expense"][f] for f in fieldnames}

	def summary_row(label, values, warn_if_negative=False):
		# quoted label in account too, as ERPNext's own total rows: the Excel export takes the Account column
		label = f"'{label}'"
		row = {"account": label, "account_name": label, "currency": currency, "warn_if_negative": warn_if_negative, **values}
		row["total"] = sum(values.values())
		return row

	def margin_row(label, values):
		# a percentage of the income, read by the formatter (is_percent)
		row = {f: (flt(values[f]) / totals["Income"][f] * 100 if totals["Income"][f] else None) for f in fieldnames}
		income = sum(totals["Income"].values())
		row["total"] = sum(values.values()) / income * 100 if income else None
		label = f"'{label}'"
		return {"account": label, "account_name": label, "is_percent": 1, "warn_if_negative": True, **row}

	data = filter_out_zero_value_rows(rows["Income"], parent_children_map)
	data.append(summary_row(_("Total Income"), totals["Income"]))
	cogs = filter_out_zero_value_rows(rows["COGS"], parent_children_map)
	if cogs:
		data += [{}, *cogs, summary_row(_("Total Cost of Goods Sold"), totals["COGS"])]
		data += [{}, summary_row(_("Gross Profit"), gross, warn_if_negative=True), margin_row(_("Gross Margin"), gross)]
	data += [{}, *filter_out_zero_value_rows(rows["Expense"], parent_children_map)]
	data.append(summary_row(_("Total Expense"), totals["Expense"]))
	data += [
		{},
		summary_row(_("Net Profit / Loss"), net, warn_if_negative=True),
		margin_row(_("Net Margin"), net),
	]
	return data


def amount_width(label, values):
	"""A column wide enough for its label and its widest figure (bold, no decimals, thousands separated), so
	neither is cut: px per character as the desk's font draws them."""

	def figure(value):
		text = f"{abs(flt(value)):,.0f}"
		return text.count(",") * 4.5 + (len(text) - text.count(",")) * 9 + (7 if flt(value) < 0 else 0)

	return int(max(90, len(label) * 8 + 32, max(map(figure, values), default=0) + 28))


def account_width(data):
	"""The Account column wide enough for the longest name at its depth (the tree's toggle and indent; group
	and total rows bold)."""

	def width(row):
		bold = row.get("is_group") or str(row.get("account", "")).startswith("'") or not row.get("indent")
		return len(row.get("account_name") or "") * (8 if bold else 7.7) + 20 * (row.get("indent") or 0) + 46

	return int(max([220, *(width(row) for row in data if row)]))


def set_widths(columns, data):
	for column in columns:
		if column.get("fieldtype") == "Float":
			column["width"] = amount_width(column["label"], [row.get(column["fieldname"]) for row in data if row and not row.get("is_percent")])
		elif column["fieldname"] == "account":
			column["width"] = account_width(data)
	return columns


def amount_column(fieldname, label):
	# a plain figure, no currency symbol nor decimals: the report is in the company's currency
	return {"fieldname": fieldname, "label": label, "fieldtype": "Float", "width": 120}


def get_columns(cost_centers):
	return [
		{"fieldname": "account", "label": _("Account"), "fieldtype": "Link", "options": "Account", "width": 300},
		{"fieldname": "currency", "label": _("Currency"), "fieldtype": "Link", "options": "Currency", "hidden": 1},
		amount_column("total", _("Total")),
		*(amount_column(cc.fieldname, cc.cost_center_name) for cc in cost_centers),
	]


def get_monthly_summary(filters, cost_centers):
	"""A column per month of the period. A row per cost center with the figure picked in filters.value (Net
	Profit, Total Income or Total Expense), opening on its income / expense accounts for that cost center;
	a Total row at the bottom."""
	months = []
	month = get_first_day(filters.from_date)
	while month <= getdate(filters.to_date):
		months.append(month)
		month = add_months(month, 1)
	fieldnames = [month.strftime("m_%Y_%m") for month in months]

	columns = [
		{"fieldname": "account", "label": _("Cost Center / Account"), "fieldtype": "Link", "options": "Account", "width": 320},
		{"fieldname": "currency", "label": _("Currency"), "fieldtype": "Link", "options": "Currency", "hidden": 1},
		amount_column("total", _("Total")),
		*(amount_column(fieldname, month.strftime("%b %Y")) for fieldname, month in zip(fieldnames, months)),
	]
	if not cost_centers:
		return columns, []

	rows = frappe.db.sql(
		"""
		select gle.account, cc.lft, date_format(gle.posting_date, 'm_%%Y_%%m') as month,
			sum(gle.debit) - sum(gle.credit) as balance
		from `tabGL Entry` gle
		join `tabCost Center` cc on cc.name = gle.cost_center
		join `tabAccount` acc on acc.name = gle.account
		where gle.company = %(company)s
			and gle.is_cancelled = 0
			and gle.posting_date between %(from_date)s and %(to_date)s
			and gle.voucher_type != 'Period Closing Voucher'
			and acc.report_type = 'Profit and Loss'
			and cc.lft >= %(lft)s and cc.rgt <= %(rgt)s
		group by gle.account, cc.lft, month
		""",
		filters,
		as_dict=True,
	)

	accounts, accounts_by_name, parent_children_map = get_accounts(filters.company)

	# {cost center column: {account: {month: amount}}}, income as credit - debit, expenses as debit - credit
	balances = {}
	for row in rows:
		cc = next((cc for cc in cost_centers if cc.lft <= row.lft <= cc.rgt), None)
		account = accounts_by_name.get(row.account)
		if not cc or not account or row.month not in fieldnames:
			continue
		sign = -1 if account.root_type == "Income" else 1
		by_month = balances.setdefault(cc.fieldname, {}).setdefault(row.account, {})
		by_month[row.month] = by_month.get(row.month, 0.0) + sign * flt(row.balance)

	currency = erpnext.get_company_currency(filters.company)
	common = {"currency": currency, "from_date": filters.from_date, "to_date": filters.to_date}
	data = []
	for cc in cost_centers:
		if cc.fieldname not in balances:
			continue

		values = {a.name: dict.fromkeys(fieldnames, 0.0) for a in accounts}
		for account, by_month in balances[cc.fieldname].items():
			for fieldname, amount in by_month.items():
				values[account][fieldname] += amount
		for account in reversed(accounts):
			if account.parent_account in values:
				for fieldname in fieldnames:
					values[account.parent_account][fieldname] += values[account.name][fieldname]

		totals = {
			root_type: {
				f: sum(values[a.name][f] for a in accounts if a.root_type == root_type and not a.parent_account)
				for f in fieldnames
			}
			for root_type in ("Income", "Expense")
		}
		if filters.value == "Total Income":
			figure = totals["Income"]
		elif filters.value == "Total Expense":
			figure = totals["Expense"]
		else:
			figure = {f: totals["Income"][f] - totals["Expense"][f] for f in fieldnames}

		cc_key = f"{cc.fieldname}:"
		data.append(
			{
				**common,
				**{f: flt(figure[f], 3) for f in fieldnames},
				"account": cc_key,
				"account_name": cc.cost_center_name,
				"cost_center": cc.name,
				"indent": 0,
				"is_group": 1,
				"warn_if_negative": True,
				"total": flt(sum(figure.values()), 3),
			}
		)

		account_rows = []
		for account in accounts:
			row = {f: flt(values[account.name][f], 3) for f in fieldnames}
			row.update(
				{
					"account": account.name,
					"account_name": account_label(account),
					"parent_account": account.parent_account,
					"indent": account.indent + 1,
					"is_group": account.is_group,
					"has_value": any(row[f] for f in fieldnames),
					"total": sum(row[f] for f in fieldnames),
				}
			)
			account_rows.append(row)

		# the same account under every cost center: keyed per cost center for the tree, the account kept
		# apart for the General Ledger link
		for row in filter_out_zero_value_rows(account_rows, parent_children_map):
			row["gl_account"] = row["account"]
			row["account"] = cc_key + row["account"]
			row["parent_account"] = cc_key + row["parent_account"] if row["parent_account"] else cc_key
			data.append({**common, **row, "cost_center": cc.name})

	cc_rows = [row for row in data if row.get("indent") == 0]
	if cc_rows:
		total = {**common, "account": "'" + _("Total") + "'", "account_name": _("Total"), "is_total": 1}
		total["warn_if_negative"] = True
		for f in [*fieldnames, "total"]:
			total[f] = sum(row[f] for row in cc_rows)
		data += [{}, total]
	return set_widths(columns, data), data
