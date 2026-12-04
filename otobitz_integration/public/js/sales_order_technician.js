// Copyright (c) 2026, Otoexpert and contributors
// For license information, please see license.txt

// Technician hanya dari cabang SO (user 2026-12-05): pilihan Technician = karyawan aktif yang punya Kode Teknisi
// OtoBitz di cabang itu (Employee > Technician Codes, kolom Branch; teknisi yang pindah/gabung cabang punya beberapa
// baris). Cabangnya Branch SO, atau bila masih kosong cabang yang dipilih di kanan atas (default Branch user).
// Ganti cabang: teknisi dari cabang lain dikosongkan.
frappe.ui.form.on("Sales Order", {
	setup(frm) {
		frm.set_query("custom_otobitz_teknisi", () => {
			const branch = frm.doc.custom_otobitz_branch || frappe.defaults.get_user_default("Branch");
			const filters = [["Employee", "status", "=", "Active"]];
			if (branch) filters.push(["OtoBitz Technician Code", "branch", "=", branch]);
			return { filters };
		});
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
