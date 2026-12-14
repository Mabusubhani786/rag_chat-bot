<script setup lang="ts">
import { MessageSquare } from "@lucide/vue";
import { Button } from "@/components/ui/button";
import { Empty, EmptyContent, EmptyDescription, EmptyHeader, EmptyMedia } from "@/components/ui/empty";

useHead({ title: "Chat · RAG Chatbot" });
</script>

<template>
  <section class="flex flex-col gap-5">
    <h1 class="text-2xl font-semibold tracking-tight">Chat</h1>
    <Empty class="border">
      <EmptyHeader>
        <EmptyMedia variant="icon">
          <MessageSquare aria-hidden="true" />
        </EmptyMedia>
        <EmptyDescription>Chat uses your documents to answer questions.</EmptyDescription>
      </EmptyHeader>
      <EmptyContent>
        <Button as-child>
          <NuxtLink to="/documents">View documents</NuxtLink>
        </Button>
      </EmptyContent>
    </Empty>
  </section>
</template>
