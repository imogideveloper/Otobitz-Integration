// Financial Reports (the reports in the desk sidebar's "Financial Reports": Balance Sheet, Profit and Loss, the
// ledgers, the registers...): laid out as the auto_trust site's. A port, whole and unchanged but for the names
// (at- / _at_ -> oto- / _oto_), of auto_trust's report_filter_layout.js, report_chart_toggle.js and
// report_financial.js (auto_trust 90159ab, user 2026-12-01: "doctype yang ada di sidebar isinya samain UI-nya
// sama auto trust"). auto_trust applies them to every query report; here only to SCOPE, every other query report
// is left as Frappe draws it. Styled in otobitz_report_financial.css.
{
	// the reports of the Financial Reports sidebar (financial_sidebar.py adds P&L per Cost Center to it)
	const SCOPE = [
		"Balance Sheet",
		"Profit and Loss Statement",
		"Profit and Loss per Cost Center",
		"Cash Flow",
		"Trial Balance",
		"Consolidated Financial Statement",
		"Custom Financial Statement",
		"General Ledger",
		"Customer Ledger Summary",
		"Supplier Ledger Summary",
		"Accounts Receivable",
		"Accounts Payable",
		"Accounts Receivable Summary",
		"Accounts Payable Summary",
		"Sales Register",
		"Purchase Register",
		"Item-wise Sales Register",
		"Item-wise Purchase Register",
		"Gross Profit",
		"Profitability Analysis",
		"Sales Invoice Trends",
		"Purchase Invoice Trends",
		"Trial Balance for Party",
		"Payment Period Based On Invoice Date",
		"Sales Partners Commission",
		"Customer Credit Balance",
		"Sales Payment Summary",
		"Address And Contacts",
		"UAE VAT 201",
	];
	const in_scope = (report) => SCOPE.includes(report?.report_name);

	// ---- auto_trust report_filter_layout.js ----------------------------------------------------------------------
	// Query reports: the filter fields on the left, the check boxes stacked in a column on the right, instead of
	// all in one wrapping row with the checks among the fields. The filters are moved into two boxes once Frappe
	// has made them (styled in otobitz_report_financial.css); setup_filters empties the form first, boxes included.
	(() => {
		const QueryReport = frappe.views.QueryReport;
		if (!QueryReport || QueryReport.prototype._otobitz_oto_filter_layout) return;
		QueryReport.prototype._otobitz_oto_filter_layout = true;

		const setup_filters = QueryReport.prototype.setup_filters;
		QueryReport.prototype.setup_filters = function () {
			// Frappe opens collapsed filters (e.g. General Ledger) with this.check_filter_area.css(...), which throws
			// for a report without a separate check box area: an empty one stands in, dropped before the next set up
			// (a real area is only made when the report asks for one)
			if (this._oto_check_area_placeholder) {
				this.check_filter_area = undefined;
				this._oto_check_area_placeholder = false;
			}
			const result = setup_filters.apply(this, arguments);
			// (only the Financial Reports sidebar's reports: every other query report as Frappe draws it)
			if (!in_scope(this)) {
				this.page.page_form.removeClass("oto-filter-split");
				return result;
			}
			if (!this.check_filter_area) {
				this.check_filter_area = $();
				this._oto_check_area_placeholder = true;
			}

			const $form = this.page.page_form;
			const $checks = $form.children('.frappe-control[data-fieldtype="Check"], .check-filter-area');
			if ($checks.length) {
				const $fields = $('<div class="oto-filter-fields"></div>').append($form.children().not($checks));
				const $right = $('<div class="oto-filter-checks"></div>').append($checks);
				$form.addClass("oto-filter-split").append($fields, $right);
			} else {
				$form.removeClass("oto-filter-split");
			}
			return result;
		};
	})();

	// ---- auto_trust report_chart_toggle.js -----------------------------------------------------------------------
	// Query reports with a chart (the financial statements, Accounts Receivable / Payable...; user, 2026-10-29: as the
	// Balance Sheet, for every report): the chart above the table is hidden until asked for, with a "Show Chart" /
	// "Hide Chart" button in the report's toolbar. The choice is remembered per report in this browser.
	(() => {
		const QueryReport = frappe.views.QueryReport;
		if (!QueryReport || QueryReport.prototype._otobitz_oto_chart_toggle) return;
		QueryReport.prototype._otobitz_oto_chart_toggle = true;

		const storage_key = (report) => `otobitz:show_chart:${report}`;

		const is_shown = (report) => {
			try {
				return localStorage.getItem(storage_key(report)) === "1";
			} catch (e) {
				return false;
			}
		};

		const set_shown = (report, shown) => {
			try {
				localStorage.setItem(storage_key(report), shown ? "1" : "0");
			} catch (e) {
				// private window / blocked storage: the choice lasts until the page is left
			}
		};

		function apply(report) {
			if (!in_scope(report) || !report.chart_options) {
				report._oto_chart_button?.remove();
				return;
			}
			const shown = report._oto_chart_shown ?? is_shown(report.report_name);
			report.$chart.toggle(shown);

			report._oto_chart_button?.remove();
			report._oto_chart_button = report.page.add_inner_button(
				shown ? __("Hide Chart") : __("Show Chart"),
				() => {
					report._oto_chart_shown = !shown;
					set_shown(report.report_name, !shown);
					// drawn while hidden it has no width: draw it again once shown
					if (!shown) render_chart.call(report, report.chart_options);
					apply(report);
				}
			);
		}

		const render_chart = QueryReport.prototype.render_chart;
		QueryReport.prototype.render_chart = function (options) {
			render_chart.call(this, options);
			apply(this);
		};

		// shown again with the table on every refresh
		const toggle_report = QueryReport.prototype.toggle_report;
		QueryReport.prototype.toggle_report = function (flag) {
			toggle_report.call(this, flag);
			if (flag) apply(this);
		};
	})();

	// ---- auto_trust report_financial.js ---------------------------------------------------------------------------
	// Query reports: their filters as a form (all of them); the financial statements (user, 2026-10-29: "biar
	// propper") their table read as a statement, not a grid.
	// Filters: as a form, label left | the choice right (user, 2026-10-29), in reading order (company, the period,
	// then the narrowing ones), the labels as wide as the longest; the tree's Set Level / Expand / Collapse in a cell
	// of theirs among them instead of under the table.
	// Table: no row numbers nor filter row; amounts in whole rupiah without "Rp" (the column says it: "2026 (Rp)"),
	// negatives in brackets and red, groups and totals bold, a total under a line. The cards above in whole rupiah.
	// Every report's page itself doesn't scroll: the table's rows take the screen's height left under the filters, the
	// cards and the table's header, so those stay while the rows scroll (user, 2026-10-29).
	(() => {
		const QueryReport = frappe.views.QueryReport;
		if (!QueryReport || QueryReport.prototype._otobitz_oto_financial) return;
		QueryReport.prototype._otobitz_oto_financial = true;

		const REPORTS = [
			"Balance Sheet",
			"Profit and Loss Statement",
			"Cash Flow",
			"Trial Balance",
			"Consolidated Financial Statement",
			"Profit and Loss per Cost Center",
			"Profitability Analysis",
		];
		const is_financial = (report) => REPORTS.includes(report.report_name);

		// the filters' order; the others after them, as the report has them
		const ORDER = [
			"company",
			"periodicity",
			"filter_based_on",
			"fiscal_year",
			"from_fiscal_year",
			"period_start_date",
			"from_date",
			"to_fiscal_year",
			"period_end_date",
			"to_date",
			"presentation_currency",
			"cost_center",
			"project",
			"finance_book",
			"selected_view",
			"report_template",
		];

		// filters a report doesn't need here, hidden (user, 2026-10-29): {report: [fieldname]}
		const HIDDEN_FILTERS = {
			"Accounts Receivable": [
				"cost_center",
				"finance_book",
				"project",
				"sales_person",
				"party_account",
				"payment_terms_template",
				"territory",
			],
			// (the same as Accounts Receivable's; it has no Sales Person / Territory; party_account: Payable Account)
			"Accounts Payable": ["cost_center", "finance_book", "project", "party_account", "payment_terms_template"],
			// (their summaries the same, user 2026-10-29)
			"Accounts Receivable Summary": ["cost_center", "finance_book", "project", "sales_person", "payment_terms_template", "territory"],
			"Accounts Payable Summary": ["cost_center", "finance_book", "project", "payment_terms_template"],
			// (no batch / serial items, one stock UOM each, the valuation shown as Currency: user 2026-11-05)
			"Stock Ledger": ["batch_no", "include_uom", "valuation_field_type", "segregate_serial_batch_bundle"],
		};
		const LONG_SWITCH_LABEL = 180; // the right-hand column (240px) less its switch

		// reports whose few switches go under the filters all the same, as their detailed reports' (AR / AP)
		const CHECKS_BELOW = ["Accounts Receivable Summary", "Accounts Payable Summary"];

		// reports whose switches under the filters go in so many columns (fewer only where their labels would not fit
		// whole): the General Ledger's eleven in four (user, 2026-11-06), not a tall column on the right
		const CHECK_COLUMNS = { "General Ledger": 4 };
		// reports whose switches sit under the filters on the filters' own columns, each switch at the start of a filter
		// column (user, 2026-11-06: Trial Balance for Party's two, "simetris dengan field diatasnya")
		const CHECKS_ON_FIELD_COLUMNS = ["Trial Balance for Party"];

		// a report's filter labels shortened here (the report's own wording too long to sit in its columns), and the
		// words a Select's options repeat from their filter's label dropped ("Categorize by" · "Voucher (Consolidated)")
		// (user, 2026-11-06: the General Ledger's switches in four columns, its Categorize by not cut)
		const REPORT_LABELS = {
			"General Ledger": {
				ignore_err: "Ignore Exchange Gain / Loss Journals",
				ignore_cr_dr_notes: "Ignore System Credit / Debit Notes",
				show_amount_in_company_currency: "Credit / Debit in Company Currency",
			},
		};
		const OPTION_PREFIXES = { "General Ledger": { categorize_by: "Categorize by " } };

		function relabel_filters(report) {
			const filters = report.report_settings?.filters;
			if (!Array.isArray(filters) || report.report_settings._oto_relabelled) return;
			report.report_settings._oto_relabelled = true;
			const labels = REPORT_LABELS[report.report_name] || {};
			const prefixes = OPTION_PREFIXES[report.report_name] || {};
			for (const df of filters) {
				if (labels[df.fieldname]) df.label = __(labels[df.fieldname]);
				const prefix = prefixes[df.fieldname];
				if (prefix && Array.isArray(df.options)) {
					df.options = df.options.map((option) =>
						option && typeof option === "object" && String(option.label || "").startsWith(__(prefix.trim()))
							? { ...option, label: String(option.label).slice(__(prefix.trim()).length).trim() }
							: option
					);
				}
			}
		}

		// a report's own order of its filters, before the general ORDER (the AR summary as Accounts Receivable)
		const REPORT_ORDER = {
			"Accounts Receivable Summary": ["company", "report_date", "party_type", "party", "ageing_based_on", "age_as_on", "range"],
		};

		function hide_filters(report) {
			for (const fieldname of HIDDEN_FILTERS[report.report_name] || []) {
				const filter = report.get_filter?.(fieldname);
				if (!filter) continue;
				filter.df.hidden = 1;
				filter.refresh();
			}
		}

		const setup_filters = QueryReport.prototype.setup_filters;
		QueryReport.prototype.setup_filters = function () {
			if (in_scope(this)) relabel_filters(this);
			const result = setup_filters.apply(this, arguments);
			// (only the Financial Reports sidebar's reports; the body's class scopes the stylesheet's general rules)
			const scoped = in_scope(this);
			document.body.classList.toggle("oto-fin-page", scoped);
			if (!scoped) {
				this.page.page_form.removeClass("oto-fin-filters oto-fin-checks-below");
				return result;
			}
			// a report whose filters Frappe opens collapsed (collapsible_filters: the General Ledger's, all but its first
			// row hidden): opened at once, every filter and switch shown, and no chevron to fold them (user, 2026-11-06:
			// the chevron's view as the default, its icon dropped); the filter it sat in (Voucher No) laid out as the
			// others again, its input as wide as theirs (Frappe's filters_hidden: false while they are folded)
			if (this.report_settings?.collapsible_filters && this.$collapse_button) {
				if (this.filters_hidden === false) this.toggle_filter_visiblity();
				const $holder = this.$collapse_button.parent();
				this.$collapse_button.remove();
				this.$collapse_button = $();
				$holder.css({ display: "", "align-items": "", gap: "" });
			}
			// (the filters' form: every query report, user 2026-10-29 "perbaikannya global"; the table's statement
			// look stays the financial statements')
			const $form = this.page.page_form;
			$form.addClass("oto-fin-filters");
			{
				hide_filters(this);
				arrange_filters(this, $form);
				// many switches (the Trial Balance's seven): a row of their own under the filters, each label on one line,
				// instead of a tall narrow column beside them
				// (those of collapsed filters too, .hidden until the filters are opened: the General Ledger's are all there)
				const $checks = $form.find(".oto-filter-checks > .frappe-control").not(".hide-control");
				// (a label too long for the right-hand column, Gross Profit's "Include Returned Invoices (Stand-alone)":
				// under the filters too, rather than a wide column squeezing the filters into one)
				const long = $checks.get().some((el) => (el.querySelector(".label-area")?.scrollWidth || 0) > LONG_SWITCH_LABEL);
				const few = $checks.length <= 4;
				const columns = CHECK_COLUMNS[this.report_name];
				const below = $checks.length > 4 || long || CHECKS_BELOW.includes(this.report_name) || !!columns;
				$form.toggleClass("oto-fin-checks-below", below);
				// (a few switches on one line, the summaries' too, user 2026-10-29; many in two; a report's own columns)
				if (below && CHECKS_ON_FIELD_COLUMNS.includes(this.report_name))
					switches_on_field_columns($form.children(".oto-filter-checks").get(0), $form.children(".oto-filter-fields").get(0));
				else if (below)
					rows_of_switches($form.children(".oto-filter-checks").get(0), columns ? Math.ceil($checks.length / columns) : few ? 1 : 2, !!columns);
				// (the switches' column leaving the filters a single column, Profitability Analysis at 1280: under them)
				else
					requestAnimationFrame(() => {
						const fields = $form.children(".oto-filter-fields").get(0);
						if (!fields || window.innerWidth < 992) return;
						if (getComputedStyle(fields).gridTemplateColumns.split(" ").length > 1) return;
						$form.addClass("oto-fin-checks-below");
						rows_of_switches($form.children(".oto-filter-checks").get(0), 1);
					});
			}
			return result;
		};

		// the switches under the filters on the filters' columns (the same widths, gap and left edge), in reading order
		function switches_on_field_columns(box, fields) {
			if (!box || !fields) return;
			const arrange = () => {
				const style = getComputedStyle(fields);
				if (window.innerWidth < 992 || style.display !== "grid") {
					box.style.gridTemplateColumns = box.style.columnGap = box.style.paddingLeft = box.style.paddingRight = "";
					return;
				}
				box.style.gridTemplateRows = "";
				box.style.gridAutoFlow = "row";
				box.style.gridTemplateColumns = style.gridTemplateColumns;
				box.style.columnGap = style.columnGap;
				// (the switches' left edge the fields' one)
				const first = fields.querySelector(".frappe-control:not(.hide-control)");
				const control = box.querySelector(".frappe-control:not(.hide-control)");
				if (!first || !control) return;
				const shift = first.getBoundingClientRect().left - control.getBoundingClientRect().left;
				box.style.paddingLeft = `${(parseFloat(box.style.paddingLeft) || parseFloat(getComputedStyle(box).paddingLeft) || 0) + shift}px`;
				box.style.paddingRight = style.paddingRight;
			};
			requestAnimationFrame(arrange);
			if (!box._oto_columns_observer) {
				box._oto_columns_observer = new ResizeObserver(frappe.utils.debounce(arrange, 100));
				box._oto_columns_observer.observe(fields);
			}
		}

		// the switches under the filters in two rows (user, 2026-10-29), filled column by column, each column at least
		// as wide as its longest label and the columns spread over the width; when two rows don't fit the width (a narrow screen, many long labels), the fewest rows
		// that do (labels never cut)
		const SWITCH_GAP = 20;
		// by_width: the switches ordered longest label first, so the long ones share a column and more columns fit (a
		// report with its own column count, CHECK_COLUMNS)
		function rows_of_switches(box, fewest = 2, by_width = false) {
			if (!box) return;
			const arrange = () => {
				let items = [...box.children].filter((el) => el.offsetParent && el.matches(".frappe-control"));
				if (!items.length) return;
				box.style.gridTemplateRows = "";
				box.style.gridAutoFlow = "";
				// (each switch at its own width, margins and all, measured as it would sit: max-content)
				const width_of = (el) => {
					const before = el.style.width;
					el.style.width = "max-content";
					const width = Math.ceil(el.getBoundingClientRect().width) + 4;
					el.style.width = before;
					return width;
				};
				let widths = items.map(width_of);
				if (by_width) {
					const order = items.map((el, i) => [el, widths[i]]).sort((a, b) => b[1] - a[1]);
					order.forEach(([el]) => box.appendChild(el));
					items = order.map(([el]) => el);
					widths = order.map(([, width]) => width);
				}
				// (the filters' width, not the box's own: laid out by its content, it grows past the page)
				const form = box.parentElement;
				const pad = parseFloat(getComputedStyle(form).paddingLeft) + parseFloat(getComputedStyle(form).paddingRight);
				const inner = parseFloat(getComputedStyle(box).paddingLeft) + parseFloat(getComputedStyle(box).paddingRight);
				const room = form.clientWidth - pad - inner;
				for (let rows = Math.min(fewest, items.length); rows <= items.length; rows++) {
					const cols = Math.ceil(items.length / rows);
					let total = SWITCH_GAP * (cols - 1);
					for (let c = 0; c < cols; c++) total += Math.max(...widths.slice(c * rows, c * rows + rows));
					if (total <= room || rows === items.length) {
						// (the columns spread over the width, each at least its longest label: the space between them as
						// the screen allows, not packed to the left)
						box.style.gridTemplateRows = `repeat(${rows}, auto)`;
						box.style.gridAutoFlow = "column";
						box.style.gridTemplateColumns = `repeat(${cols}, minmax(max-content, 1fr))`;
						box.style.gridAutoColumns = "";
						return;
					}
				}
			};
			requestAnimationFrame(arrange);
			if (!box._oto_rows_observer) {
				box._oto_rows_observer = new ResizeObserver(frappe.utils.debounce(arrange, 100));
				box._oto_rows_observer.observe(box.parentElement);
			}
		}

		function arrange_filters(report, $form) {
			const $box = $form.children(".oto-filter-fields").length ? $form.children(".oto-filter-fields") : $form;
			const order = REPORT_ORDER[report.report_name] || ORDER;
			const rank = (el) => {
				const i = order.indexOf(el.dataset.fieldname);
				return i < 0 ? order.length : i;
			};
			const controls = $box.children(".frappe-control").get();
			controls
				.map((el, i) => [el, i])
				.sort((a, b) => rank(a[0]) - rank(b[0]) || a[1] - b[1])
				.forEach(([el]) => $box.append(el));

			// label | input: the label element Frappe leaves out of a report's filters (only_input)
			for (const filter of report.filters || []) {
				const $wrapper = filter.$wrapper;
				if (!$wrapper?.length || filter.df.fieldtype === "Check" || $wrapper.children(".oto-fin-label").length) continue;
				// (the input, its select arrow and its placeholder in a box of their own: Frappe places those against
				// the control, which now holds the label too)
				$wrapper.children().wrapAll('<div class="oto-fin-input"></div>');
				$wrapper.addClass("oto-fin-field").prepend(`<label class="oto-fin-label">${__(filter.df.label, null, filter.df.parent)}</label>`);
			}
			fit_labels($box);
		}

		// the labels' column as wide as the longest label shown (never cut nor wrapped)
		function fit_labels($box) {
			requestAnimationFrame(() => {
				const widths = $box
					.find(".oto-fin-label")
					.filter(":visible")
					.get()
					.map((el) => el.scrollWidth);
				if (widths.length) $box.css("--oto-fin-label", `${Math.ceil(Math.max(...widths)) + 2}px`);
			});
		}

		// the tree's controls (Frappe puts them in the footer, under the table): into a cell among the filters
		const show_footer_message = QueryReport.prototype.show_footer_message;
		QueryReport.prototype.show_footer_message = function () {
			const result = show_footer_message.apply(this, arguments);
			const $box = this.page.page_form.children(".oto-filter-fields");
			$box.children(".oto-fin-tree").remove();
			if (this.$tree_footer?.length && $box.length) {
				// (opened collapsed: its level says so)
				if (this.report_settings.initial_depth === 0) this.$tree_footer.find("#tree-level").val(1);
				const $cell = $(`<div class="frappe-control oto-fin-field oto-fin-tree"><label class="oto-fin-label">${__("Level")}</label></div>`);
				$cell.append(this.$tree_footer.removeClass("col-md-12"));
				$box.append($cell);
				fit_labels($box);
			}
			return result;
		};

		const render_datatable = QueryReport.prototype.render_datatable;
		QueryReport.prototype.render_datatable = function () {
			if (!in_scope(this)) {
				this.$report?.get(0)?.classList.remove("oto-fin-report");
				return render_datatable.apply(this, arguments);
			}
			if (!is_financial(this)) {
				fit_to_content(this);
				fit_height(this);
				const out = render_datatable.apply(this, arguments);
				requestAnimationFrame(() => widen_cut(this));
				watch_height(this);
				return out;
			}
			prepare_statement(this);
			const result = render_datatable.apply(this, arguments);
			watch_height(this);
			return result;
		};

		// the rows the datatable shows: as Frappe's render_datatable gives them, without the report's own total row (the
		// last one: the datatable draws its total in its footer), else drawn again it shows the total twice
		function rows_shown(report) {
			const data = report.data || [];
			return report.raw_data?.add_total_row && !report.report_settings?.tree ? data.slice(0, -1) : data;
		}

		// measured again once the page has laid out (on a render the loading message is still above the table), and
		// whenever what is above it changes height (the filters, the cards, the chart shown): drawn again if it changed
		function refit(report) {
			if (!report.datatable || !in_scope(report)) return;
			let changed = fit_height(report);
			// what still sits under the rows (a total row, a sideways scrollbar): the rows' box that much shorter
			const box = report.$report?.get(0);
			const scroller = box?.closest(".main-section");
			const over = scroller ? scroller.scrollHeight - scroller.clientHeight : 0;
			if (over > 0) {
				const now = parseFloat(box.style.getPropertyValue("--oto-fin-rows")) || 0;
				box.style.setProperty("--oto-fin-rows", `${Math.max(200, Math.floor(now - over - 1))}px`);
				changed = true;
			}
			if (changed) report.datatable.refresh(rows_shown(report), report.columns.filter((c) => !c.hidden));
		}

		function watch_height(report) {
			requestAnimationFrame(() => requestAnimationFrame(() => refit(report)));
			if (report._oto_height_observer) return;
			const later = frappe.utils.debounce(() => refit(report), 100);
			report._oto_height_observer = new ResizeObserver(later);
			[report.page.page_form, report.$summary, report.$chart, report.$message]
				.map(($el) => $el?.get?.(0))
				.filter(Boolean)
				.forEach((el) => report._oto_height_observer.observe(el));
		}

		// the page's width shared out (user, 2026-10-29): each amount column as wide as the longest amount it shows
		// (measured; wider on a wide screen, up to AMOUNT_MAX), the Account column the rest (at least ACCOUNT_MIN), so
		// even the Trial Balance's six amounts fit without scrolling sideways; more than fit: the table scrolls
		const ACCOUNT_MIN = 240;
		const AMOUNT_MAX = 220;
		const CELL_PADDING = 24;
		// room kept free on the right (user, 2026-10-29: not up to the monitor's edge): the table's vertical scrollbar
		// (it appears once rows are expanded), the borders, and a margin, so expanding never scrolls sideways
		const RIGHT_ROOM = 72;

		let canvas = null;
		function amount_width(report, columns) {
			canvas ||= document.createElement("canvas").getContext("2d");
			canvas.font = `600 13px ${getComputedStyle(document.body).fontFamily}`;
			let widest = canvas.measureText("000.000.000").width;
			for (const row of report.data || []) {
				for (const column of columns) {
					const number = flt(row[column.fieldname]);
					if (!number) continue;
					const text = number < 0 ? `(${whole.format(Math.abs(number))})` : whole.format(number);
					widest = Math.max(widest, canvas.measureText(text).width);
				}
			}
			return Math.ceil(widest) + CELL_PADDING;
		}

		// the Account column's need: its longest name at its indent (the tree's toggle and 20px a level), never cut
		const INDENT = 20;
		const TOGGLE = 34;
		function account_width(report, column) {
			canvas ||= document.createElement("canvas").getContext("2d");
			canvas.font = `600 13px ${getComputedStyle(document.body).fontFamily}`;
			let widest = 0;
			for (const row of report.data || []) {
				const name = String(row.account_name || row.section_name || row[column.fieldname] || "").replace(/^'|'$/g, "");
				widest = Math.max(widest, canvas.measureText(name).width + cint(row.indent) * INDENT);
			}
			return Math.ceil(widest) + TOGGLE + CELL_PADDING;
		}

		function fit_columns(report) {
			const columns = (report.columns || []).filter((c) => !c.hidden);
			const [account, ...rest] = columns;
			if (!account) return;
			const box = report.$report?.get(0)?.clientWidth || report.page.main.width();
			const room = box - RIGHT_ROOM;
			const amounts = rest.length;
			const need = amounts ? amount_width(report, rest) : 0;
			const account_need = Math.max(ACCOUNT_MIN, account_width(report, account));
			// the names and the amounts whole first; room left: the amounts wider (up to AMOUNT_MAX, under half the
			// room together), the Account column the rest; too little room: those needs, the table scrolls sideways
			const spare = room - account_need - need * amounts;
			const each = amounts
				? Math.max(need, Math.min(AMOUNT_MAX, need + Math.floor(Math.max(0, spare) / amounts), Math.floor((room * 0.45) / amounts)))
				: 0;
			rest.forEach((c) => (c.width = each));
			account.width = Math.max(account_need, room - each * amounts);
		}

		// Every other report (user, 2026-10-29: "jangan ada yang kepotong atau wraptext"): each column as wide as its
		// header and its widest value as Frappe shows it (the first SAMPLE rows), so nothing is cut; a table wider than
		// the page scrolls sideways
		const SAMPLE = 800;
		const CONTENT_MAX = 1100; // a list of accounts (Against Account) or a long remark beyond this stays cut, its whole on hover
		const HEADER_EXTRA = 16; // the header's padding (its menu button shows on hover, over the text)
		const ROW_NUMBER = 44; // the row numbers' column the datatable adds
		function fit_to_content(report) {
			const columns = (report.columns || []).filter((c) => !c.hidden);
			if (!columns.length) return;
			canvas ||= document.createElement("canvas").getContext("2d");
			const family = getComputedStyle(document.body).fontFamily;
			const rows = (report.data || []).slice(0, SAMPLE);
			const plain = (html) => {
				if (html === null || html === undefined) return "";
				const text = String(html);
				return text.includes("<") ? $("<div>").html(text).text() : text;
			};
			// (the table's own type: 14px, its digits tabular, a little wider than the canvas measures them)
			for (const column of columns) {
				canvas.font = `600 14px ${family}`;
				let widest = canvas.measureText(__(column.label || "")).width + HEADER_EXTRA;
				canvas.font = `420 14px ${family}`;
				for (const row of rows) {
					const value = row[column.fieldname];
					if (value === null || value === undefined || value === "") continue;
					let text;
					try {
						// (a report that shows its own text in a column says what, at_plain: report_stock_ledger.js)
						text = column.at_plain ? column.at_plain(value, row) : plain(frappe.format(value, column, { only_value: true }, row));
					} catch (e) {
						text = String(value);
					}
					const digits = (text.match(/[0-9]/g) || []).length;
					widest = Math.max(
						widest,
						canvas.measureText(text.trim()).width + digits * 0.6 + cint(row.indent) * INDENT + (row.indent !== undefined && column === columns[0] ? TOGGLE : 0)
					);
				}
				// (the total row under the table: the column's sum, in bold)
				if (report.raw_data?.add_total_row && ["Currency", "Float", "Int", "Percent"].includes(column.fieldtype)) {
					// (the rows shown: not the report's own total row, else summed twice)
					const total = rows_shown(report).reduce((sum, row) => sum + flt(row[column.fieldname]), 0);
					canvas.font = `600 14px ${family}`;
					let text;
					try {
						text = column.at_plain ? column.at_plain(total, {}) : plain(frappe.format(total, column, { only_value: true }));
					} catch (e) {
						text = String(total);
					}
					widest = Math.max(widest, canvas.measureText(text).width + (text.match(/[0-9]/g) || []).length * 0.8);
				}
				column.width = Math.min(CONTENT_MAX, Math.ceil(widest) + CELL_PADDING);
			}
			// narrower than the page (user, 2026-10-29: "sesuaikan dengan lebar monitor"): the room left shared out to
			// the columns in proportion, the table then as wide as the page less the room kept on its right
			const box = report.$report?.get(0)?.clientWidth || report.page.main.width();
			const room = box - RIGHT_ROOM - ROW_NUMBER;
			const used = columns.reduce((sum, c) => sum + c.width, 0);
			if (used < room) {
				const extra = room - used;
				let given = 0;
				columns.forEach((c, i) => {
					const share = i === columns.length - 1 ? extra - given : Math.floor((extra * c.width) / used);
					c.width += share;
					given += share;
				});
			}
		}

		// a cell cut all the same (past CONTENT_MAX): its whole text on hover
		$(document).on("mouseover", "body.oto-fin-page #page-query-report .dt-cell__content", function () {
			if (this.scrollWidth > this.clientWidth + 1 && !this.title) this.title = this.innerText.trim();
		});

		// after drawing: any cell still cut (the rows shown, measured as drawn) widens its column, drawn again once
		function widen_cut(report) {
			const datatable = report.datatable;
			if (!datatable || report._oto_widened === report.data) return;
			report._oto_widened = report.data;
			const columns = (report.columns || []).filter((c) => !c.hidden);
			const offset = datatable.options.serialNoColumn === false ? 0 : 1;
			let changed = false;
			columns.forEach((column, i) => {
				const cells = datatable.wrapper.querySelectorAll(`.dt-cell__content--col-${i + offset}, .dt-cell__content--header-${i + offset}`);
				let short = 0;
				for (const cell of cells) short = Math.max(short, cell.scrollWidth - cell.clientWidth);
				if (short > 1 && column.width < CONTENT_MAX) {
					column.width = Math.min(CONTENT_MAX, column.width + short + 4);
					changed = true;
				}
			});
			if (changed) datatable.refresh(rows_shown(report), columns);
		}

		// the rows' box as tall as the screen left under it (its header, the filters, the cards above stay)
		const BOTTOM_ROOM = 20;
		const HEADER = 36; // the table's header row
		// (measured shown: hidden, its top reads 0; the desk scrolls in .main-section, not the window)
		function fit_height(report) {
			const box = report.$report?.get(0);
			if (!box) return false;
			if (!box.offsetParent) report.$report.show();
			const scroller = box.closest(".main-section");
			const top = box.getBoundingClientRect().top + (scroller?.scrollTop || 0) + HEADER;
			const height = `${Math.max(240, Math.floor(window.innerHeight - top - BOTTOM_ROOM))}px`;
			box.classList.add("oto-fin-report");
			if (box.style.getPropertyValue("--oto-fin-rows") === height) return false;
			box.style.setProperty("--oto-fin-rows", height);
			return true;
		}
		$(window).on(
			"resize",
			frappe.utils.debounce(() => {
				const report = frappe.query_report;
				if (report && frappe.get_route()?.[0] === "query-report" && in_scope(report)) {
					fit_height(report);
					if (is_financial(report)) fit_columns(report);
					report.datatable?.refresh(report.data, report.columns.filter((c) => !c.hidden));
				}
			}, 200)
		);

		function prepare_statement(report) {
			const settings = report.report_settings;
			fit_columns(report);
			fit_height(report);
			// opened collapsed: the top groups only (Aktiva, Passiva, Modal...), Expand All / Set Level open them
			if (report.tree_report) settings.initial_depth = 0;
			if (!settings._oto_financial) {
				settings._oto_financial = true;
				const options = settings.get_datatable_options;
				settings.get_datatable_options = function (opts) {
					opts = options ? options.call(this, opts) : opts;
					return { ...opts, inlineFilters: false, serialNoColumn: false };
				};
				const formatter = settings.formatter;
				settings.formatter = function (value, row, column, data, default_formatter, filter) {
					return format_cell(formatter, this, [value, row, column, data, default_formatter, filter]);
				};
			}
			// the amount columns say their currency once: "2026 (Rp)"
			const symbol = currency_symbol(report);
			for (const column of report.columns || []) {
				if (column.fieldtype !== "Currency" || column.hidden) continue;
				column._oto_label ??= column.label;
				column.label = `${column._oto_label} (${symbol})`;
			}
		}

		const symbol_of = (currency) =>
			(window.get_currency_symbol && currency && get_currency_symbol(currency)) || (!currency || currency === "IDR" ? "Rp" : currency);

		function currency_symbol(report) {
			return symbol_of(
				report.get_filter_value("presentation_currency", false) ||
					window.erpnext?.get_currency?.(report.get_filter_value("company", false)) ||
					frappe.defaults.get_default("currency")
			);
		}

		const whole = new Intl.NumberFormat("id-ID", { maximumFractionDigits: 0 });

		// a group (an account with accounts under it, a section) or a total: bold, as ERPNext marks them
		const is_strong = (data) =>
			data && ((!data.parent_account && !data.parent_section) || data.is_group_account || data.is_group);
		const is_total = (data) => data && !data.account && /^'?total/i.test(String(data.account_name || data.section_name || ""));

		function format_cell(formatter, ctx, args) {
			const [value, , column, data] = args;
			const blank = window.erpnext?.financial_statements?.is_blank_row?.(data);
			if (column.fieldtype === "Currency" && data && !blank && !is_special_view()) {
				const amount = data[column.fieldname];
				if (amount === undefined || amount === null || amount === "") return "";
				const number = flt(amount);
				const text = number < 0 ? `(${whole.format(Math.abs(number))})` : whole.format(number);
				const classes = ["oto-fin-num", number < 0 ? "oto-fin-neg" : "", is_strong(data) ? "oto-fin-strong" : "", is_total(data) ? "oto-fin-total" : ""];
				return `<div class="${classes.filter(Boolean).join(" ")}">${text}</div>`;
			}
			let html = formatter ? formatter.apply(ctx, args) : args[4] ? args[4](value, args[1], column, data) : value;
			if (is_total(data) && html) html = `<span class="oto-fin-total">${html}</span>`;
			return html;
		}

		// Growth / Margin views show percentages in the amount columns: left as ERPNext formats them
		const is_special_view = () => ["Growth", "Margin"].includes(frappe.query_report?.get_filter_value?.("selected_view", false));

		const render_summary = QueryReport.prototype.render_summary;
		QueryReport.prototype.render_summary = function (data) {
			if (is_financial(this) && Array.isArray(data)) {
				data = data.map((card) => {
					if (card.datatype !== "Currency") return card;
					const number = flt(card.value);
					const text = `${symbol_of(card.currency)} ${number < 0 ? "−" : ""}${whole.format(Math.abs(number))}`;
					return { ...card, datatype: "Data", value: text };
				});
			}
			return render_summary.call(this, data);
		};
	})();
}
