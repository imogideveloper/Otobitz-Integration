// Copyright (c) 2026, Otoexpert and contributors
// For license information, please see license.txt

// Pager di tiap List View, sama seperti Auto Trust (user 2026-12-04, global): "1-20 / 46 ‹ ›" di ujung kanan
// baris filter. Port dari auto_trust/public/js/list_pager.js; CSS-nya di css/desk.css (.at-pager).
// Group By otobitz mengelompokkan baris yang sudah dimuat, jadi pager tetap tampil saat list dikelompokkan.
// Every list (user 2026-11-16, as Odoo's): a pager at the right end of the list's toolbar, "1-20 / 46 ‹ ›": which
// records are shown out of how many, and the previous / next page in their place (Frappe only adds more rows under
// the shown ones, Load More). The page starts at at_offset: Frappe still loads from its own start 0, shifted by the
// offset in get_args. Back to the first page when the filters, sort or grouping change. Load More and the page sizes
// (20 / 100 / 500 / 2500) at the bottom keep working from the page shown. A click on the range edits it ("1-49").
(() => {
	const ListView = frappe.views.ListView;
	if (!ListView || ListView.prototype._at_pager) return;
	ListView.prototype._at_pager = true;

	const is_list = (view) => view.view_name === "List" && view.page?.page_form;
	const fmt = (n) => format_number(n, null, 0);

	const get_args = ListView.prototype.get_args;
	ListView.prototype.get_args = function (...a) {
		const args = get_args.apply(this, a);
		if (!is_list(this)) return args;
		const key = JSON.stringify([args.filters, args.order_by, args.group_by]);
		// other filters / sort: the first page, one page long (not the rows Load More had added)
		if (this._at_pager_key !== undefined && key !== this._at_pager_key && (this.at_offset || this.data?.length > this.selected_page_count)) {
			this.at_offset = 0;
			this.start = args.start = 0;
			this.page_length = args.page_length = this.selected_page_count || args.page_length;
		}
		this._at_pager_key = key;
		if (this.at_offset) args.start = (args.start || 0) + this.at_offset;
		return args;
	};

	const refresh = ListView.prototype.refresh;
	ListView.prototype.refresh = function (...a) {
		const result = refresh.apply(this, a);
		if (is_list(this)) Promise.resolve(result).then(() => this.at_render_pager());
		return result;
	};

	// the total known (Frappe counts after each load)
	const get_count_str = ListView.prototype.get_count_str;
	ListView.prototype.get_count_str = function (...a) {
		return get_count_str.apply(this, a).then((count) => {
			if (is_list(this)) this.at_render_pager();
			return count;
		});
	};

	ListView.prototype.at_go = function (offset) {
		this.at_offset = Math.max(0, offset);
		this.start = 0;
		this.page_length = this.selected_page_count || this.page_length;
		this.refresh();
	};

	const MAX_PAGE = 2500; // as Frappe's largest page size

	ListView.prototype.at_edit_range = function () {
		const $pager = this.page.page_form.find(".at-pager");
		const $range = $pager.find(".at-pager-range");
		if ($pager.find(".at-pager-input").length) return;
		const offset = this.at_offset || 0;
		const loaded = (this.data || []).length;
		const current = loaded ? `${offset + 1}-${offset + loaded}` : "";
		const $input = $(`<input type="text" class="form-control at-pager-input" inputmode="numeric" autocomplete="off">`)
			.val(current)
			.css("width", `${Math.max(current.length, 5) + 2}ch`);
		$range.hide().before($input);
		$input.trigger("focus").trigger("select");
		let done = false;
		const close = (apply) => {
			if (done) return;
			done = true;
			const value = $input.val().replace(/\s+/g, "");
			$input.remove();
			$range.show();
			if (!apply || value === current) return;
			const match = value.match(/^(\d+)(?:-(\d+))?$/);
			if (!match) return frappe.show_alert({ message: __("Tulis rentang seperti 1-49"), indicator: "orange" });
			let [from, to] = match[2] ? [cint(match[1]), cint(match[2])] : [1, cint(match[1])];
			if (from < 1) from = 1;
			if (to < from) [from, to] = [to, from];
			const size = Math.min(to - from + 1, MAX_PAGE);
			this.selected_page_count = size;
			// the bottom page size buttons: none of them is this size now
			this.$paging_area?.find(".btn-paging").each((_, btn) => {
				const on = cint($(btn).data("value")) === size;
				$(btn).toggleClass("btn-info", on).prop("disabled", on);
			});
			this.at_offset = Math.max(0, from - 1);
			this.start = 0;
			this.page_length = size;
			this.refresh();
		};
		$input.on("keydown", (e) => {
			if (e.key === "Enter") {
				e.preventDefault();
				close(true);
			} else if (e.key === "Escape") {
				close(false);
			}
		});
		$input.on("blur", () => close(true));
	};

	ListView.prototype.at_render_pager = function () {
		if (!is_list(this)) return;
		let $pager = this.page.page_form.find(".at-pager");
		if (!$pager.length) {
			$pager = $(`<div class="at-pager">
				<span class="at-pager-range"></span>
				<button type="button" class="btn btn-default btn-sm at-pager-prev" title="${__("Previous")}">${frappe.utils.icon("left", "sm")}</button>
				<button type="button" class="btn btn-default btn-sm at-pager-next" title="${__("Next")}">${frappe.utils.icon("right", "sm")}</button>
			</div>`);
			const $section = this.page.page_form.find(".filter-section").first();
			$pager.appendTo($section.length ? $section : this.page.page_form);
			// the range typed in, as Odoo's: a click makes it a box ("1-20"), "1-49" / "21-60" / "49" (= 1-49) then
			// Enter or leaving it shows those records, that many a page from then on (‹ › move by it)
			$pager.on("click", ".at-pager-range", () => this.at_edit_range());
			$pager.on("click", ".at-pager-prev", () => this.at_go((this.at_offset || 0) - (this.selected_page_count || this.page_length)));
			$pager.on("click", ".at-pager-next", () => this.at_go((this.at_offset || 0) + (this.data || []).length));
		}
		const offset = this.at_offset || 0;
		const loaded = (this.data || []).length;
		const total = this.total_count;
		const estimated = this.count_upper_bound && total === this.count_upper_bound;
		// a page left empty (its records deleted): the last page with records
		if (!loaded && offset && total != null && !estimated) {
			const size = this.selected_page_count || this.page_length;
			this.at_go(Math.max(0, Math.floor((total - 1) / size) * size));
			return;
		}
		const range = loaded ? `${fmt(offset + 1)}-${fmt(offset + loaded)}` : "0";
		const of = total == null ? "?" : estimated ? `${fmt(total - 1)}+` : fmt(total);
		$pager.find(".at-pager-range").text(`${range} / ${of}`);
		$pager.find(".at-pager-prev").prop("disabled", offset === 0);
		const more = total == null || estimated ? loaded >= (this.selected_page_count || this.page_length) : offset + loaded < total;
		$pager.find(".at-pager-next").prop("disabled", !more);
		// one page holding everything: the count only
		$pager.toggleClass("at-pager-single", offset === 0 && !more);
	};
})();
