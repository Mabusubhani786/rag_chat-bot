<script setup lang="ts">
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardFooter, CardHeader, CardTitle } from "@/components/ui/card";
import { Field, FieldGroup, FieldLabel } from "@/components/ui/field";
import { Input } from "@/components/ui/input";

definePageMeta({ layout: "auth" });
useHead({ title: "Log in · Document AI" });
</script>

<template>
  <Card class="gap-4 py-4">
    <CardHeader class="px-4">
      <CardTitle as="h1">Log in</CardTitle>
      <CardDescription>Sign-in is currently unavailable.</CardDescription>
    </CardHeader>

    <CardContent class="px-4">
      <FieldGroup class="gap-3">
        <Field data-disabled="true">
          <FieldLabel for="email">Email</FieldLabel>
          <Input id="email" name="email" type="email" autocomplete="username" disabled />
        </Field>
        <Field data-disabled="true">
          <FieldLabel for="password">Password</FieldLabel>
          <Input id="password" name="password" type="password" autocomplete="current-password" disabled />
        </Field>
        <Button size="sm" class="w-full" disabled>Log in</Button>
      </FieldGroup>
    </CardContent>

    <CardFooter class="px-4">
      <Button as-child variant="link" size="sm" class="px-0 pointer-coarse:min-h-11">
        <NuxtLink to="/">Back to chat</NuxtLink>
      </Button>
    </CardFooter>
  </Card>
</template>
