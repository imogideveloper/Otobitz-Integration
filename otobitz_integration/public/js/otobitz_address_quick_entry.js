// Copyright (c) 2026, Otoexpert and contributors
// For license information, please see license.txt

// Quick entry Customer / Supplier (dialog "New Customer", user 2026-12-05): alamat utama pakai wilayah Indonesia.
// City = pilihan kabupaten/kota se-Indonesia (otobitz_wilayah_id.js); memilih kota mengisi State/Province dengan
// provinsinya dan Country dengan Indonesia. State/Province = pilihan 38 provinsi; memilihnya menyaring daftar City
// ke provinsi itu. Patch ke kelas ERPNext ContactAddressQuickEntryForm (erpnext/public/js/utils/
// contact_address_quick_entry.js), field lain tidak diubah.
(function () {
	const COUNTRY = "Indonesia";

	function patch() {
		const Form = frappe.ui.form.ContactAddressQuickEntryForm;
		const W = window.otobitz && otobitz.wilayah_id;
		if (!Form || !W || Form.prototype._ob_wilayah) return !!(Form && W);
		Form.prototype._ob_wilayah = true;

		const get_variant_fields = Form.prototype.get_variant_fields;
		Form.prototype.get_variant_fields = function () {
			const fields = get_variant_fields.call(this);
			const me = this;
			const city = fields.find((f) => f.fieldname === "city");
			const state = fields.find((f) => f.fieldname === "state");
			if (!city || !state) return fields;

			Object.assign(city, {
				fieldtype: "Autocomplete",
				options: W.cities,
				description: __("Ketik nama kota/kabupaten, provinsi dan negara terisi otomatis"),
				onchange() {
					const d = me.dialog;
					const province = W.province_of[d.get_value("city")];
					if (!province) return;
					if (d.get_value("state") !== province) d.set_value("state", province);
					if (!d.get_value("country_address")) d.set_value("country_address", COUNTRY);
				},
			});
			Object.assign(state, {
				fieldtype: "Autocomplete",
				options: W.provinces,
				onchange() {
					const d = me.dialog;
					const province = d.get_value("state");
					const ctrl = d.fields_dict.city;
					ctrl.set_data(province && W.provinces.includes(province) ? W.cities_in(province) : W.cities);
					// a city from another province no longer fits
					const current = d.get_value("city");
					if (current && province && W.province_of[current] && W.province_of[current] !== province) d.set_value("city", "");
				},
			});
			return fields;
		};
		return true;
	}

	if (!patch()) $(() => patch());
})();
