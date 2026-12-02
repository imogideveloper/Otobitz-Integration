<template>
	<!-- Otoexpert: latar "hidup" kartu absen menurut waktu (plan-hrms-mobile-ui.md).
	     Murni dari jam perangkat, tanpa API luar. Dekorasi saja: aria-hidden, tidak bisa diklik. -->
	<div class="sky absolute inset-0 pointer-events-none" :class="`sky--${phase}`" aria-hidden="true">
		<!-- Pagi: matahari lembut kanan atas + awan bergeser -->
		<template v-if="phase === 'morning'">
			<svg class="absolute -right-6 -top-8 sun-glow" width="130" height="130" viewBox="0 0 130 130">
				<circle cx="65" cy="65" r="52" fill="#FFE08A" opacity="0.22" />
				<circle cx="65" cy="65" r="32" fill="#FFE08A" />
			</svg>
			<svg class="absolute left-2 top-16 cloud cloud--slow" width="150" height="44" viewBox="0 0 150 44">
				<ellipse cx="42" cy="26" rx="36" ry="13" fill="#fff" opacity="0.55" />
				<ellipse cx="74" cy="18" rx="26" ry="13" fill="#fff" opacity="0.55" />
			</svg>
			<svg class="absolute right-16 bottom-3 cloud cloud--fast" width="110" height="34" viewBox="0 0 110 34">
				<ellipse cx="34" cy="20" rx="28" ry="10" fill="#fff" opacity="0.35" />
				<ellipse cx="58" cy="14" rx="20" ry="10" fill="#fff" opacity="0.35" />
			</svg>
		</template>

		<!-- Siang: matahari terang tinggi di atas -->
		<template v-else-if="phase === 'day'">
			<svg class="absolute right-10 -top-14 sun-glow" width="130" height="130" viewBox="0 0 130 130">
				<circle cx="65" cy="65" r="56" fill="#FFF3B0" opacity="0.18" />
				<circle cx="65" cy="65" r="28" fill="#FFF3B0" />
			</svg>
			<svg class="absolute left-6 bottom-2 cloud cloud--slow" width="120" height="36" viewBox="0 0 120 36">
				<ellipse cx="36" cy="22" rx="30" ry="10" fill="#fff" opacity="0.2" />
				<ellipse cx="62" cy="15" rx="22" ry="10" fill="#fff" opacity="0.2" />
			</svg>
		</template>

		<!-- Sore: matahari terbenam di bawah kanan, langit oranye -->
		<template v-else-if="phase === 'evening'">
			<svg class="absolute -right-2 -bottom-12 sun-glow" width="160" height="120" viewBox="0 0 160 120">
				<circle cx="80" cy="80" r="62" fill="#FFC069" opacity="0.25" />
				<circle cx="80" cy="80" r="38" fill="#FFC069" />
			</svg>
		</template>

		<!-- Malam: bulan sabit + bintang berkelip -->
		<template v-else>
			<svg class="absolute inset-0 w-full h-full" viewBox="0 0 340 160" preserveAspectRatio="xMidYMid slice">
				<circle
					v-for="(star, i) in stars"
					:key="i"
					class="star"
					:style="{ animationDelay: `${star.delay}s` }"
					:cx="star.x"
					:cy="star.y"
					:r="star.r"
					fill="#fff"
				/>
			</svg>
			<svg class="absolute right-5 top-3" width="56" height="56" viewBox="0 0 56 56">
				<circle cx="28" cy="28" r="16" fill="#F4F1DE" />
				<circle cx="35" cy="23" r="14" :fill="nightColor" />
			</svg>
		</template>
	</div>
</template>

<script setup>
const props = defineProps({
	phase: { type: String, required: true }, // morning | day | evening | night
})

const nightColor = "#13204A"

// Posisi bintang tetap (bukan acak) supaya tidak berubah tiap render
const stars = [
	{ x: 22, y: 18, r: 1.3, delay: 0 },
	{ x: 70, y: 40, r: 0.9, delay: 1.2 },
	{ x: 118, y: 14, r: 1.5, delay: 0.6 },
	{ x: 160, y: 52, r: 1, delay: 2 },
	{ x: 205, y: 22, r: 1.2, delay: 1.6 },
	{ x: 238, y: 66, r: 0.8, delay: 0.3 },
	{ x: 96, y: 92, r: 0.9, delay: 2.4 },
	{ x: 180, y: 110, r: 1.1, delay: 0.9 },
	{ x: 30, y: 120, r: 0.8, delay: 1.9 },
	{ x: 140, y: 140, r: 1, delay: 2.8 },
]
</script>

<style scoped>
.cloud--slow {
	animation: drift 28s ease-in-out infinite alternate;
}
.cloud--fast {
	animation: drift 18s ease-in-out infinite alternate-reverse;
}
.sun-glow {
	animation: glow 6s ease-in-out infinite alternate;
}
.star {
	animation: twinkle 3.2s ease-in-out infinite;
}

@keyframes drift {
	from {
		transform: translateX(-12px);
	}
	to {
		transform: translateX(18px);
	}
}
@keyframes glow {
	from {
		opacity: 0.85;
		transform: scale(0.98);
	}
	to {
		opacity: 1;
		transform: scale(1.03);
	}
}
@keyframes twinkle {
	0%,
	100% {
		opacity: 0.25;
	}
	50% {
		opacity: 1;
	}
}

/* Hormati setelan "kurangi animasi" di HP */
@media (prefers-reduced-motion: reduce) {
	.cloud--slow,
	.cloud--fast,
	.sun-glow,
	.star {
		animation: none;
	}
}
</style>
