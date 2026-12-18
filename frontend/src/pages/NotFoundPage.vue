<script setup lang="ts">
import { RouterLink } from "vue-router";

const props = defineProps<{ auth?: boolean }>();
</script>

<template>
  <section aria-labelledby="not-found-title" class="flex flex-col gap-4">
    <h1 id="not-found-title" class="text-3xl font-semibold tracking-tight">Page not found</h1>
    <RouterLink
      :to="{ name: props.auth ? 'login' : 'overview' }"
      class="w-fit rounded-sm text-sm font-medium underline underline-offset-4 focus-visible:ring-2"
    >
      {{ props.auth ? "Back to sign in" : "Back to overview" }}
    </RouterLink>
  </section>
</template>
