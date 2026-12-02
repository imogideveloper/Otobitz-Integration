<template>
	<!-- Otoexpert: slip gaji terakhir + libur berikutnya (plan-hrms-mobile-ui.md) -->
	<div class="flex flex-col gap-3 w-full">
		<div class="bg-white rounded-xl border border-gray-100 shadow-sm p-4">
			<div class="flex items-center justify-between">
				<div class="text-base font-semibold text-gray-900">{{ __("Latest salary slip") }}</div>
				<button
					v-if="slip"
					class="p-1 text-gray-500"
					:aria-label="showAmount ? __('Hide amount') : __('Show amount')"
					@click="toggleAmount"
				>
					<FeatherIcon :name="showAmount ? 'eye' : 'eye-off'" class="h-5 w-5" />
				</button>
			</div>
			<router-link
				v-if="slip"
				:to="{ name: 'SalarySlipDetailView', params: { id: slip.name } }"
				class="flex items-center justify-between mt-1"
			>
				<div>
					<div class="text-xs text-gray-500">
						{{ dayjs(slip.start_date).format("D MMM") }} – {{ dayjs(slip.end_date).format("D MMM YYYY") }}
					</div>
					<div class="text-xl font-semibold text-gray-900 mt-0.5">
						{{ showAmount ? formatCurrency(slip.net_pay, slip.currency) : "Rp ••••••••" }}
					</div>
					<div class="text-[11px] text-gray-500">{{ __("Take home pay") }}</div>
				</div>
				<FeatherIcon name="chevron-right" class="h-5 w-5 text-gray-400" />
			</router-link>
			<div v-else class="text-sm text-gray-500 mt-1">{{ __("No salary slips found") }}</div>
		</div>

		<div v-if="holiday" class="bg-white rounded-xl border border-gray-100 shadow-sm p-4 flex items-center gap-3">
			<div class="h-10 w-10 shrink-0 rounded-xl bg-[#EC1C24]/10 flex items-center justify-center">
				<FeatherIcon name="calendar" class="h-5 w-5 text-[#EC1C24]" />
			</div>
			<div class="min-w-0">
				<div class="text-xs text-gray-500">{{ __("Next holiday") }}</div>
				<div class="text-sm font-semibold text-gray-900 truncate">{{ holiday.description }}</div>
				<div class="text-xs text-gray-500">
					{{ dayjs(holiday.date).format("dddd, D MMM YYYY") }} ·
					{{ holiday.days_left === 0 ? __("Today") : __("in {0} days", [holiday.days_left]) }}
				</div>
			</div>
		</div>
	</div>
</template>

<script setup>
import { computed, inject, ref } from "vue"
import { FeatherIcon } from "frappe-ui"

import { homeSummary } from "@/data/homeSummary"
import { formatCurrency } from "@/utils/formatters"

const __ = inject("$translate")
const dayjs = inject("$dayjs")

const slip = computed(() => homeSummary.data?.last_salary_slip)
const holiday = computed(() => homeSummary.data?.next_holiday)

// Nominal gaji disembunyikan secara default; pilihan disimpan di perangkat ini saja
const STORAGE_KEY = "hrms:show_salary_amount"
const readPref = () => {
	try {
		return localStorage.getItem(STORAGE_KEY) === "1"
	} catch {
		return false
	}
}
const showAmount = ref(readPref())
const toggleAmount = () => {
	showAmount.value = !showAmount.value
	try {
		localStorage.setItem(STORAGE_KEY, showAmount.value ? "1" : "0")
	} catch {
		// abaikan: mode privat / storage diblokir
	}
}
</script>
