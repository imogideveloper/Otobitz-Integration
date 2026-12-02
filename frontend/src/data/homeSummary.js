// Otoexpert: ringkasan beranda (jadwal, absen hari ini, sisa cuti, lembur masa ini).
// Lihat plan-hrms-mobile-ui.md dan imogi_payroll/api/mobile.py
import { createResource } from "frappe-ui"

export const homeSummary = createResource({
	url: "imogi_payroll.api.mobile.get_home_summary",
	auto: false,
	cache: "hrms:home_summary",
})

export const myOvertime = createResource({
	url: "imogi_payroll.api.mobile.get_my_overtime",
	auto: false,
})
