<template>
	<!-- Otoexpert: form ajukan lembur (plan-hrms-mobile-ui.md). Disimpan lewat
	     imogi_payroll.api.mobile.submit_my_overtime -> status "Pending Atasan". -->
	<ion-page>
		<ion-content :fullscreen="true">
			<div class="flex flex-col h-full w-full">
				<div class="w-full h-full bg-white sm:w-96 flex flex-col">
					<header class="flex flex-row bg-white shadow-sm py-4 px-3 items-center sticky top-0 z-[1000]">
						<Button variant="ghost" class="!pl-0 hover:bg-white" @click="router.back()">
							<FeatherIcon name="chevron-left" class="h-5 w-5" />
						</Button>
						<h2 class="text-xl font-semibold text-gray-900">{{ __("Request Overtime") }}</h2>
					</header>

					<div class="bg-gray-50 grow overflow-y-auto">
						<form class="flex flex-col gap-3 p-4" @submit.prevent="submit">
							<div class="bg-white rounded-xl border border-gray-100 shadow-sm p-4">
								<Input :label="__('Overtime Date') + ' *'" type="date" v-model="form.overtime_date" :max="today" required />
							</div>

							<div class="bg-white rounded-xl border border-gray-100 shadow-sm p-4">
								<!-- Input jam bawaan browser: frappe-ui Input tidak merender type="time" -->
								<div class="text-sm font-semibold text-gray-900">{{ __("Session 1") }} *</div>
								<div class="text-[12px] text-gray-500 mb-2">{{ __("Example: 17.00 – 20.00 after work hours") }}</div>
								<div class="grid grid-cols-2 gap-3">
									<label v-for="key in ['ot1_from', 'ot1_to']" :key="key" class="flex flex-col gap-1.5">
										<span class="text-sm text-gray-700">{{ key.endsWith("from") ? __("Start") : __("End") }}</span>
										<input type="time" v-model="form[key]" required class="form-input w-full rounded-lg border-gray-300 bg-gray-50 text-base" />
									</label>
								</div>
								<div class="text-sm font-semibold text-gray-900 mt-4">{{ __("Session 2 (optional)") }}</div>
								<div class="text-[12px] text-gray-500 mb-2">{{ __("Fill in only if overtime is split, for example separated by a break") }}</div>
								<div class="grid grid-cols-2 gap-3">
									<label v-for="key in ['ot2_from', 'ot2_to']" :key="key" class="flex flex-col gap-1.5">
										<span class="text-sm text-gray-700">{{ key.endsWith("from") ? __("Start") : __("End") }}</span>
										<input type="time" v-model="form[key]" class="form-input w-full rounded-lg border-gray-300 bg-gray-50 text-base" />
									</label>
								</div>
								<div v-if="totalHours > 0" class="mt-3 rounded-lg bg-[#0047BA]/5 px-3 py-2 text-sm text-[#0047BA]">
									{{ __("Total {0} hours", [totalHours]) }}
								</div>
							</div>

							<div class="bg-white rounded-xl border border-gray-100 shadow-sm p-4">
								<FormControl
									:label="__('Note') + ' *'"
									type="textarea"
									v-model="form.note"
									:placeholder="__('What work was done during overtime?')"
								/>
							</div>
						</form>
					</div>

					<div class="px-4 pt-4 pb-4 standalone:pb-safe-bottom sm:w-96 bg-white sticky bottom-0 w-full drop-shadow-xl z-40 border-t rounded-t-lg">
						<ErrorMessage class="mb-2" :message="errorMessage" />
						<Button class="w-full rounded-lg py-5 text-base !bg-[#0047BA] hover:!bg-[#003ea3]" :loading="saving" variant="solid" @click="submit">
							{{ __("Submit") }}
						</Button>
					</div>
				</div>
			</div>
		</ion-content>
	</ion-page>
</template>

<script setup>
import { IonPage, IonContent } from "@ionic/vue"
import { useRouter } from "vue-router"
import { FeatherIcon, ErrorMessage, call, toast } from "frappe-ui"
import { computed, inject, reactive, ref } from "vue"

import { homeSummary, myOvertime } from "@/data/homeSummary"

const __ = inject("$translate")
const dayjs = inject("$dayjs")
const router = useRouter()

const today = dayjs().format("YYYY-MM-DD")
const form = reactive({ overtime_date: today, ot1_from: "", ot1_to: "", ot2_from: "", ot2_to: "", note: "" })
const saving = ref(false)

// Pratinjau total jam (hitungan resmi tetap di server, termasuk bobot jenis hari)
const hoursBetween = (from, to) => {
	if (!from || !to) return 0
	const [fh, fm] = from.split(":").map(Number)
	const [th, tm] = to.split(":").map(Number)
	const diff = (th * 60 + tm - (fh * 60 + fm)) / 60
	return diff > 0 ? diff : 0
}
const totalHours = computed(() => {
	const total = hoursBetween(form.ot1_from, form.ot1_to) + hoursBetween(form.ot2_from, form.ot2_to)
	return Math.round(total * 100) / 100
})
const errorMessage = ref("")

const submit = () => {
	errorMessage.value = ""
	if (!form.overtime_date || !form.ot1_from || !form.ot1_to) {
		errorMessage.value = __("Fill in the start and end time of session 1")
		return
	}
	if (!form.note?.trim()) {
		errorMessage.value = __("Fill in the overtime note")
		return
	}
	saving.value = true
	call("imogi_payroll.api.mobile.submit_my_overtime", { ...form })
		.then((result) => {
			myOvertime.reload()
			homeSummary.reload()
			toast({
				title: __("Success"),
				text: result?.no_approver
					? __("Your supervisor has no account yet, so HR will approve this request.")
					: __("Overtime submitted for approval"),
				icon: "check-circle",
				position: "bottom-center",
				iconClasses: "text-green-500",
			})
			router.replace({ name: "OvertimeDashboard" })
		})
		.catch((error) => {
			// Pesan validasi server (duplikat, jam terbalik, dst.) sudah berbahasa Indonesia
			errorMessage.value = error.messages?.join("\n") || error.message
		})
		.finally(() => {
			saving.value = false
		})
}
</script>
