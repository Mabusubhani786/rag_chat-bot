<script setup lang="ts">
import { FileText, MessageSquareText, Sparkles } from "@lucide/vue";
import { Card, CardContent } from "@/components/ui/card";
import { Separator } from "@/components/ui/separator";
</script>

<template>
  <div class="grid min-h-dvh grid-rows-[auto_1fr] lg:grid-cols-[46fr_54fr] lg:grid-rows-1">
    <aside class="flex min-w-0 flex-col gap-10 bg-sidebar px-6 py-5 text-sidebar-foreground sm:px-8 lg:px-[4vw] lg:py-14">
      <div class="flex w-fit items-center gap-3 font-semibold">
        <span class="grid size-9 place-items-center rounded-lg bg-sidebar-primary text-sidebar-primary-foreground">
          <Sparkles class="size-4" aria-hidden="true" />
        </span>
        <span class="text-base lg:text-xl">Document AI</span>
      </div>

      <div class="hidden flex-1 flex-col justify-center gap-12 lg:flex">
        <p class="font-heading text-[clamp(3rem,5vw,5rem)] leading-[1.05] tracking-tight">
          Answers from
          <em class="block">your documents.</em>
        </p>
        <Card aria-hidden="true" class="max-w-[33.75rem] rounded-xl border-sidebar-border bg-transparent py-10 shadow-none">
          <CardContent class="flex items-center justify-center px-7 text-(--color-link)">
            <FileText class="size-[clamp(4rem,8vw,7rem)] shrink-0" :stroke-width="1" />
            <Separator class="!w-auto max-w-28 flex-1 bg-(--champagne-400)" />
            <MessageSquareText class="size-[clamp(4rem,8vw,7rem)] shrink-0" :stroke-width="1" />
          </CardContent>
        </Card>
      </div>
    </aside>
    <main class="grid min-w-0 place-items-center px-6 py-9 sm:px-12 lg:px-14 lg:py-14">
      <div class="w-full min-w-0 max-w-md 2xl:max-w-[33.25rem]">
        <slot />
      </div>
    </main>
  </div>
</template>
