// Copyright (c) 2026, Otoexpert and contributors
// For license information, please see license.txt

// Technician hanya dari cabang SO (user 2026-12-05): pilihan Technician = karyawan aktif yang punya Kode Teknisi
// OtoBitz di cabang itu (Employee > Technician Codes, kolom Branch; teknisi yang pindah/gabung cabang punya beberapa
// baris). Cabangnya Branch SO, atau bila masih kosong cabang yang dipilih di kanan atas (default Branch user).
// Ganti cabang: teknisi dari cabang lain dikosongkan.
// Cabang kanan atas dibaca dari get_my_branches (baris is_default), sama dengan otobitz_branch_switcher.js: untuk
// Administrator Frappe tidak memuat User Permission ke defaults, jadi get_user_default("Branch") kosong (2026-12-04).
let switcher_branch = null;
function load_switcher_branch() {
	return frappe
		.xcall("otobitz_integration.otobitz_integration.user_branch_access.get_my_branches")
		.then((rows) => (switcher_branch = ((rows || []).find((r) => r.is_default) || {}).branch || null))
		.catch(() => null);
}

frappe.ui.form.on("Sales Order", {
	setup(frm) {
		load_switcher_branch();
		frm.set_query("custom_otobitz_teknisi", () => {
			const branch = frm.doc.custom_otobitz_branch || switcher_branch || frappe.defaults.get_user_default("Branch");
			const filters = [["Employee", "status", "=", "Active"]];
			if (branch) filters.push(["OtoBitz Technician Code", "branch", "=", branch]);
			return { filters };
		});
	},
	refresh() {
		// the branch may have been switched at the top right since this form was set up
		load_switcher_branch();
	},
	custom_otobitz_branch(frm) {
		const { custom_otobitz_branch: branch, custom_otobitz_teknisi: tech } = frm.doc;
		if (!branch || !tech || frm.doc.docstatus !== 0) return;
		frappe.db
			.count("OtoBitz Technician Code", { filters: { parent: tech, parenttype: "Employee", branch } })
			.then((n) => {
				if (!n && frm.doc.custom_otobitz_teknisi === tech) frm.set_value("custom_otobitz_teknisi", "");
			});
	},
});
