<script setup lang="ts">
import { useTemplateRef, watch } from "vue";
import { RouterLink, RouterView, useRoute } from "vue-router";
import AppSidebar from "@/components/AppSidebar.vue";
import { Button } from "@/components/ui/button";
import { Separator } from "@/components/ui/separator";
import { SidebarInset, SidebarProvider, SidebarTrigger } from "@/components/ui/sidebar";

const route = useRoute();
const content = useTemplateRef<HTMLElement>("content");

watch(
  () => route.path,
  () => content.value?.focus({ preventScroll: true }),
  { flush: "post" },
);
</script>

<template>
  <SidebarProvider>
    <a
      href="#workspace-content"
      class="sr-only focus:not-sr-only focus:fixed focus:top-3 focus:left-3 focus:z-50 focus:rounded-md focus:bg-background focus:px-4 focus:py-2 focus:ring-2"
    >
      Skip to content
    </a>
    <AppSidebar />
    <SidebarInset class="min-w-0">
      <header class="flex h-14 shrink-0 items-center gap-3 border-b px-4 sm:px-6">
        <SidebarTrigger class="size-10 md:size-8" />
        <Separator orientation="vertical" class="max-h-4" />
        <span class="text-sm font-medium">Workspace</span>
        <Button as-child variant="ghost" class="ml-auto">
          <RouterLink :to="{ name: 'login' }">Sign in</RouterLink>
        </Button>
      </header>
      <div
        id="workspace-content"
        ref="content"
        tabindex="-1"
        class="mx-auto w-full max-w-3xl px-5 py-10 sm:px-10 sm:py-16"
      >
        <RouterView />
      </div>
    </SidebarInset>
  </SidebarProvider>
</template>
