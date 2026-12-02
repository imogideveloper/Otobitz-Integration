<template>
	<ion-page>
		<ion-content class="ion-padding">
			<div
				v-if="resetPassword.showDialog"
				class="flex h-screen w-screen flex-col bg-white"
			>
				<header class="flex items-center justify-between px-6 py-4">
					<div class="text-lg font-semibold text-gray-900">
						{{ __("Reset Password") }}
					</div>
					<button
						type="button"
						class="text-sm text-gray-600 hover:text-gray-900 underline"
						@click="resetPassword.showDialog = false"
					>
						{{ __("Back to Login") }}
					</button>
				</header>
				<div class="flex flex-1 flex-col items-center justify-center px-8 text-center">
					<p class="text-gray-700">
						{{ __("Your password has expired. Please reset your password to continue") }}
					</p>
					<a
						class="mt-6 inline-flex items-center justify-center gap-2 transition-colors focus:outline-none text-white bg-gray-900 hover:bg-gray-800 active:bg-gray-700 focus-visible:ring focus-visible:ring-gray-400 h-9 text-base px-4 rounded"
						:href="resetPassword.link"
						target="_blank"
					>
						{{ __("Go to Reset Password page") }}
					</a>
				</div>
			</div>

			<div v-else class="relative flex h-screen w-screen flex-col overflow-hidden bg-white">
				<!-- Hero -->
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

					<div class="relative bg-white rounded-2xl shadow-xl px-6 py-4 mb-5">
						<FrappeHRLogo class="h-7 w-auto" />
					</div>
					<div class="relative text-2xl font-bold text-white text-center">
						{{ __("Welcome back") }}
					</div>
				</div>

				<!-- Form sheet -->
				<div class="relative flex-1 -mt-10 bg-white rounded-t-[28px] px-8 pt-8 overflow-y-auto">
					<form v-if="!user_pass_login_disabled.data" class="flex flex-col space-y-4 sm:w-96 sm:mx-auto" @submit.prevent="submit">
						<Input
							:label="__('Email')"
							:placeholder="__('johndoe@mail.com')"
							v-model="email"
							type="text"
							autocomplete="username"
						/>
						<label class="block">
							<span class="mb-2 block text-sm leading-4 text-gray-700">{{ __("Password") }}</span>
							<div class="relative flex items-center">
								<input
									:type="showPassword ? 'text' : 'password'"
									placeholder="••••••"
									v-model="password"
									autocomplete="current-password"
									class="form-input block w-full border-gray-400 placeholder-gray-500 pr-9"
								/>
								<button
									type="button"
									class="absolute right-2 text-gray-500 hover:text-gray-700"
									tabindex="-1"
									@click="showPassword = !showPassword"
								>
									<FeatherIcon :name="showPassword ? 'eye-off' : 'eye'" class="h-4 w-4" />
								</button>
							</div>
						</label>
						<ErrorMessage :message="errorMessage" />
						<Button
							:loading="session.login.loading"
							variant="solid"
							class="!bg-[#0047BA] hover:!bg-[#003ea3] disabled:bg-gray-700 disabled:text-white !mt-6"
						>
							{{ __("Login") }}
						</Button>
					</form>

					<template v-if="authProviders.data?.length">
						<div class="sm:w-96 sm:mx-auto">
							<div v-if="!user_pass_login_disabled.data" class="text-center text-sm text-gray-600 my-4">or</div>
							<div class="space-y-4">
								<a
									v-for="provider in authProviders.data"
									:key="provider.name"
									class="flex items-center justify-center gap-2 transition-colors focus:outline-none text-gray-800 bg-gray-100 hover:bg-gray-200 active:bg-gray-300 focus-visible:ring focus-visible:ring-gray-400 h-7 text-base p-2 rounded"
									:href="provider.auth_url"
								>
									<img class="h-4 w-4" :src="provider.icon" :alt="provider.provider_name" />
									<span>Login with {{ provider.provider_name }}</span>
								</a>
							</div>
						</div>
					</template>

					<div v-else-if="user_pass_login_disabled.data" class="text-center text-gray-600 py-8">{{ __("No login methods are available. Please contact your administrator.") }}</div>
				</div>
			</div>
			<Dialog v-model="otp.showDialog">
				<template #body-title>
					<h2 class="text-lg font-bold">{{ __("OTP Verification") }}</h2>
				</template>
				<template #body-content>
					<p class="mb-4" v-if="otp.verification.prompt">
						{{ otp.verification.prompt }}
					</p>

					<form class="flex flex-col space-y-4" @submit.prevent="submit">
						<Input
							:label="__('OTP Code')"
							type="text"
							placeholder="000000"
							v-model="otp.code"
							autocomplete="one-time-code"
						/>
						<ErrorMessage :message="errorMessage" />
						<Button
							:loading="session.otp.loading"
							variant="solid"
							class="disabled:bg-gray-700 disabled:text-white !mt-6"
						>
							{{ __("Verify") }}
						</Button>
					</form>
				</template>
			</Dialog>
		</ion-content>
	</ion-page>
</template>

<script setup>
import { IonPage, IonContent } from "@ionic/vue"
import { inject, reactive, ref } from "vue"
import { Input, Button, ErrorMessage, Dialog, FeatherIcon, createResource } from "frappe-ui"

import FrappeHRLogo from "@/components/icons/FrappeHRLogo.vue"

const email = ref(null)
const password = ref(null)
const showPassword = ref(false)
const errorMessage = ref("")

const resetPassword = reactive({
	showDialog: false,
	link: "",
})
const otp = reactive({
	showDialog: false,
	tmp_id: "",
	code: "",
	verification: {},
})

const session = inject("$session")
const __ = inject("$translate")

async function submit(e) {
	try {
		let response
		if (otp.showDialog) {
			response = await session.otp(otp.tmp_id, otp.code)
		} else {
			response = await session.login(email.value, password.value)
		}

		if (response.message === "Password Reset") {
			resetPassword.showDialog = true
			resetPassword.link = response.redirect_to
		} else {
			resetPassword.showDialog = false
			resetPassword.link = ""
		}

		// OTP verification
		if (response.verification) {
			if (response.verification.setup) {
				otp.showDialog = true
				otp.tmp_id = response.tmp_id
				otp.verification = response.verification
			} else {
				// Don't bother handling impossible OTP setup (e.g. no phone number).
				window.open("/login?redirect-to=" + encodeURIComponent(window.location.pathname), "_blank")
			}
		}
	} catch (error) {
		errorMessage.value = error.messages.join("\n")
	}
}

const user_pass_login_disabled = createResource({
	url: "hrms.api.system_settings.get_user_pass_login_disabled",
	method: 'GET',
	initialData: 1,
	auto: true,
})

const authProviders = createResource({
	url: "hrms.api.oauth.oauth_providers",
	auto: true,
})
</script>
