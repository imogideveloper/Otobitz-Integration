// Profit and Loss Statement: a "Per Cost Center" button opening the same period in Profit and Loss per Cost
// Center (this app's report), where the cost centers are compared side by side instead of summed (ported from
// the auto_trust site's report_links.js, user 2026-12-01).
(() => {
	const QueryReport = frappe.views.QueryReport;
	if (!QueryReport || QueryReport.prototype._otobitz_report_links) return;
	QueryReport.prototype._otobitz_report_links = true;

	// The toolbar is emptied (clear_custom_actions) each time a report is set up, so the button is added right
	// after that, on the (shared) report page: waiting for refresh_report would miss it, as its promise never
	// settles when the report is opened with filters in the route.
	const refresh_report = QueryReport.prototype.refresh_report;
	QueryReport.prototype.refresh_report = function () {
		const page = this.page;
		if (page && !page._oto_report_links) {
			page._oto_report_links = true;
			const clear_custom_actions = page.clear_custom_actions;
			page.clear_custom_actions = (...args) => {
				const result = clear_custom_actions.apply(page, args);
				if (this.report_name === "Profit and Loss Statement") add_per_cost_center_button(this);
				return result;
			};
		}
		return refresh_report.apply(this, arguments);
	};

	function add_per_cost_center_button(report) {
		report.page.add_inner_button(__("Per Cost Center"), () => {
			const value = (fieldname) => report.get_filter_value(fieldname);
			frappe.route_options = {
				company: value("company"),
				...(value("period_start_date") && { from_date: value("period_start_date") }),
				...(value("period_end_date") && { to_date: value("period_end_date") }),
			};
			frappe.set_route("query-report", "Profit and Loss per Cost Center");
		});
	}
})();
