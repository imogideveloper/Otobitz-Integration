<template>
	<!-- Otoexpert: menu ikon + ringkasan beranda (plan-hrms-mobile-ui.md) -->
	<div class="flex flex-col gap-3 w-full">
		<div class="grid grid-cols-4 gap-2 bg-white rounded-xl border border-gray-100 shadow-sm p-3">
			<router-link
				v-for="item in menu"
				:key="item.route"
				:to="{ name: item.route }"
				class="flex flex-col items-center gap-1.5 text-center active:scale-95 transition"
			>
				<div class="h-11 w-11 rounded-xl bg-[#0047BA]/10 flex items-center justify-center">
					<component :is="item.icon" class="h-5 w-5 text-[#0047BA]" />
				</div>
				<span class="text-[12px] leading-tight text-gray-800">{{ item.title }}</span>
			</router-link>
		</div>

		<div class="grid grid-cols-2 gap-3">
			<router-link
				:to="{ name: 'LeavesDashboard' }"
				class="bg-white rounded-xl border border-gray-100 shadow-sm px-4 py-3"
			>
				<div class="text-[12px] text-gray-500">{{ __("Leave balance") }}</div>
				<div class="text-lg font-semibold text-gray-900">
					<template v-if="summary?.leave_balance == null">
						<span class="text-sm font-medium text-gray-500">{{ __("No leave allocated yet") }}</span>
					</template>
					<template v-else>{{ __("{0} days", [summary.leave_balance]) }}</template>
				</div>
			</router-link>
			<router-link
				:to="{ name: 'OvertimeDashboard' }"
				class="bg-white rounded-xl border border-gray-100 shadow-sm px-4 py-3"
			>
				<div class="text-[12px] text-gray-500">{{ __("Overtime this period") }}</div>
				<div class="text-lg font-semibold text-gray-900">
					{{ __("{0} hours", [summary?.overtime_hours ?? 0]) }}
				</div>
			</router-link>
		</div>
	</div>
</template>

<script setup>
import { computed, inject, markRaw } from "vue"

import OvertimeIcon from "@/components/icons/OvertimeIcon.vue"
import LeaveIcon from "@/components/icons/LeaveIcon.vue"
import AttendanceIcon from "@/components/icons/AttendanceIcon.vue"
import SalaryIcon from "@/components/icons/SalaryIcon.vue"
import { homeSummary } from "@/data/homeSummary"

const __ = inject("$translate")

const summary = computed(() => homeSummary.data)

const menu = [
	{ icon: markRaw(OvertimeIcon), title: __("Overtime"), route: "OvertimeFormView" },
	{ icon: markRaw(LeaveIcon), title: __("Leave"), route: "LeaveApplicationFormView" },
	{ icon: markRaw(AttendanceIcon), title: __("Attendance correction"), route: "AttendanceRequestFormView" },
	{ icon: markRaw(SalaryIcon), title: __("Salary slip"), route: "SalarySlipsDashboard" },
]
</script>
