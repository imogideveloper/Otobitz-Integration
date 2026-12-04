// Copyright (c) 2026, Otoexpert and contributors
// For license information, please see license.txt

// Sub-Contract seperti Odoo (user 2026-12-05): selalu tampil, tidak bisa diklik - nilainya dihitung server saat simpan
// (sales_order.set_subcontract_flag: ada item Jasa OPL). Field-nya tidak read-only karena Frappe menyembunyikan Check
// read-only yang bernilai 0, sedangkan di Odoo toggle ini selalu terlihat.
frappe.ui.form.on("Sales Order", {
	refresh(frm) {
		const field = frm.fields_dict.custom_is_subcontract;
		if (field && field.$input) field.$input.prop("disabled", true);
	},
});
