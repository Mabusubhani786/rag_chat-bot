<script setup lang="ts">
const { clerk } = useRuntimeConfig().public;
const route = useRoute();
const requiresSession = computed(() => Boolean(clerk.publishableKey) && route.path !== "/login");
</script>

<template>
  <NuxtRouteAnnouncer />
  <ClientOnly v-if="requiresSession">
    <ClerkWorkspace>
      <NuxtLayout>
        <NuxtPage />
      </NuxtLayout>
    </ClerkWorkspace>
    <template #fallback>
      <LoadingIndicator label="Checking your session" class="min-h-dvh" />
    </template>
  </ClientOnly>
  <NuxtLayout v-else>
    <NuxtPage />
  </NuxtLayout>
</template>
