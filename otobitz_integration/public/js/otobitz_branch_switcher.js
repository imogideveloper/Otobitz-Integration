// Copyright (c) 2026, Otoexpert and contributors
// For license information, please see license.txt

// The branch a user works in, as the auto_trust site's (port of auto_trust's branch_switcher.js, 90159ab; user
// 2026-12-01: "samain branchnya yang local dengan autotrust"): "Cabang: <branch>" always at the top right, at the
// right edge of every page's header (list, form, report...), on the desk's home in its top bar before the
// notifications. A user of several branches picks one (or "Semua Cabang") from a menu of switches; a user of one
// branch sees theirs, no menu; a user of none, nothing.
//
// Otoexpert's data, not auto_trust's: a user's branches are their Branch User Permissions (the "Cabang yang
// Ditugaskan" rows of the User form) and the one worked in is the row marked default (user_branch_access.py
// get_my_branches / set_my_default_branch / clear_my_default_branch). That default is what Frappe pre-fills a new
// document's Branch with. Picked, a transaction list (a submittable doctype with a Branch link) also opens filtered
// on it, once per list, a filter the user can clear (as auto_trust). Styled in desk.css (.oto-branch-*).
(() => {
	if (!frappe.session || frappe.session.user === "Guest") return;

	let ctx = null; // {active: Branch name or null, branches: [{up, name, code}]}
	let loading = null;

	// "OTOXPERT CIATER BSD TANGERANG BY AUTO2000" -> "CIATER BSD TANGERANG" (OtoBitz's own branch names: the
	// leading "OTOXPERT" and the franchise's "BY AUTO2000" are the same on every branch); other names as they are
	const short = (name) =>
		(name || "")
			.split(" BY ")[0]
			.replace(/^OTOXPERT\s+/i, "")
			.trim();
	const esc = (s) => frappe.utils.escape_html(s || "");

	function load() {
		loading ||= frappe
			.xcall("otobitz_integration.otobitz_integration.user_branch_access.get_my_branches")
			.then((rows) => {
				rows = rows || [];
				const active = rows.find((r) => r.is_default);
				ctx = {
					active: active ? active.branch : null,
					// (the code in its own column, unless the name already starts with it: "003 MEDAN RING")
					branches: rows.map((r) => ({
						up: r.name,
						name: r.branch,
						code: r.code && r.code !== r.branch && !short(r.branch).startsWith(r.code) ? r.code : "",
					})),
				};
				return ctx;
			})
			.catch(() => (ctx = { active: null, branches: [] }));
		return loading;
	}

	const shown = () => ctx && ctx.branches.length > 0;
	const can_pick = () => ctx.branches.length > 1;

	function current() {
		const b = ctx.branches.find((x) => x.name === ctx.active);
		return b ? short(b.name) : __("Semua Cabang");
	}

	function make_chip(text) {
		const chip = document.createElement("button");
		chip.className = "btn-reset oto-branch-chip";
		chip.title = __("Cabang yang sedang dikerjakan");
		chip.innerHTML = `${frappe.utils.icon("map-pin", "sm")}<span class="oto-branch-chip-label">${esc(text)}</span>${
			can_pick() ? frappe.utils.icon("chevron-down", "xs") : ""
		}`;
		if (can_pick()) chip.addEventListener("click", (e) => toggle_menu(e, chip));
		return chip;
	}

	function place(host, before) {
		const text = __("Cabang: {0}", [current()]);
		let chip = host.querySelector(":scope > .oto-branch-chip");
		if (chip) {
			const label = chip.querySelector(".oto-branch-chip-label");
			if (label.textContent !== text) label.textContent = text;
			return;
		}
		chip = make_chip(text);
		before ? host.insertBefore(chip, before) : host.appendChild(chip);
	}

	// every page's header (list, form, report, workspace...): last in its actions, so at the page's right edge
	// whatever buttons the page has (the same place on every page)
	function render() {
		document.querySelectorAll(".page-head .page-actions").forEach((actions) => {
			place(actions, null);
			const chip = actions.querySelector(":scope > .oto-branch-chip");
			if (chip !== actions.lastElementChild) actions.appendChild(chip);
		});
	}

	// the desk's home (its app icons) has no page header: in its top bar, before the notifications
	function render_navbar() {
		const bell = document.querySelector("header.desktop-navbar .desktop-notifications");
		if (bell) place(bell.parentElement, bell);
	}

	function toggle_menu(e, item) {
		e.preventDefault();
		e.stopPropagation();
		const open = document.querySelector(".oto-branch-menu");
		if (open) return open.remove();
		const rows = [{ name: "", label: __("Semua Cabang"), code: "", up: "" }];
		ctx.branches.forEach((b) => rows.push({ name: b.name, label: short(b.name), code: b.code, up: b.up }));
		const menu = document.createElement("div");
		menu.className = "oto-branch-menu";
		// (each a switch: on for the branch worked in)
		menu.innerHTML = rows
			.map(
				(r) => `<a class="oto-branch-option ${r.name === (ctx.active || "") ? "active" : ""}" data-branch="${esc(r.name)}" data-up="${esc(r.up)}">
					<span class="oto-branch-code">${esc(r.code)}</span><span class="oto-branch-name">${esc(r.label)}</span>
					<span class="oto-branch-switch" aria-hidden="true"></span></a>`
			)
			.join("");
		const box = item.getBoundingClientRect();
		const width = Math.max(box.width, 260);
		// (kept inside the window: the chip sits near its right edge)
		const left = Math.min(box.left, window.innerWidth - width - 8);
		Object.assign(menu.style, { top: `${box.bottom + 4}px`, left: `${Math.max(8, left)}px`, minWidth: `${width}px` });
		document.body.appendChild(menu);
		menu.addEventListener("click", (ev) => {
			const opt = ev.target.closest(".oto-branch-option");
			if (!opt) return;
			const branch = opt.dataset.branch || null;
			menu.remove();
			if (branch === (ctx.active || null)) return;
			const call = branch
				? frappe.xcall("otobitz_integration.otobitz_integration.user_branch_access.set_my_default_branch", {
						user_permission_name: opt.dataset.up,
				  })
				: frappe.xcall("otobitz_integration.otobitz_integration.user_branch_access.clear_my_default_branch");
			call.then(() => {
				frappe.show_alert({ message: __("Bekerja di {0}", [branch ? short(branch) : __("Semua Cabang")]), indicator: "blue" });
				// (lists, forms and the new documents' defaults follow: the page again)
				setTimeout(() => window.location.reload(), 300);
			});
		});
		setTimeout(() =>
			document.addEventListener("click", function close(ev) {
				if (!menu.contains(ev.target)) {
					menu.remove();
					document.removeEventListener("click", close);
				}
			})
		);
	}

	// the pages are drawn again as the route changes: put the chip back each time
	let queued = false;
	const refresh = () => {
		if (queued || !shown()) return;
		queued = true;
		requestAnimationFrame(() => {
			queued = false;
			render();
			render_navbar();
		});
	};
	load().then(() => {
		if (!shown()) return;
		refresh();
		new MutationObserver(refresh).observe(document.documentElement, { childList: true, subtree: true });
	});

	// a transaction list (a submittable doctype with a Branch link) opened filtered on the branch worked in (once per
	// list; a filter the user can clear; not when the link already says a branch)
	const branch_field = (doctype) => {
		const meta = frappe.get_meta(doctype);
		if (!meta?.is_submittable) return null;
		return (meta.fields || []).find((df) => df.fieldtype === "Link" && df.options === "Branch")?.fieldname || null;
	};
	const ListView = frappe.views?.ListView;
	if (ListView && !ListView.prototype._oto_branch_filter) {
		ListView.prototype._oto_branch_filter = true;
		const before_refresh = ListView.prototype.before_refresh;
		ListView.prototype.before_refresh = function (...args) {
			return Promise.resolve(before_refresh.apply(this, args))
				.then(() => load())
				.then(() => {
					if (this._oto_branch_done || !ctx || !this.filter_area) return;
					const field = branch_field(this.doctype);
					if (!field) return;
					this._oto_branch_done = true;
					// (Frappe keeps a list's filters in the user's list settings: the one put here last time comes back
					// with the list, so once another branch, or "Semua Cabang", is picked it is taken off again; a
					// branch filter the user chose themselves is left alone)
					const key = `otobitz:branch_filter:${this.doctype}`;
					let auto = null;
					try {
						auto = localStorage.getItem(key);
					} catch (e) {
						// private window / blocked storage: nothing remembered
					}
					const remember = (value) => {
						try {
							value ? localStorage.setItem(key, value) : localStorage.removeItem(key);
						} catch (e) {
							// (as above)
						}
					};
					const on_field = (this.filter_area.get() || []).filter((f) => f[1] === field);
					let step = Promise.resolve();
					if (auto && auto !== ctx.active && on_field.length === 1 && on_field[0][2] === "=" && on_field[0][3] === auto) {
						step = Promise.resolve(this.filter_area.remove(field));
						on_field.length = 0;
						remember(null);
					}
					if (!ctx.active || on_field.length) return step;
					return step.then(() => {
						remember(ctx.active);
						return this.filter_area.add([[this.doctype, field, "=", ctx.active]]);
					});
				});
		};
	}
})();
