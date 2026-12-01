// Asset form as the auto_trust site's (user 2026-12-01: "samain kayak auto trust"): its connections (Asset Movement,
// Journal Entry, Depreciation Schedule, ...) in one "Transaksi" dropdown at the right end of the tab bar, the total
// count on it, each connection with its count and the day its first document was made, the earliest first; a click
// opens its list with the Connections tab's own filter. Ported from auto_trust form_smart_buttons.js (its menu mode,
// AS_MENU = ["Asset"]) and form_utils.js set_smart_buttons (90159ab). The fields label left | input right: CSS,
// desk.css "Asset form".
(() => {
	const Dashboard = frappe.ui.form.Dashboard;
	if (!Dashboard || Dashboard.prototype._oto_asset_menu) return;
	Dashboard.prototype._oto_asset_menu = true;
	const FORMS = ["Asset"];

	// as the Connections tab shows them: "?" when too slow to count, at most 99+
	const format_count = (count) => (count === "?" ? "?" : cint(count) > 99 ? "99+" : cint(count));

	function set_menu(frm, buttons) {
		const $bar = frm.layout?.wrapper?.find(".form-tabs-list").first();
		if (!$bar?.length) return;
		$bar.find(".oto-smart-buttons").remove();
		if (!buttons.length) return;
		const total = buttons.reduce((sum, b) => sum + (b.count === "?" ? 0 : cint(b.count)), 0);
		const $group = $(`<div class="oto-smart-buttons"></div>`).appendTo($bar);
		const $menu = $(`<div class="dropdown">
			<button type="button" class="btn btn-default btn-sm oto-smart-button" data-toggle="dropdown"
				aria-haspopup="true" aria-expanded="false">
				${frappe.utils.icon("list", "sm")}
				<span class="oto-smart-button-label">${__("Transaksi")}</span>
				<span class="oto-smart-button-count">${format_count(total)}</span>
				${frappe.utils.icon("down", "xs")}
			</button>
			<div class="dropdown-menu dropdown-menu-right oto-smart-menu">
				<div class="oto-smart-menu-head">${__("Urut dari transaksi pertama")}</div>
			</div>
		</div>`).appendTo($group);
		for (const button of buttons) {
			$(`<a class="dropdown-item oto-smart-button" href="#">
				<span class="oto-smart-button-label">${frappe.utils.escape_html(__(button.label))}</span>
				${button.first ? `<span class="oto-smart-button-first">${frappe.datetime.str_to_user(String(button.first).slice(0, 10))}</span>` : ""}
				<span class="oto-smart-button-count">${format_count(button.count)}</span>
			</a>`)
				.on("click", (e) => {
					e.preventDefault();
					button.click();
				})
				.appendTo($menu.find(".dropdown-menu"));
		}
	}

	const after_refresh = Dashboard.prototype.after_refresh;
	Dashboard.prototype.after_refresh = function () {
		after_refresh.call(this);
		const frm = this.frm;
		if (!FORMS.includes(frm.doctype)) return;
		// another document in the same form: its menu is not this one's
		if (frm._oto_smart_doc !== frm.docname) {
			frm._oto_smart_doc = frm.docname;
			set_menu(frm, []);
		}
		// as Dashboard.refresh: no Connections for a new document or a docstatus they aren't shown for
		if (frm.is_new() || !this.data || (this.data.docstatus && frm.doc.docstatus !== this.data.docstatus)) {
			set_menu(frm, []);
			return;
		}
		// (Frappe counts the connections only once their tab is scrolled into view: here on every refresh)
		this.set_open_count();
	};

	const update_badges = Dashboard.prototype.update_badges;
	Dashboard.prototype.update_badges = function (count) {
		update_badges.call(this, count);
		const frm = this.frm;
		if (!FORMS.includes(frm.doctype)) return;
		const found = {};
		for (const d of [...(count.external_links_found || []), ...(count.internal_links_found || [])]) {
			if (d.count) found[d.doctype] = d;
		}
		const doctypes = (this.data.transactions || []).flatMap((group) => group.items);
		const buttons = [...new Set(doctypes)]
			.filter((doctype) => found[doctype])
			.map((doctype) => ({
				doctype,
				label: doctype,
				count: found[doctype].count,
				// the Connections tab's own click: its filter, or the names of an internal link
				click: () =>
					this.open_document_list(
						$("<div>").attr({
							"data-doctype": doctype,
							"data-names": (found[doctype].names || []).join(",") || null,
						})
					),
			}));
		// when each connection began: the earliest first, those not known last (in the tab's order)
		const linked = Object.fromEntries(buttons.map((b) => [b.doctype, found[b.doctype].names || null]));
		const docname = frm.docname;
		frappe
			.xcall("otobitz_integration.otobitz_integration.form_connections.get_first_dates", {
				doctype: frm.doctype,
				name: docname,
				linked,
			})
			.then((dates) => {
				if (frm.docname !== docname) return;
				for (const b of buttons) b.first = dates[b.doctype] || null;
				const order = (b) => (b.first ? String(b.first) : "9999");
				buttons.sort((a, b) => order(a).localeCompare(order(b)));
				set_menu(frm, buttons);
			})
			.catch(() => set_menu(frm, buttons));
	};
})();

// Asset form: an input as wide as what it holds instead of the whole column, as the auto_trust site's
// form_field_fit.js (90159ab; user 2026-12-01: More Info "samain"). A choice (Select): its longest option; a link to a
// small master (Location, Asset Category, Company...): that master's longest name; free text and links to big masters:
// the longest value stored in that field so far, a quarter more for what comes (form_field_fit.py); the value shown now
// always fits. Dates and numbers by CSS (desk.css "Asset form"). Never under 120px nor past the column; form fields
// only, not table cells.
(() => {
	const FORMS = ["Asset"];
	const MIN = 120;
	// the input's own padding and, for a link, its open / clear buttons; for a choice, its arrow
	const EXTRA = { Select: 44, Link: 44, "Dynamic Link": 44, Data: 24, Autocomplete: 24 };
	const GROWTH = 1.25; // room for longer values than stored so far
	// masters whose links are always narrowed to one kind (by type): sized by what the field has held
	const FILTERED_MASTERS = ["Account"];
	const master_of = (frm, field) =>
		field.df.fieldtype === "Dynamic Link" ? frm.doc?.[field.df.options] : field.df.options;
	const longest = {}; // {doctype: name | null}, per session
	const stored = {}; // {doctype: {fieldname: longest value}}, per session
	const pending = new Set();
	const canvas = document.createElement("canvas").getContext("2d");

	const text_width = (text, $el) => {
		const style = getComputedStyle($el.get(0));
		canvas.font = `${style.fontWeight} ${style.fontSize} ${style.fontFamily}`;
		return canvas.measureText(String(text || "")).width + (parseFloat(style.letterSpacing) || 0) * String(text || "").length;
	};

	function fields_of(frm) {
		const wrapper = frm.layout?.wrapper?.get(0);
		if (!wrapper) return [];
		return Object.values(frm.fields_dict).filter((field) => {
			const el = field.$wrapper?.get(0);
			return (
				el &&
				["Select", "Link", "Data", "Autocomplete"].includes(field.df.fieldtype) &&
				!field.df.options?.match?.(/^(Email|URL|Phone|Barcode|IBAN)$/) &&
				el.matches(".form-column > form > .frappe-control") &&
				wrapper.contains(el)
			);
		});
	}

	// [the texts the box must hold, whether stored values (a quarter more room), a cap] or null (the column's width)
	function widest_text(frm, field) {
		const shown = field.$wrapper.find(".control-input-wrapper .control-value").first().text().trim();
		const now = [field.get_value() || "", shown];
		if (field.df.fieldname === "naming_series" && !frm.is_new()) now.push(frm.doc.name);
		if (field.df.fieldtype === "Autocomplete") {
			const choices = Array.isArray(field.df.options) ? field.df.options : String(field.df.options || "").split("\n").filter(Boolean);
			if (!choices.length) return null;
			return [[...choices.map((o) => String(o?.label ?? o?.value ?? o ?? "")), ...now], false];
		}
		if (field.df.fieldtype === "Select") {
			const options = Array.isArray(field.df.options)
				? field.df.options.map((o) => o?.label ?? o?.value ?? o)
				: String(field.df.options || "").split("\n");
			return [[...options.map((o) => __(String(o ?? ""))), ...now], false];
		}
		const value = stored[frm.doctype]?.[field.df.fieldname];
		const master = field.df.fieldtype.endsWith("Link") ? longest[master_of(frm, field)] : undefined;
		if (value && FILTERED_MASTERS.includes(field.df.options)) return [[value, ...now], true, master || null];
		if (master !== undefined && master !== null) return [[master, ...now], false];
		if (value === undefined) return null;
		return [[value, ...now], true];
	}

	function fit(frm) {
		const fields = fields_of(frm);
		const unknown = [...new Set(fields.filter((f) => f.df.fieldtype.endsWith("Link")).map((f) => master_of(frm, f)))].filter(
			(dt) => dt && !(dt in longest) && !pending.has(dt)
		);
		if (!stored[frm.doctype] && !pending.has(`values:${frm.doctype}`) && !unknown.length) {
			const ask = fields.filter((f) => ["Data", "Link", "Dynamic Link"].includes(f.df.fieldtype)).map((f) => f.df.fieldname);
			if (ask.length) {
				pending.add(`values:${frm.doctype}`);
				frappe
					.xcall("otobitz_integration.otobitz_integration.form_field_fit.get_longest_values", {
						doctype: frm.doctype,
						fields: ask,
					})
					.then((values) => {
						stored[frm.doctype] = values || {};
						fit(frm);
					})
					.catch(() => (stored[frm.doctype] = {}))
					.finally(() => pending.delete(`values:${frm.doctype}`));
			}
		}
		if (unknown.length) {
			unknown.forEach((dt) => pending.add(dt));
			frappe
				.xcall("otobitz_integration.otobitz_integration.form_field_fit.get_longest_names", { doctypes: unknown })
				.then((names) => {
					Object.assign(longest, names || {});
					unknown.forEach((dt) => pending.delete(dt));
					fit(frm);
				})
				.catch(() => unknown.forEach((dt) => ((longest[dt] = null), pending.delete(dt))));
		}

		for (const field of fields) {
			const $box = field.$wrapper.find(".control-input-wrapper").first();
			// (a read-only field has no input until it is editable: its shown value's font)
			const $input = field.$input?.length ? field.$input : $box.find(".control-value, .like-disabled-input").first();
			if (!$input?.length || !$box.length) continue;
			const found = widest_text(frm, field);
			if (!found) {
				$box.css("max-width", "");
				continue;
			}
			const [texts, grows, cap] = found;
			const widths = texts.map((t) => text_width(t, $input));
			const grown = grows ? Math.min(widths[0] * GROWTH, cap ? text_width(cap, $input) : Infinity) : widths[0];
			const room = Math.max(grown, ...widths.slice(1));
			const need = Math.ceil(room + EXTRA[field.df.fieldtype]);
			$box.css("max-width", `${Math.max(MIN, need)}px`);
		}
	}

	$(document).on("form-refresh", (e, frm) => {
		if (!frm?.fields_dict || !FORMS.includes(frm.doctype)) return;
		// (after the form's own refresh handlers, which may relabel or change options)
		setTimeout(() => fit(frm), 0);
	});
})();
