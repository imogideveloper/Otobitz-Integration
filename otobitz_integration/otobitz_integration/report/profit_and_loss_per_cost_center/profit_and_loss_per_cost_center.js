// The Profit and Loss Statement with a column per Cost Center, to compare them (see the .py; ported from the
// auto_trust site, user 2026-12-01)
frappe.provide("otobitz_integration.pl_per_cost_center");

otobitz_integration.pl_per_cost_center.open_general_ledger = function ({ account, cost_center, from_date, to_date }) {
	frappe.route_options = {
		company: frappe.query_report.get_filter_value("company"),
		from_date,
		to_date,
		...(account && { account: [account] }),
		...(cost_center && { cost_center: [cost_center] }),
	};
	frappe.set_route("query-report", "General Ledger");
};

frappe.query_reports["Profit and Loss per Cost Center"] = {
	filters: [
		{
			fieldname: "company",
			label: __("Company"),
			fieldtype: "Link",
			options: "Company",
			default: frappe.defaults.get_user_default("Company"),
			reqd: 1,
		},
		{
			fieldname: "from_date",
			label: __("From Date"),
			fieldtype: "Date",
			default: erpnext.utils.get_fiscal_year(frappe.datetime.get_today(), true)[1],
			reqd: 1,
		},
		{
			fieldname: "to_date",
			label: __("To Date"),
			fieldtype: "Date",
			default: erpnext.utils.get_fiscal_year(frappe.datetime.get_today(), true)[2],
			reqd: 1,
		},
		{
			fieldname: "cost_center",
			label: __("Cost Center"),
			fieldtype: "Link",
			options: "Cost Center",
			description: __("Compare the cost centers under this one (empty: the whole company)"),
			get_query: () => ({ filters: { company: frappe.query_report.get_filter_value("company") } }),
		},
		{
			fieldname: "level",
			label: __("Columns"),
			fieldtype: "Select",
			// the label isn't shown once a value is picked: the options say what they do
			options: ["Per Cost Center", "Per Group"],
			default: "Per Cost Center",
			description: __("Per Cost Center: every cost center. Per Group: the next level, groups summed."),
		},
		{
			fieldname: "view",
			label: __("View"),
			fieldtype: "Select",
			// the label isn't shown once a value is picked: the options say what they do
			options: ["Account Detail", "Monthly Summary"],
			default: "Account Detail",
			description: __("Monthly Summary: a row per cost center, a column per month"),
		},
		{
			fieldname: "value",
			label: __("Value"),
			fieldtype: "Select",
			options: ["Net Profit", "Total Income", "Total Expense"],
			default: "Net Profit",
			depends_on: "eval:doc.view == 'Monthly Summary'",
		},
	],
	formatter(value, row, column, data, default_formatter, filter) {
		// figures: whole rupiah (no symbol, no decimals), a margin as a percentage, a zero as a dash; negative
		// totals red, group and total rows bold
		if (data && column.fieldtype === "Float") {
			if (!Object.keys(data).length) return "";
			const amount = data[column.fieldname];
			let html;
			if (data.is_percent) html = amount == null ? "" : `${format_number(amount, null, 1)}%`;
			else html = flt(amount) ? format_number(amount, null, 0) : "";
			if (!html) return `<div class="text-right text-muted">–</div>`;
			if (amount < 0 && (data.warn_if_negative || data.is_total)) html = `<span class="text-danger">${html}</span>`;
			const monthly = frappe.query_report.get_filter_value("view") === "Monthly Summary";
			const bold = data.is_group || data.is_total || (monthly && data.indent === 1) || String(data.account || "").startsWith("'");
			return `<div class="text-right">${bold ? `<b>${html}</b>` : html}</div>`;
		}
		if (frappe.query_report.get_filter_value("view") !== "Monthly Summary") {
			return erpnext.financial_statements.formatter(value, row, column, data, default_formatter, filter);
		}
		if (!data || !Object.keys(data).length) return "";

		// Monthly Summary: cost center rows opening on their accounts; an account (or a cost center) opens
		// the General Ledger of that account / cost center for the period
		if (column.fieldname === "account") {
			value = data.account_name || value;
			column.is_tree = true;
			column.link_onclick = data.is_total
				? null
				: `otobitz_integration.pl_per_cost_center.open_general_ledger(${JSON.stringify({
						account: data.gl_account,
						cost_center: data.cost_center,
						from_date: data.from_date,
						to_date: data.to_date,
				  })})`;
		}
		value = default_formatter(value, row, column, data);
		return data.is_group || data.is_total || data.indent === 1 ? `<b>${value}</b>` : value;
	},
	// no row numbers: a statement, read by its accounts
	get_datatable_options: (options) => ({ ...options, serialNoColumn: false }),
	tree: true,
	name_field: "account",
	parent_field: "parent_account",
	initial_depth: 3,
};
