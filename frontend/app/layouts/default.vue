<script setup lang="ts">
import AppSidebar from "@/components/AppSidebar.vue";
import { Button } from "@/components/ui/button";
import { SidebarInset, SidebarProvider, SidebarTrigger } from "@/components/ui/sidebar";
import { SIDEBAR_COOKIE_NAME } from "@/components/ui/sidebar/utils";

const sidebarOpen = useCookie<boolean>(SIDEBAR_COOKIE_NAME, { readonly: true });
</script>

<template>
  <SidebarProvider :default-open="sidebarOpen !== false">
    <AppSidebar />
    <SidebarInset class="min-w-0">
      <header class="flex min-h-14 items-center gap-3 border-b px-4 sm:px-6">
        <SidebarTrigger />
        <span class="text-sm font-semibold">RAG Chatbot</span>
        <Button as-child size="sm" variant="outline" class="ml-auto">
          <NuxtLink to="/login">Log in</NuxtLink>
        </Button>
      </header>

      <div class="mx-auto w-full max-w-5xl px-4 py-8 sm:px-6 lg:px-8">
        <slot />
      </div>
    </SidebarInset>
  </SidebarProvider>
</template>
