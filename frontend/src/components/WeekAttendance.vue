<template>
	<!-- Otoexpert: strip absensi Senin-Minggu + rekap masa gaji (plan-hrms-mobile-ui.md) -->
	<div class="w-full bg-white rounded-xl border border-gray-100 shadow-sm p-4">
		<div class="flex items-center justify-between mb-3">
			<div class="text-base font-semibold text-gray-900">{{ __("This week's attendance") }}</div>
			<router-link :to="{ name: 'AttendanceDashboard' }" class="text-sm text-[#0047BA]">
				{{ __("View All") }}
			</router-link>
		</div>

		<div class="grid grid-cols-7 gap-1.5 text-center">
			<div v-for="day in week" :key="day.date" class="flex flex-col items-center gap-1">
				<span class="text-[11px]" :class="day.is_today ? 'text-[#0047BA] font-semibold' : 'text-gray-500'">
					{{ dayjs(day.date).format("dd") }}
				</span>
				<span
					class="w-full h-8 rounded-lg flex items-center justify-center text-[11px] font-medium"
					:class="[styles[day.status] || styles.upcoming, day.is_today && 'ring-2 ring-[#0047BA]/40']"
				>
					{{ day.time || labels[day.status] }}
				</span>
			</div>
		</div>

		<div v-if="recap" class="flex flex-wrap gap-x-4 gap-y-1 mt-3 text-xs text-gray-600">
			<span class="flex items-center gap-1"><span class="h-2 w-2 rounded-full bg-green-500"></span>{{ __("{0} present", [recap.present]) }}</span>
			<span class="flex items-center gap-1"><span class="h-2 w-2 rounded-full bg-yellow-500"></span>{{ __("{0} late", [recap.late]) }}</span>
			<span class="flex items-center gap-1"><span class="h-2 w-2 rounded-full bg-red-500"></span>{{ __("{0} absent", [recap.absent]) }}</span>
			<span class="text-gray-400">· {{ __("this period") }}</span>
		</div>
	</div>
</template>

<script setup>
import { computed, inject } from "vue"
import { homeSummary } from "@/data/homeSummary"

const __ = inject("$translate")
const dayjs = inject("$dayjs")

const week = computed(() => homeSummary.data?.week || [])
const recap = computed(() => homeSummary.data?.recap)

const styles = {
	present: "bg-green-50 text-green-700",
	late: "bg-yellow-50 text-yellow-700",
	absent: "bg-red-50 text-red-600",
	leave: "bg-blue-50 text-[#0047BA]",
	holiday: "bg-gray-100 text-gray-400",
	upcoming: "bg-gray-50 text-gray-300",
}

const labels = {
	absent: __("Absent"),
	leave: __("Leave"),
	holiday: __("Off"),
	upcoming: "–",
}
</script>
