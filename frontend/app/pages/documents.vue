<script setup lang="ts">
import { Files } from "@lucide/vue";
import { Empty, EmptyHeader, EmptyMedia, EmptyTitle } from "@/components/ui/empty";

useHead({ title: "Documents · RAG Chatbot" });
</script>

<template>
  <section class="flex flex-col gap-5">
    <h1 class="text-2xl font-semibold tracking-tight">Documents</h1>
    <Empty class="border">
      <EmptyHeader>
        <EmptyMedia variant="icon">
          <Files aria-hidden="true" />
        </EmptyMedia>
        <EmptyTitle>No documents yet</EmptyTitle>
      </EmptyHeader>
    </Empty>
  </section>
</template>
