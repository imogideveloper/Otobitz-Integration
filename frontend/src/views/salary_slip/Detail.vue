<template>
	<ion-page>
		<ion-content :fullscreen="true">
			<!-- Otoexpert: tampilan slip gaji ala app, menggantikan FormView bertab (plan-hrms-mobile-ui.md).
			     BPJS perusahaan dipisah ke "Ditanggung perusahaan"; baris "Contra ..." disembunyikan karena
			     hanya penyeimbang (saling hapus dengan BPJS perusahaan di Earnings). Gaji diterima tetap = net_pay. -->
			<div class="flex flex-col min-h-full w-full bg-gray-50 sm:w-96">
				<header class="flex flex-row bg-white shadow-sm py-4 px-3 items-center sticky top-0 z-10">
					<Button variant="ghost" class="!pl-0 hover:bg-white" @click="router.back()">
						<FeatherIcon name="chevron-left" class="h-5 w-5" />
					</Button>
					<h2 class="text-xl font-semibold text-gray-900">{{ __("Salary slip") }}</h2>
				</header>

				<div v-if="slip.loading && !doc" class="flex justify-center p-10">
					<LoadingIndicator class="w-6 h-6 text-gray-500" />
				</div>

				<div v-else-if="doc" class="flex flex-col gap-4 p-4 pb-28">
					<!-- Ringkasan -->
					<div class="rounded-2xl p-5 text-white" style="background: #0047ba">
						<div class="text-[13px] text-blue-100">
							{{ formatPeriod(doc.start_date, doc.end_date) }}
						</div>
						<div class="text-[13px] text-blue-100 mt-3">{{ __("Take home pay") }}</div>
						<div class="text-[28px] font-bold leading-tight">{{ money(doc.net_pay) }}</div>
						<div class="grid grid-cols-2 gap-2 mt-4">
							<div class="rounded-xl bg-white/15 px-3 py-2">
								<div class="text-[12px] text-blue-100">{{ __("Total income") }}</div>
								<div class="text-[15px] font-semibold">{{ money(incomeTotal) }}</div>
							</div>
							<div class="rounded-xl bg-white/15 px-3 py-2">
								<div class="text-[12px] text-blue-100">{{ __("Total deductions") }}</div>
								<div class="text-[15px] font-semibold">{{ money(deductionTotal) }}</div>
							</div>
						</div>
					</div>

					<!-- Info singkat -->
					<div class="bg-white rounded-xl border border-gray-100 shadow-sm px-4 py-3 grid grid-cols-2 gap-y-2 text-sm">
						<div class="text-gray-500">{{ __("Branch") }}</div>
						<div class="text-right text-gray-900">{{ doc.branch || "-" }}</div>
						<div class="text-gray-500">{{ __("Designation") }}</div>
						<div class="text-right text-gray-900">{{ doc.designation || "-" }}</div>
						<div class="text-gray-500">{{ __("Paid days") }}</div>
						<div class="text-right text-gray-900">
							{{ __("{0} of {1} days", [num(doc.payment_days), num(doc.total_working_days)]) }}
						</div>
					</div>

					<!-- Pendapatan / Potongan / Ditanggung perusahaan -->
					<div
						v-for="section in sections"
						:key="section.title"
						class="bg-white rounded-xl border border-gray-100 shadow-sm"
					>
						<div class="flex items-center justify-between px-4 pt-3 pb-2">
							<div class="text-base font-semibold text-gray-900">{{ section.title }}</div>
							<div class="text-sm font-semibold" :class="section.totalClass">{{ money(section.total) }}</div>
						</div>
						<div v-if="section.note" class="px-4 -mt-1 pb-2 text-[12px] text-gray-500">{{ section.note }}</div>
						<div
							v-for="row in section.rows"
							:key="row.salary_component"
							class="flex items-center justify-between gap-3 px-4 py-2.5 border-t border-gray-100 text-sm"
						>
							<span class="text-gray-700">{{ row.salary_component }}</span>
							<span class="text-gray-900 whitespace-nowrap">{{ money(row.amount) }}</span>
						</div>
						<div v-if="!section.rows.length" class="px-4 py-2.5 border-t border-gray-100 text-sm text-gray-400">-</div>
					</div>
				</div>

				<!-- Unduh PDF -->
				<div
					v-if="doc"
					class="px-4 pt-4 pb-4 standalone:pb-safe-bottom sm:w-96 bg-white fixed bottom-0 w-full border-t z-20"
				>
					<ErrorMessage :message="downloadError" class="mb-2" />
					<Button
						class="w-full rounded py-5 text-base !bg-[#0047BA] hover:!bg-[#003ea3]"
						@click="downloadPDF"
						variant="solid"
						:loading="loading"
					>
						<template #prefix>
							<FeatherIcon name="download" class="w-4" />
						</template>
						{{ __("Download PDF") }}
					</Button>
				</div>
			</div>
		</ion-content>
	</ion-page>
</template>

<script setup>
import { computed, inject, ref } from "vue"
import { useRouter } from "vue-router"
import { IonPage, IonContent } from "@ionic/vue"

import { createDocumentResource, ErrorMessage, FeatherIcon, LoadingIndicator } from "frappe-ui"

import { formatCurrency } from "@/utils/formatters"

const props = defineProps({
	id: {
		type: String,
		required: true,
	},
})

const __ = inject("$translate")
const dayjs = inject("$dayjs")
const router = useRouter()

const downloadError = ref("")
const loading = ref(false)

const slip = createDocumentResource({
	doctype: "Salary Slip",
	name: props.id,
	auto: true,
})
const doc = computed(() => slip.doc)

// Komponen BPJS perusahaan ("... Employer", termasuk salinan "... Employer HO") dan penyeimbangnya ("Contra ...")
const isEmployerShare = (row) => /Employer( HO)?$/.test(row.salary_component || "")
const isContra = (row) => (row.salary_component || "").startsWith("Contra ")
const nonZero = (row) => Math.abs(Number(row.amount) || 0) > 0
const sum = (rows) => rows.reduce((total, row) => total + (Number(row.amount) || 0), 0)

const incomeRows = computed(() => (doc.value?.earnings || []).filter((r) => nonZero(r) && !isEmployerShare(r)))
const deductionRows = computed(() => (doc.value?.deductions || []).filter((r) => nonZero(r) && !isContra(r)))
const employerRows = computed(() => (doc.value?.earnings || []).filter((r) => nonZero(r) && isEmployerShare(r)))

const incomeTotal = computed(() => sum(incomeRows.value))
const deductionTotal = computed(() => sum(deductionRows.value))

const sections = computed(() => {
	const list = [
		{ title: __("Income"), rows: incomeRows.value, total: incomeTotal.value, totalClass: "text-green-700" },
		{ title: __("Deductions"), rows: deductionRows.value, total: deductionTotal.value, totalClass: "text-red-600" },
	]
	if (employerRows.value.length) {
		list.push({
			title: __("Paid by company"),
			note: __("BPJS contributions paid by the company, not deducted from your salary."),
			rows: employerRows.value,
			total: sum(employerRows.value),
			totalClass: "text-gray-700",
		})
	}
	return list
})

const money = (value) => formatCurrency(Number(value) || 0, doc.value?.currency || "IDR")
const num = (value) => Number(value || 0).toLocaleString()
const formatPeriod = (start, end) => `${dayjs(start).format("D MMM")} – ${dayjs(end).format("D MMM YYYY")}`

function downloadPDF() {
	const salarySlipName = doc.value?.name
	loading.value = true

	let headers = { "X-Frappe-Site-Name": window.location.hostname }
	if (window.csrf_token) {
		headers["X-Frappe-CSRF-Token"] = window.csrf_token
	}

	fetch("/api/method/hrms.api._download_pdf", {
		method: "POST",
		headers,
		body: new URLSearchParams({doctype: "Salary Slip" ,docname: salarySlipName }),
		responseType: "blob",
	})
		.then((response) => {
			if (response.ok) {
				return response.blob()
			} else {
				downloadError.value = __("Failed to download PDF")
			}
		})
		.then((blob) => {
			if (!blob) return
			const blobUrl = window.URL.createObjectURL(blob)
			const link = document.createElement("a")
			link.href = blobUrl
			link.download = `${salarySlipName}.pdf`
			link.click()

			setTimeout(() => {
				window.URL.revokeObjectURL(blobUrl)
			}, 3000)
		})
		.catch((error) => {
			downloadError.value = `Failed to download PDF: ${error.message}`
		})
		.finally(() => {
			loading.value = false
		})
}
</script>
