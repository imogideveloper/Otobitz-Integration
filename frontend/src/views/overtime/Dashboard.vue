<template>
	<!-- Otoexpert: daftar lembur milik karyawan (plan-hrms-mobile-ui.md) -->
	<BaseLayout :pageTitle="__('My Overtime')">
		<template #body>
			<div class="flex flex-col gap-5 mt-7 mb-7 p-4">
				<div class="grid grid-cols-1 bg-white rounded-xl border border-gray-100 shadow-sm px-4 py-3">
					<div class="text-[12px] text-gray-500">{{ __("Overtime this period") }}</div>
					<div class="text-xl font-semibold text-gray-900">
						{{ __("{0} hours", [homeSummary.data?.overtime_hours ?? 0]) }}
					</div>
					<div v-if="homeSummary.data?.period_start" class="text-[12px] text-gray-500">
						{{ __("Period {0} – {1}", [formatDate(homeSummary.data.period_start), formatDate(homeSummary.data.period_end)]) }}
					</div>
				</div>

				<router-link :to="{ name: 'OvertimeFormView' }" v-slot="{ navigate }">
					<Button @click="navigate" variant="solid" class="py-5 text-base w-full !bg-[#0047BA] hover:!bg-[#003ea3]">
						{{ __("Request Overtime") }}
					</Button>
				</router-link>

				<!-- Lembur tim: hanya tampil bila ada lembur yang menunggu persetujuan user ini -->
				<div v-if="teamOvertime.data?.length" class="flex flex-col bg-white rounded-xl border border-gray-100 shadow-sm">
					<div class="flex items-center justify-between px-4 pt-3 pb-2">
						<div class="text-base font-semibold text-gray-900">{{ __("Team overtime") }}</div>
						<span class="text-[11px] font-medium rounded-full px-2 py-0.5 bg-yellow-100 text-yellow-800">
							{{ __("{0} waiting", [teamOvertime.data.length]) }}
						</span>
					</div>
					<div v-for="item in teamOvertime.data" :key="item.name" class="px-4 py-3 border-t border-gray-100">
						<div class="flex items-start justify-between gap-3">
							<div>
								<div class="text-sm font-medium text-gray-900">{{ item.employee_name }}</div>
								<div class="text-[12px] text-gray-500">
									{{ formatDate(item.overtime_date) }} · {{ __("{0} hours", [item.total_hours]) }} · {{ sessionText(item) }}
								</div>
								<div class="text-[12px] text-gray-500">{{ item.branch }} · {{ __(item.day_type) }}</div>
								<div v-if="item.note" class="text-[12px] text-gray-600 mt-0.5">“{{ item.note }}”</div>
							</div>
							<span class="shrink-0 text-[11px] font-medium rounded-full px-2 py-0.5" :class="stateClass(item.workflow_state)">
								{{ __(item.workflow_state) }}
							</span>
						</div>
						<div class="grid grid-cols-2 gap-2 mt-2">
							<Button variant="outline" :loading="acting === item.name + 'Tolak'" @click="act(item, 'Tolak')">
								{{ __("Reject") }}
							</Button>
							<Button
								variant="solid"
								class="!bg-[#0047BA] hover:!bg-[#003ea3]"
								:loading="acting === item.name + approveAction(item)"
								@click="act(item, approveAction(item))"
							>
								{{ __("Approve") }}
							</Button>
						</div>
					</div>
				</div>

				<div v-if="myOvertime.data?.length" class="flex flex-col bg-white rounded-xl border border-gray-100 shadow-sm">
					<div
						v-for="(item, index) in myOvertime.data"
						:key="item.name"
						class="flex flex-row items-center justify-between gap-3 p-4"
						:class="index < myOvertime.data.length - 1 && 'border-b border-gray-100'"
					>
						<div class="flex flex-col gap-0.5">
							<div class="text-base text-gray-900 font-medium">
								{{ formatDate(item.overtime_date) }} · {{ __("{0} hours", [item.total_hours]) }}
							</div>
							<div class="text-[12px] text-gray-500">
								{{ __(item.day_type) }} · {{ sessionText(item) }}
							</div>
						</div>
						<span class="shrink-0 text-[11px] font-medium rounded-full px-2 py-0.5" :class="stateClass(item.workflow_state)">
							{{ __(item.workflow_state || "Draft") }}
						</span>
					</div>
				</div>

				<EmptyState
					v-else-if="!myOvertime.loading"
					:message="__('No overtime yet')"
				/>
			</div>
		</template>
	</BaseLayout>
</template>

<script setup>
import { inject, ref } from "vue"
import { onIonViewWillEnter } from "@ionic/vue"
import { createResource, call, toast } from "frappe-ui"

import BaseLayout from "@/components/BaseLayout.vue"
import { homeSummary, myOvertime } from "@/data/homeSummary"

const __ = inject("$translate")
const dayjs = inject("$dayjs")

const formatDate = (value) => dayjs(value).format("D MMM YYYY")
const formatTime = (value) => (value ? String(value).slice(0, 5).replace(":", ".") : "")

const sessionText = (item) =>
	[[item.ot1_from, item.ot1_to], [item.ot2_from, item.ot2_to]]
		.filter(([from, to]) => from && to)
		.map(([from, to]) => `${formatTime(from)}–${formatTime(to)}`)
		.join(", ")

const stateClass = (state) => {
	if (state === "Approved") return "bg-green-100 text-green-800"
	if (state === "Rejected") return "bg-red-100 text-red-800"
	if (state === "Pending Atasan" || state === "Pending HR") return "bg-yellow-100 text-yellow-800"
	return "bg-gray-100 text-gray-700"
}

// Lembur tim (atasan / HR Manager): setujui atau tolak lewat workflow yang sudah ada
const teamOvertime = createResource({ url: "imogi_payroll.api.mobile.get_team_overtime" })
const acting = ref("")
const approveAction = (item) => (item.workflow_state === "Pending HR" ? "Setujui HR" : "Setujui Atasan")

const act = (item, action) => {
	if (action === "Tolak" && !window.confirm(__("Reject overtime for {0}?", [item.employee_name]))) return
	acting.value = item.name + action
	call("imogi_payroll.api.mobile.act_on_overtime", { name: item.name, action })
		.then(() => {
			toast({
				title: __("Success"),
				text: action === "Tolak" ? __("Overtime rejected") : __("Overtime approved"),
				icon: "check-circle",
				position: "bottom-center",
				iconClasses: "text-green-500",
			})
			teamOvertime.reload()
		})
		.catch((error) => {
			toast({
				title: __("Error"),
				text: error.messages?.[0] || error.message,
				icon: "alert-circle",
				position: "bottom-center",
				iconClasses: "text-red-500",
			})
		})
		.finally(() => {
			acting.value = ""
		})
}

const load = () => {
	myOvertime.reload()
	homeSummary.reload()
	teamOvertime.reload()
}

onIonViewWillEnter(load)
</script>
