<script setup lang="ts">
import { SignIn, SignOutButton } from "@clerk/nuxt/components";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardFooter, CardHeader, CardTitle } from "@/components/ui/card";

const { isLoaded, isSignedIn, isError, isFetching } = useClerkIdentity();
</script>

<template>
  <p v-if="!isLoaded" class="text-sm text-muted-foreground" role="status">Loading sign-in…</p>
  <Card v-else-if="isSignedIn" class="gap-4 py-4">
    <CardHeader class="px-4">
      <CardTitle as="h1">My account</CardTitle>
      <CardDescription>Signed in with Clerk.</CardDescription>
    </CardHeader>
    <CardContent v-if="isFetching || isError" class="px-4 text-sm" role="status">
      <span v-if="isFetching">Checking workspace access…</span>
      <span v-else>The workspace API could not verify this session.</span>
    </CardContent>
    <CardFooter class="flex-wrap gap-2 px-4">
      <Button as-child size="sm"><NuxtLink to="/">Back to chat</NuxtLink></Button>
      <SignOutButton redirect-url="/login">
        <Button variant="outline" size="sm">Sign out</Button>
      </SignOutButton>
    </CardFooter>
  </Card>
  <SignIn v-else routing="hash" oauth-flow="redirect" :with-sign-up="true" />
</template>
