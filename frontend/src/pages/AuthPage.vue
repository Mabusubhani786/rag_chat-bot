<script setup lang="ts">
import { computed } from "vue";
import { RouterLink } from "vue-router";

const props = defineProps<{ mode: "login" | "register" }>();
const isLogin = computed(() => props.mode === "login");
</script>

<template>
  <section aria-labelledby="auth-title" class="flex flex-col gap-4">
    <h1 id="auth-title" class="text-3xl font-semibold tracking-tight">
      {{ isLogin ? "Sign in" : "Create an account" }}
    </h1>
    <p class="text-sm text-muted-foreground">
      {{ isLogin ? "Sign-in is not available yet." : "Registration is not available yet." }}
    </p>
    <RouterLink
      :to="{ name: isLogin ? 'register' : 'login' }"
      class="w-fit rounded-sm text-sm font-medium underline underline-offset-4 focus-visible:ring-2"
    >
      {{ isLogin ? "Create an account" : "Sign in" }}
    </RouterLink>
  </section>
</template>
