<script setup lang="ts">
import { History } from "@lucide/vue";
import { Empty, EmptyHeader, EmptyMedia, EmptyTitle } from "@/components/ui/empty";

useHead({ title: "History · Document AI" });
</script>

<template>
  <section class="flex flex-col gap-3 pt-4">
    <h1 class="text-xl font-semibold tracking-tight">History</h1>
    <Empty class="gap-3 border p-4 md:p-6">
      <EmptyHeader>
        <EmptyMedia variant="icon">
          <History aria-hidden="true" />
        </EmptyMedia>
        <EmptyTitle>No conversations yet</EmptyTitle>
      </EmptyHeader>
    </Empty>
  </section>
</template>
