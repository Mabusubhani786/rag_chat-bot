<script setup lang="ts">
import { Button } from "@/components/ui/button";

const { isLoaded, isSignedIn, data, isError, isFetching, refetch } = useClerkIdentity();
watchEffect(() => {
  if (isLoaded.value && !isSignedIn.value) {
    void navigateTo("/login", { replace: true });
  }
});
</script>

<template>
  <div v-if="isSignedIn && isError" class="grid min-h-screen place-content-center gap-3 p-4">
    <p role="alert" class="text-sm">The workspace API could not verify your session.</p>
    <div class="flex gap-2">
      <Button size="sm" :disabled="isFetching" @click="refetch()">Try again</Button>
      <Button as-child variant="outline" size="sm"><NuxtLink to="/login">My account</NuxtLink></Button>
    </div>
  </div>
  <slot v-else-if="isSignedIn && data" />
  <p v-else class="p-4 text-sm text-muted-foreground" role="status">Checking your session…</p>
</template>
