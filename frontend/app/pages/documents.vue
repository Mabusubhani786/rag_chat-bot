<script setup lang="ts">
import { Files, Upload } from "@lucide/vue";
import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { Empty, EmptyHeader, EmptyMedia, EmptyTitle } from "@/components/ui/empty";

const route = useRoute();

useHead({ title: "Document library · Document AI" });
</script>

<template>
  <section class="flex flex-col gap-3 pt-4">
    <div class="flex flex-wrap items-center justify-between gap-2">
      <h1 class="text-xl font-semibold tracking-tight">Document library</h1>
      <Button as-child variant="outline" size="sm" class="pointer-coarse:min-h-11">
        <NuxtLink :to="{ path: '/documents', query: { upload: '1' } }">
          <Upload data-icon="inline-start" aria-hidden="true" />
          Upload document
        </NuxtLink>
      </Button>
    </div>
    <Alert v-if="route.query.upload === '1'">
      <Upload aria-hidden="true" />
      <AlertTitle>Document upload is unavailable</AlertTitle>
      <AlertDescription>Uploads will be available once workspace sign-in is connected.</AlertDescription>
    </Alert>
    <Empty class="gap-3 border p-4 md:p-6">
      <EmptyHeader>
        <EmptyMedia variant="icon">
          <Files aria-hidden="true" />
        </EmptyMedia>
        <EmptyTitle>No documents yet</EmptyTitle>
      </EmptyHeader>
    </Empty>
  </section>
</template>
