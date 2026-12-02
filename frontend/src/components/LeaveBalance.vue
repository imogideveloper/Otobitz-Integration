<template>
	<div class="flex flex-col w-full">
		<div class="flex flex-row justify-between items-center px-4">
			<div class="text-base text-gray-900 font-semibold">{{ __("Leave Balance") }} </div>
			<router-link
				:to="{ name: 'LeaveApplicationListView' }"
				v-slot="{ navigate }"
			>
				<div
					@click="navigate"
					class="text-sm text-[#0047BA] cursor-pointer"
				>
					{{ __("View Leave History") }}
				</div>
			</router-link>
		</div>

		<!-- Leave Balance Dashboard -->
		<div
			class="flex flex-row gap-4 overflow-x-auto py-2 mt-3"
			v-if="hasBalance"
		>
			<div
				v-for="(allocation, leave_type, index) in leaveBalance.data"
				:key="leave_type"
				class="flex flex-col bg-white rounded-xl border border-gray-100 shadow-sm gap-2 p-4 items-start first:ml-4 last:mr-4"
			>
				<SemicircleChart
					:percentage="allocation.balance_percentage"
					:colorClass="getChartColor(index)"
				/>
				<div class="text-gray-800 font-bold text-base">
					{{ `${allocation.balance_leaves}/${allocation.allocated_leaves}` }}
				</div>
				<div class="text-gray-600 font-normal text-sm w-24 leading-4">
					{{ __("{0} balance", [__(leave_type, null, "Leave Type")]) }}
				</div>
			</div>
		</div>

		<div v-else class="mx-4 mt-3 bg-white rounded-xl border border-gray-100 shadow-sm p-4 text-sm text-gray-500 text-center">
			{{ __("You have no leaves allocated") }}
		</div>
	</div>
</template>

<script setup>
import SemicircleChart from "@/components/SemicircleChart.vue"
import { leaveBalance } from "@/data/leaves"
import { computed, inject } from "vue"

const __ = inject("$translate")
// Otoexpert: API mengembalikan {} bila belum ada jatah cuti; {} dianggap "ada data" oleh v-if lama
const hasBalance = computed(() => Object.keys(leaveBalance.data || {}).length > 0)
const getChartColor = (index) => {
	// note: tw colors - rose-400, pink-400 & purple-500 of the old frappeui palette #918ef5
	// Otoexpert: warna merek (biru, merah, biru tua) menggantikan rose/pink/ungu bawaan
	const chartColors = ["text-[#0047BA]", "text-[#EC1C24]", "text-[#002D5D]"]
	return chartColors[index % chartColors.length]
}
</script>
