<script setup lang="ts">
import { Button } from "@/components/ui/button";
import { Card, CardDescription, CardFooter, CardHeader, CardTitle } from "@/components/ui/card";

definePageMeta({ layout: "auth" });
useHead({ title: "Log in · Document AI" });
const { clerk } = useRuntimeConfig().public;
</script>

<template>
  <ClientOnly v-if="clerk.publishableKey">
    <ClerkAccount />
    <template #fallback>
      <LoadingIndicator label="Loading sign-in" class="min-h-40" />
    </template>
  </ClientOnly>

  <Card v-else class="gap-4 py-4">
    <CardHeader class="px-4">
      <CardTitle as="h1">Log in</CardTitle>
      <CardDescription>Google sign-in has not been configured for this environment.</CardDescription>
    </CardHeader>
    <CardFooter class="px-4">
      <Button as-child variant="link" size="sm" class="px-0 pointer-coarse:min-h-11">
        <NuxtLink to="/">Back to chat</NuxtLink>
      </Button>
    </CardFooter>
  </Card>
</template>
