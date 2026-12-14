<script setup lang="ts">
import { Button } from "@/components/ui/button";
import { Spinner } from "@/components/ui/spinner";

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
      <Button size="sm" :disabled="isFetching" @click="refetch()">
        <Spinner v-if="isFetching" aria-hidden="true" />
        Try again
      </Button>
      <Button as-child variant="outline" size="sm"><NuxtLink to="/login">My account</NuxtLink></Button>
    </div>
  </div>
  <slot v-else-if="isSignedIn && data" />
  <LoadingIndicator v-else label="Checking your session" class="min-h-dvh" />
</template>
