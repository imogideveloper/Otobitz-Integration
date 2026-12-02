<template>
	<div class="w-full">
		<!-- Kartu absen ringkas (plan-hrms-mobile-ui.md): jam live, jadwal dan jam absen -->
		<!-- Latar mengikuti waktu (pagi/siang/sore/malam) dari jam perangkat, lihat SkyBackdrop.vue -->
		<div
			class="rounded-2xl p-4 text-white relative overflow-hidden transition-[background] duration-1000"
			:style="{ background: skyBackground[skyPhase] }"
		>
			<SkyBackdrop :phase="skyPhase" />
			<div class="relative flex items-start justify-between gap-2">
				<div>
					<div class="text-[13px] text-white/80">
						{{ __("{0}, {1}", [greeting, employee?.data?.first_name]) }}
						<span v-if="summary?.branch"> · {{ summary.branch }}</span>
					</div>
					<!-- Otoexpert: jam live, berdetak tiap detik dari jam perangkat -->
					<div class="text-[30px] leading-none font-bold tabular-nums tracking-tight mt-2">
						{{ dayjs(now).format("HH.mm") }}<span class="text-[18px] font-semibold text-white/70">.{{ dayjs(now).format("ss") }}</span>
					</div>
					<div class="text-[15px] font-semibold mt-1.5">
						{{ dayjs(now).format("dddd, D MMMM YYYY") }}
					</div>
				</div>
				<router-link
					v-if="settings.data?.allow_employee_checkin_from_mobile_app"
					:to="{ name: 'EmployeeCheckinListView' }"
					class="shrink-0 rounded-full bg-white/15 p-2"
					:aria-label="__('Employee Checkin History')"
				>
					<FeatherIcon name="list" class="h-4 w-4 text-white" />
				</router-link>
			</div>

			<div class="relative grid grid-cols-2 gap-2 mt-3">
				<div class="rounded-xl bg-white/15 px-3 py-2">
					<div class="text-[12px] text-white/80">{{ __("In") }}</div>
					<div class="flex items-center gap-1.5">
						<span class="text-[18px] font-semibold">{{ formatHour(summary?.first_in) }}</span>
						<span
							v-if="summary?.first_in"
							class="text-[11px] font-medium rounded-full px-2 py-0.5"
							:class="summary.is_late ? 'bg-[#EC1C24] text-white' : 'bg-green-100 text-green-800'"
						>
							{{ summary.is_late ? __("Late") : __("On time") }}
						</span>
					</div>
				</div>
				<div class="rounded-xl bg-white/15 px-3 py-2">
					<div class="text-[12px] text-white/80">{{ __("Out") }}</div>
					<div class="text-[18px] font-semibold">{{ formatHour(summary?.last_out) }}</div>
				</div>
			</div>
		</div>

		<!-- Check In / Out Button -->
		<!-- Otoexpert: sudah masuk dan pulang hari ini -> tidak bisa absen lagi (dijaga juga di server) -->
		<div
			v-if="settings.data?.allow_employee_checkin_from_mobile_app && attendanceDone"
			class="w-full mt-3 py-3 rounded-lg bg-green-50 border border-green-100 text-green-800 text-sm font-medium flex items-center justify-center gap-2"
		>
			<FeatherIcon name="check-circle" class="h-4 w-4" />
			{{ __("Attendance for today is complete") }}
		</div>
		<template v-else-if="settings.data?.allow_employee_checkin_from_mobile_app">
			<Button
				class="w-full mt-3 py-5 text-base font-semibold drop-shadow-sm"
				id="open-checkin-modal"
				:variant="nextAction.action === 'IN' ? 'solid' : 'subtle'"
				:theme="nextAction.action === 'IN' ? 'green' : 'red'"
				:loading="checkins.list.loading"
				@click="handleEmployeeCheckin"
			>
				<template #prefix>
					<FeatherIcon :name="nextAction.action === 'IN' ? 'log-in' : 'log-out'" class="w-4" />
				</template>
				{{ nextAction.label }}
			</Button>
		</template>

		<div v-else class="font-medium text-sm text-gray-500 mt-3 text-center">
			{{ dayjs(now).format("ddd, D MMMM, YYYY") }}
		</div>
	</div>

	<ion-modal
		v-if="settings.data?.allow_employee_checkin_from_mobile_app"
		ref="modal"
		trigger="open-checkin-modal"
		:initial-breakpoint="1"
		:breakpoints="[0, 1]"
	>
		<div class="h-120 w-full flex flex-col items-center justify-center gap-5 p-4 mb-5">
			<div class="flex flex-col gap-1.5 mt-2 items-center justify-center">
				<div class="font-bold text-xl">
					{{ dayjs(checkinTimestamp).format("hh:mm:ss a") }}
				</div>
				<div class="font-medium text-gray-500 text-sm">
					{{ dayjs().format("D MMM, YYYY") }}
				</div>
			</div>

			<template v-if="needsLocation">
				<div
					class="inline-flex items-center gap-1.5 rounded-full px-3 py-1 text-xs font-medium"
					:class="locationReady ? 'bg-green-50 text-green-700' : 'bg-gray-100 text-gray-500'"
				>
					<FeatherIcon :name="locationReady ? 'map-pin' : 'loader'" class="h-3.5 w-3.5" />
					<span>{{ locationStatus }}</span>
				</div>

				<!-- Otoexpert: geofence cabang (dicek ulang di server, checkin_gate.py) -->
				<div
					v-if="geofence"
					class="w-full rounded-xl px-3 py-2 text-sm text-center"
					:class="geofenceBlocked && (geofence.missing || locationReady) ? 'bg-red-50 text-red-700' : 'bg-green-50 text-green-800'"
				>
					<template v-if="geofence.missing">
						{{ __("Check-in location for branch {0} is not set yet. Contact HR.", [geofence.branch]) }}
					</template>
					<template v-else-if="!locationReady">
						{{ __("Checking your distance to {0}...", [geofence.branch]) }}
					</template>
					<template v-else-if="geofenceBlocked">
						{{ __("You are {0} m from {1}. Check-in is only allowed within {2} m.", [distanceToBranch, geofence.branch, geofence.radius]) }}
					</template>
					<template v-else>
						{{ __("You are {0} m from {1}, within the check-in area.", [distanceToBranch, geofence.branch]) }}
					</template>
				</div>

				<div class="rounded-xl border-4 border-[#0047BA]/10 translate-z-0 block overflow-hidden w-full h-170">
					<iframe
						width="100%"
						height="170"
						frameborder="0"
						scrolling="no"
						marginheight="0"
						marginwidth="0"
						style="border: 0"
						:src="`https://maps.google.com/maps?q=${latitude},${longitude}&hl=en&z=15&amp;output=embed`"
					>
					</iframe>
				</div>
			</template>

			<Button
				:loading="checkins.insert.loading"
				:disabled="geofenceBlocked"
				variant="solid"
				:theme="nextAction.action === 'IN' ? 'green' : 'red'"
				class="w-full py-5 text-sm"
				@click="submitLog(nextAction.action)"
			>
				{{ __("Confirm {0}", [nextAction.label]) }}
			</Button>
		</div>
	</ion-modal>
</template>

<script setup>
import { createListResource, toast, FeatherIcon, Button } from "frappe-ui"
import { computed, inject, ref, onMounted, onBeforeUnmount } from "vue"
import { IonModal, modalController } from "@ionic/vue"

import { formatTimestamp } from "@/utils/formatters"
import { settings } from "@/data/settings"
import { homeSummary } from "@/data/homeSummary"
import SkyBackdrop from "@/components/SkyBackdrop.vue"

const DOCTYPE = "Employee Checkin"

const socket = inject("$socket")
const employee = inject("$employee")
const dayjs = inject("$dayjs")
const __ = inject("$translate")
const checkinTimestamp = ref(null)
const latitude = ref(0)
const longitude = ref(0)
const locationStatus = ref("")
const locationReady = ref(false)

const now = ref(new Date())
let clockInterval = null

const greeting = computed(() => {
	const hour = dayjs(now.value).hour()
	// Teks sumber English, diterjemahkan ke "Selamat pagi/siang/sore/malam" (imogi_payroll/locale/id.po)
	if (hour < 11) return __("Good morning")
	if (hour < 15) return __("Good day")
	if (hour < 18) return __("Good afternoon")
	return __("Good evening")
})

// Suasana kartu menurut jam perangkat (tanpa API): pagi 04.00-10.59, siang 11.00-14.59,
// sore 15.00-18.29, malam 18.30-03.59. `now` diperbarui tiap detik.
const skyPhase = computed(() => {
	const minutes = dayjs(now.value).hour() * 60 + dayjs(now.value).minute()
	if (minutes >= 4 * 60 && minutes < 11 * 60) return "morning"
	if (minutes >= 11 * 60 && minutes < 15 * 60) return "day"
	if (minutes >= 15 * 60 && minutes < 18 * 60 + 30) return "evening"
	return "night"
})
const skyBackground = {
	morning: "linear-gradient(160deg, #2F86D1 0%, #5BAAE6 60%, #8CCBF2 100%)",
	day: "linear-gradient(160deg, #003A99 0%, #0047BA 55%, #1E6FE0 100%)",
	evening: "linear-gradient(165deg, #7C2D12 0%, #D9541E 55%, #F59E0B 100%)",
	night: "linear-gradient(170deg, #0B1530 0%, #13204A 60%, #1E2A5A 100%)",
}

// Ringkasan hari ini dari server (jadwal shift, jam masuk/pulang, terlambat)
const summary = computed(() => homeSummary.data)
homeSummary.reload()

const formatHour = (value) => (value ? dayjs(value).format("HH.mm") : "--.--")

const checkins = createListResource({
	doctype: DOCTYPE,
	fields: ["name", "employee", "employee_name", "log_type", "time", "device_id"],
	filters: {
		employee: employee.data.name,
	},
	orderBy: "time desc",
})
checkins.reload()

const lastLog = computed(() => {
	if (!checkins.data?.length) return {}
	return checkins.data[0]
})

const lastLogType = computed(() => {
	return lastLog?.value?.log_type === "IN" ? "check-in" : "check-out"
})

// Otoexpert: tombol ditentukan dari absen HARI INI (bukan log terakhir sepanjang masa), supaya
// lupa absen pulang kemarin tidak membuat tombol hari ini jadi "Absen pulang".
const attendanceDone = computed(() => Boolean(summary.value?.first_in && summary.value?.last_out))

const nextAction = computed(() => {
	if (summary.value) {
		return summary.value.first_in
			? { action: "OUT", label: __("Check Out") }
			: { action: "IN", label: __("Check In") }
	}
	return lastLog?.value?.log_type === "IN"
		? { action: "OUT", label: __("Check Out") }
		: { action: "IN", label: __("Check In") }
})

// Otoexpert: geofence cabang dari get_home_summary (null = bebas lokasi)
const geofence = computed(() => summary.value?.geofence || null)
const needsLocation = computed(() => Boolean(settings.data?.allow_geolocation_tracking || geofence.value))

// Jarak (meter) ke titik cabang, rumus haversine yang sama dengan server
const distanceToBranch = computed(() => {
	const fence = geofence.value
	if (!fence || fence.missing || !locationReady.value) return null
	const toRad = (deg) => (deg * Math.PI) / 180
	const dLat = toRad(latitude.value - fence.latitude)
	const dLng = toRad(longitude.value - fence.longitude)
	const a =
		Math.sin(dLat / 2) ** 2 +
		Math.cos(toRad(fence.latitude)) * Math.cos(toRad(latitude.value)) * Math.sin(dLng / 2) ** 2
	return Math.round(2 * 6371000 * Math.asin(Math.sqrt(a)))
})

// Tombol konfirmasi dimatikan selama lokasi belum terbaca atau di luar radius
const geofenceBlocked = computed(() => {
	const fence = geofence.value
	if (!fence) return false
	if (fence.missing || !locationReady.value) return true
	return distanceToBranch.value > fence.radius
})

function handleLocationSuccess(position) {
	latitude.value = position.coords.latitude
	longitude.value = position.coords.longitude
	locationReady.value = true

	locationStatus.value = [
		__("Latitude: {0}°", [Number(latitude.value).toFixed(5)]),
		__("Longitude: {0}°", [Number(longitude.value).toFixed(5)]),
	].join(", ")
}

function handleLocationError(error) {
	locationReady.value = false
	locationStatus.value = __("Unable to retrieve your location")
	if (error) locationStatus.value += `: ERROR(${error.code}): ${error.message}`
}

const fetchLocation = () => {
	if (!navigator.geolocation) {
		locationStatus.value = __("Geolocation is not supported by your current browser")
	} else {
		locationStatus.value = __("Locating...")
		navigator.geolocation.getCurrentPosition(handleLocationSuccess, handleLocationError, {
			enableHighAccuracy: true,
			timeout: 15000,
			maximumAge: 0,
		})
	}
}

const handleEmployeeCheckin = () => {
	checkinTimestamp.value = dayjs().format("YYYY-MM-DD HH:mm:ss")

	if (needsLocation.value) {
		locationReady.value = false
		fetchLocation()
	}
}

const submitLog = (logType) => {
	const actionLabel = logType === "IN" ? __("Check-in") : __("Check-out")

	checkins.insert.submit(
		{
			employee: employee.data.name,
			log_type: logType,
			time: checkinTimestamp.value,
			latitude: latitude.value,
			longitude: longitude.value,
		},
		{
			onSuccess(data) {
				if (!data?.name) {
					toast({
						title: __("Error"),
						text: __("{0} failed!", [actionLabel]),
						icon: "alert-circle",
						position: "bottom-center",
						iconClasses: "text-red-500",
					})
					return
				}

				modalController.dismiss()
				homeSummary.reload()
				toast({
					title: __("Success"),
					text: __("{0} successful!", [actionLabel]),
					icon: "check-circle",
					position: "bottom-center",
					iconClasses: "text-green-500",
				})
			},
			onError(error) {
				let messages = error.messages?.length ? error.messages : [__("{0} failed!", [actionLabel])]

				for (const message of messages) {
					toast({
						title: __("Error"),
						text: message || __("{0} failed!", [actionLabel]),
						icon: "alert-circle",
						position: "bottom-center",
						iconClasses: "text-red-500",
					})
				}
			},
		}
	)
}

onMounted(() => {
	socket.emit("doctype_subscribe", DOCTYPE)
	socket.on("list_update", (data) => {
		if (data.doctype == DOCTYPE) {
			checkins.reload()
			homeSummary.reload()
		}
	})
	// Tiap detik: untuk jam live (juga tanggal/salam/suasana kartu)
	clockInterval = setInterval(() => {
		now.value = new Date()
	}, 1000)
})

onBeforeUnmount(() => {
	socket.emit("doctype_unsubscribe", DOCTYPE)
	socket.off("list_update")
	clearInterval(clockInterval)
})
</script>
