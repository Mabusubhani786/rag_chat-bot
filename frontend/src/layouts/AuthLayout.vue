<script setup lang="ts">
import { RouterLink, RouterView } from "vue-router";
</script>

<template>
  <main class="mx-auto flex min-h-svh w-full max-w-md flex-col justify-center gap-8 px-6 py-12">
    <RouterLink :to="{ name: 'overview' }" class="w-fit rounded-md text-sm font-semibold focus-visible:ring-2">
      qivo workspace
    </RouterLink>
    <RouterView />
  </main>
</template>
