<template>
	<ion-page>
		<ion-content class="ion-padding">
			<!-- Otoexpert: desain disamakan dengan halaman Login (hero biru + lembar putih),
			     menggantikan Dialog abu-abu bawaan. Lihat plan-hrms-mobile-ui.md -->
			<div class="relative flex h-screen w-screen flex-col overflow-hidden bg-white">
				<div
					class="relative flex flex-col items-center justify-center pt-16 pb-24 px-8 overflow-hidden shrink-0"
					style="background: linear-gradient(145deg, #002d5d 0%, #0047ba 65%, #0047ba 100%)"
				>
					<div
						class="absolute -top-10 -left-14 w-56 h-56 rounded-full"
						style="background: rgba(236, 28, 36, 0.25); filter: blur(50px)"
					></div>
					<div
						class="absolute -bottom-16 -right-10 w-48 h-48 rounded-full"
						style="background: rgba(255, 255, 255, 0.12); filter: blur(40px)"
					></div>

					<div class="relative bg-white rounded-2xl shadow-xl px-6 py-4">
						<FrappeHRLogo class="h-7 w-auto" />
					</div>
				</div>

				<div class="relative flex-1 -mt-10 bg-white rounded-t-[28px] px-8 pt-8 overflow-y-auto">
					<div class="flex flex-col items-center text-center sm:w-96 sm:mx-auto">
						<div class="h-14 w-14 rounded-full bg-[#EC1C24]/10 flex items-center justify-center mb-4">
							<FeatherIcon name="user-x" class="h-7 w-7 text-[#EC1C24]" />
						</div>

						<h2 class="text-xl font-bold text-gray-900">
							{{ __("This account isn't registered as an employee") }}
						</h2>

						<div class="mt-4 w-full rounded-xl bg-gray-50 border border-gray-100 px-4 py-3">
							<div class="text-xs text-gray-500">{{ __("Signed in as") }}</div>
							<div class="text-sm font-medium text-gray-900 break-all">{{ session?.user }}</div>
						</div>

						<p class="mt-4 text-sm text-gray-600 leading-relaxed">
							{{ __("Log in with your employee email, or ask HR to link this account to your employee record.") }}
						</p>

						<Button
							variant="solid"
							class="w-full py-5 text-base !bg-[#0047BA] hover:!bg-[#003ea3] !mt-6"
							:loading="session.logout.loading"
							@click="session.logout.submit()"
						>
							<template #prefix>
								<FeatherIcon name="log-in" class="w-4" />
							</template>
							{{ __("Back to Login") }}
						</Button>
					</div>
				</div>
			</div>
		</ion-content>
	</ion-page>
</template>

<script setup>
import { IonPage, IonContent } from "@ionic/vue"
import { inject } from "vue"
import { Button, FeatherIcon } from "frappe-ui"

import FrappeHRLogo from "@/components/icons/FrappeHRLogo.vue"

const session = inject("$session")
</script>
