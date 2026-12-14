<script setup lang="ts">
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardFooter, CardHeader, CardTitle } from "@/components/ui/card";
import { Field, FieldGroup, FieldLabel } from "@/components/ui/field";
import { Input } from "@/components/ui/input";

definePageMeta({ layout: "auth" });
useHead({ title: "Log in · RAG Chatbot" });
</script>

<template>
  <Card>
    <CardHeader>
      <CardTitle as="h1">Log in</CardTitle>
      <CardDescription>Sign-in is currently unavailable.</CardDescription>
    </CardHeader>

    <CardContent>
      <FieldGroup>
        <Field data-disabled="true">
          <FieldLabel for="email">Email</FieldLabel>
          <Input id="email" name="email" type="email" autocomplete="username" disabled />
        </Field>
        <Field data-disabled="true">
          <FieldLabel for="password">Password</FieldLabel>
          <Input id="password" name="password" type="password" autocomplete="current-password" disabled />
        </Field>
        <Button disabled>Log in</Button>
      </FieldGroup>
    </CardContent>

    <CardFooter>
      <Button as-child variant="link" class="px-0">
        <NuxtLink to="/">Back to chat</NuxtLink>
      </Button>
    </CardFooter>
  </Card>
</template>
