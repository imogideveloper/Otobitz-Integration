import { createResource } from "frappe-ui"
import { employeeResource } from "./employee"

import dayjs from "@/utils/dayjs"

const transformLeaveData = (data) => {
	return data.map((leave) => {
		leave.leave_dates = getLeaveDates(leave)
		leave.doctype = "Leave Application"
		return leave
	})
}

export const getLeaveDates = (leave) => {
	if (leave.from_date == leave.to_date)
		return dayjs(leave.from_date).format("D MMM")
	else
		return `${dayjs(leave.from_date).format("D MMM")} - ${dayjs(
			leave.to_date
		).format("D MMM")}`
}

export const myLeaves = createResource({
	url: "hrms.api.get_leave_applications",
	params: {
		employee: employeeResource.data.name,
		limit: 10,
	},
	auto: true,
	cache: "hrms:my_leaves",
	transform(data) {
		return transformLeaveData(data)
	},
	onSuccess() {
		leaveBalance.reload()
	},
})

// Otoexpert: workflow cuti 2 tingkat (atasan -> HR). Atasan melihat Pending Atasan miliknya,
// HR Manager melihat semua Pending HR (imogi_payroll.api.mobile.get_team_leaves)
export const teamLeaves = createResource({
	url: "imogi_payroll.api.mobile.get_team_leaves",
	auto: true,
	cache: "hrms:team_leaves",
	transform(data) {
		return transformLeaveData(data)
	},
})

export const leaveBalance = createResource({
	url: "hrms.api.get_leave_balance_map",
	auto: true,
	cache: "hrms:leave_balance",
	transform: (data) => {
		// Calculate balance percentage for each leave type
		// Otoexpert: Cuti Reguler (cuti tahunan) selalu kartu pertama, cuti khusus menyusul
		return Object.fromEntries(
			Object.entries(data)
				.sort(([a], [b]) => (b === "Cuti Reguler") - (a === "Cuti Reguler"))
				.map(([leave_type, allocation]) => {
					allocation.balance_percentage =
						(allocation.balance_leaves / allocation.allocated_leaves) * 100
					return [leave_type, allocation]
				})
		)
	},
})
