<script setup lang="ts">
const { clerk } = useRuntimeConfig().public;
const route = useRoute();
const requiresSession = computed(() => Boolean(clerk.publishableKey) && route.path !== "/login");
</script>

<template>
  <NuxtRouteAnnouncer />
  <ClientOnly v-if="requiresSession" fallback-tag="p" fallback="Checking your session…">
    <ClerkWorkspace>
      <NuxtLayout>
        <NuxtPage />
      </NuxtLayout>
    </ClerkWorkspace>
  </ClientOnly>
  <NuxtLayout v-else>
    <NuxtPage />
  </NuxtLayout>
</template>
