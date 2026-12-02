<template>
	<!-- Otoexpert: kalender absensi dari jam absen (Employee Checkin), aturan sama dengan beranda.
	     Lihat imogi_payroll.api.mobile.get_my_attendance_month dan plan-hrms-mobile-ui.md -->
	<div class="flex flex-col gap-4 w-full">
		<div class="bg-white rounded-xl border border-gray-100 shadow-sm p-4">
			<div class="flex items-center justify-between mb-3">
				<button class="p-2 rounded-lg active:bg-gray-100" :aria-label="__('Previous month')" @click="shift(-1)">
					<FeatherIcon name="chevron-left" class="h-5 w-5 text-gray-700" />
				</button>
				<span class="text-base font-semibold text-gray-900">{{ month.format("MMMM YYYY") }}</span>
				<button class="p-2 rounded-lg active:bg-gray-100" :aria-label="__('Next month')" @click="shift(1)">
					<FeatherIcon name="chevron-right" class="h-5 w-5 text-gray-700" />
				</button>
			</div>

			<div class="grid grid-cols-7 gap-1 text-center">
				<div v-for="name in weekdayNames" :key="name" class="text-[11px] text-gray-500 pb-1">{{ name }}</div>
				<div v-for="n in leadingBlanks" :key="'b' + n" />
				<div
					v-for="day in days"
					:key="day.date"
					class="h-10 rounded-lg flex flex-col items-center justify-center"
					:class="[styles[day.status] || styles.upcoming, day.is_today && 'ring-2 ring-[#0047BA]/50']"
				>
					<span class="text-[13px] font-medium leading-none">{{ dayjs(day.date).date() }}</span>
					<span v-if="day.time" class="text-[9px] leading-none mt-0.5 opacity-80">{{ day.time }}</span>
				</div>
			</div>

			<div class="grid grid-cols-4 gap-2 mt-4 pt-3 border-t border-gray-100 text-center">
				<div v-for="item in recapItems" :key="item.key">
					<div class="flex items-center justify-center gap-1 text-[11px] text-gray-500">
						<span class="h-2 w-2 rounded-full" :class="item.dot"></span>{{ item.label }}
					</div>
					<div class="text-lg font-semibold text-gray-900">{{ recap?.[item.key] ?? 0 }}</div>
				</div>
			</div>
		</div>

		<div class="bg-white rounded-xl border border-gray-100 shadow-sm">
			<div class="flex items-center justify-between px-4 pt-3 pb-2">
				<div class="text-base font-semibold text-gray-900">{{ __("Check-in history") }}</div>
				<router-link :to="{ name: 'EmployeeCheckinListView' }" class="text-sm text-[#0047BA]">
					{{ __("View All") }}
				</router-link>
			</div>
			<div
				v-for="day in visibleHistory"
				:key="day.date"
				class="flex items-center justify-between gap-3 px-4 py-2.5 border-t border-gray-100 text-sm"
			>
				<div class="flex items-center gap-3">
					<span class="h-2 w-2 rounded-full shrink-0" :class="dots[day.status]"></span>
					<div>
						<div class="text-gray-900">{{ dayjs(day.date).format("dddd, D MMM") }}</div>
						<div class="text-[12px]" :class="textStyles[day.status]">{{ statusLabel(day.status) }}</div>
					</div>
				</div>
				<div v-if="day.time || day.out" class="text-right text-gray-700 whitespace-nowrap">
					{{ day.time || "--.--" }} – {{ day.out || "--.--" }}
				</div>
			</div>
			<button
				v-if="history.length > HISTORY_LIMIT"
				class="w-full px-4 py-3 border-t border-gray-100 text-sm text-[#0047BA]"
				@click="showAll = !showAll"
			>
				{{ showAll ? __("Show less") : __("Show all ({0})", [history.length]) }}
			</button>
			<div v-if="!history.length" class="px-4 py-3 border-t border-gray-100 text-sm text-gray-400">
				{{ __("No check-ins this month") }}
			</div>
		</div>
	</div>
</template>

<script setup>
import { computed, inject, ref, watch } from "vue"
import { createResource, FeatherIcon } from "frappe-ui"

const __ = inject("$translate")
const dayjs = inject("$dayjs")

const month = ref(dayjs().startOf("month"))

const calendar = createResource({
	url: "imogi_payroll.api.mobile.get_my_attendance_month",
	makeParams: () => ({ month: month.value.format("YYYY-MM") }),
})
watch(month, () => calendar.reload(), { immediate: true })

const shift = (delta) => (month.value = month.value.add(delta, "month"))

const days = computed(() => calendar.data?.days || [])
const recap = computed(() => calendar.data?.recap)
// Senin di kolom pertama (sama dengan strip beranda)
const leadingBlanks = computed(() => (month.value.day() + 6) % 7)
const weekdayNames = computed(() => [1, 2, 3, 4, 5, 6, 0].map((d) => dayjs().day(d).format("dd")))

// Riwayat: hari yang sudah lewat (terbaru di atas), tanpa hari libur kosong
const history = computed(() =>
	days.value
		.filter((d) => ["present", "late", "absent", "leave"].includes(d.status) || d.time || d.out)
		.slice()
		.reverse()
)

// Riwayat dibatasi 7 baris supaya tombol Koreksi absen tidak terdorong jauh ke bawah
const HISTORY_LIMIT = 7
const showAll = ref(false)
watch(month, () => (showAll.value = false))
const visibleHistory = computed(() => (showAll.value ? history.value : history.value.slice(0, HISTORY_LIMIT)))

const dots = {
	present: "bg-green-500",
	late: "bg-yellow-500",
	absent: "bg-red-500",
	leave: "bg-[#0047BA]",
	holiday: "bg-gray-300",
	upcoming: "bg-gray-300",
}

const styles = {
	present: "bg-green-50 text-green-700",
	late: "bg-yellow-50 text-yellow-700",
	absent: "bg-red-50 text-red-600",
	leave: "bg-blue-50 text-[#0047BA]",
	holiday: "bg-gray-100 text-gray-400",
	upcoming: "text-gray-400",
}
const textStyles = {
	present: "text-green-700",
	late: "text-yellow-700",
	absent: "text-red-600",
	leave: "text-[#0047BA]",
	holiday: "text-gray-400",
	upcoming: "text-gray-400",
}
const statusLabel = (status) =>
	({
		present: __("On time"),
		late: __("Late"),
		absent: __("Absent"),
		leave: __("Leave"),
		holiday: __("Off"),
	})[status] || ""

const recapItems = [
	{ key: "present", label: __("Present"), dot: "bg-green-500" },
	{ key: "late", label: __("Late"), dot: "bg-yellow-500" },
	{ key: "absent", label: __("Absent"), dot: "bg-red-500" },
	{ key: "leave", label: __("Leave"), dot: "bg-[#0047BA]" },
]
</script>
