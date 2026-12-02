<template>
	<BaseLayout :pageTitle="__('Leaves & Holidays')">
		<template #body>
			<div class="flex flex-col items-center mt-7 mb-7 py-4">
				<LeaveBalance />

				<div class="flex flex-col gap-7 mt-5 px-4 w-full">
					<router-link
						:to="{ name: 'LeaveApplicationFormView' }"
						v-slot="{ navigate }"
					>
						<Button
							@click="navigate"
							variant="solid"
							class="py-5 text-base w-full !bg-[#0047BA] hover:!bg-[#003ea3]"
						>
							{{ __("Request a Leave") }}
						</Button>
					</router-link>
					<!-- Otoexpert: cuti tim yang menunggu persetujuan atasan ini -->
					<div v-if="pendingTeamLeaves.length">
						<div class="flex items-center gap-2">
							<div class="text-base text-gray-900 font-semibold">{{ __("Needs your approval") }}</div>
							<span class="text-xs font-semibold rounded-full bg-[#EC1C24] text-white px-2 py-0.5">
								{{ pendingTeamLeaves.length }}
							</span>
						</div>
						<RequestList
							:component="markRaw(LeaveRequestItem)"
							:items="pendingTeamLeaves"
							:teamRequests="true"
						/>
					</div>
					<div>
						<div class="text-base text-gray-900 font-semibold">{{ __('Recent Leaves') }} </div>
						<RequestList
							:component="markRaw(LeaveRequestItem)"
							:items="myLeaves.data"
							:addListButton="true"
							listButtonRoute="LeaveApplicationListView"
						/>
					</div>
					<Holidays />
				</div>
			</div>
		</template>
	</BaseLayout>
</template>

<script setup>
import { markRaw, computed } from "vue"

import BaseLayout from "@/components/BaseLayout.vue"
import LeaveBalance from "@/components/LeaveBalance.vue"
import RequestList from "@/components/RequestList.vue"
import LeaveRequestItem from "@/components/LeaveRequestItem.vue"
import Holidays from "@/components/Holidays.vue"

import { myLeaves, teamLeaves } from "@/data/leaves"

teamLeaves.reload()
const pendingTeamLeaves = computed(() =>
	// server sudah membatasi ke draft (docstatus 0) dengan leave_approver = user ini
	(teamLeaves.data || []).filter((leave) => leave.status === "Open")
)
</script>
