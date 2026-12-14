<script setup lang="ts">
import { History } from "@lucide/vue";
import { Empty, EmptyHeader, EmptyMedia, EmptyTitle } from "@/components/ui/empty";

useHead({ title: "History · RAG Chatbot" });
</script>

<template>
  <section class="flex flex-col gap-5">
    <h1 class="text-2xl font-semibold tracking-tight">History</h1>
    <Empty class="border">
      <EmptyHeader>
        <EmptyMedia variant="icon">
          <History aria-hidden="true" />
        </EmptyMedia>
        <EmptyTitle>No conversations yet</EmptyTitle>
      </EmptyHeader>
    </Empty>
  </section>
</template>
