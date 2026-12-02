<template>
	<!-- Otoexpert: baris lembur di daftar "Pengajuan saya" (plan-hrms-mobile-ui.md) -->
	<ListItem>
		<template #left>
			<OvertimeIcon class="h-5 w-5 text-gray-500" />
			<div class="flex flex-col items-start gap-1.5">
				<div class="text-base font-normal text-gray-800">{{ __("Overtime") }}</div>
				<div class="text-xs font-normal text-gray-500">
					{{ dayjs(props.doc.overtime_date).format("D MMM YYYY") }}
					<span class="whitespace-pre"> &middot; </span>
					{{ __("{0} hours", [props.doc.total_hours]) }}
				</div>
			</div>
		</template>
		<template #right>
			<Badge variant="outline" :theme="colorMap[state] || 'orange'" :label="__(state)" size="md" />
			<FeatherIcon name="chevron-right" class="h-5 w-5 text-gray-500" />
		</template>
	</ListItem>
</template>

<script setup>
import { computed, inject } from "vue"
import { FeatherIcon, Badge } from "frappe-ui"

import ListItem from "@/components/ListItem.vue"
import OvertimeIcon from "@/components/icons/OvertimeIcon.vue"

const __ = inject("$translate")
const dayjs = inject("$dayjs")

const props = defineProps({
	doc: { type: Object },
	isTeamRequest: { type: Boolean, default: false },
	workflowStateField: { type: String, required: false },
})

const state = computed(() => props.doc.workflow_state || "Draft")

const colorMap = {
	Approved: "green",
	Rejected: "red",
	Draft: "gray",
}
</script>
