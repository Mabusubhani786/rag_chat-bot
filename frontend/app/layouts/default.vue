<script setup lang="ts">
import { ShieldCheck } from "@lucide/vue";
import AppSidebar from "@/components/AppSidebar.vue";
import { SidebarInset, SidebarProvider, SidebarTrigger } from "@/components/ui/sidebar";
import { SIDEBAR_COOKIE_NAME } from "@/components/ui/sidebar/utils";

const sidebarOpen = useCookie<boolean>(SIDEBAR_COOKIE_NAME, { readonly: true });
const route = useRoute();
const workspaceContent = useTemplateRef<HTMLDivElement>("workspace-content");
const section = computed(() => route.path === "/documents" ? "Documents" : route.path === "/history" ? "History" : "Chat");

watch(() => route.path, () => {
  workspaceContent.value?.scrollTo({ top: 0 });
}, { flush: "post" });
</script>

<template>
  <SidebarProvider :default-open="sidebarOpen !== false" class="h-dvh min-h-0 overflow-hidden">
    <a href="#workspace-content" class="sr-only focus:not-sr-only focus:absolute focus:z-20 focus:m-2 focus:rounded-md focus:bg-card focus:p-2">Skip to content</a>
    <AppSidebar />

    <SidebarInset class="min-h-0 min-w-0 bg-transparent">
      <header class="flex h-13 shrink-0 items-center gap-3 border-b px-3 sm:px-6">
        <SidebarTrigger class="size-9 shrink-0 text-muted-foreground pointer-coarse:min-h-11 pointer-coarse:min-w-11" />
        <span class="min-w-0 flex-1 truncate text-sm font-semibold">{{ section }}</span>
        <span class="flex shrink-0 items-center gap-1.5 text-xs text-muted-foreground">
          <ShieldCheck class="size-4 text-(--color-link)" aria-hidden="true" />
          Private workspace
        </span>
      </header>
      <div
        id="workspace-content" ref="workspace-content" tabindex="-1"
        class="flex min-h-0 flex-1 flex-col overflow-y-auto overscroll-y-contain"
      >
        <slot />
      </div>
    </SidebarInset>
  </SidebarProvider>
</template>
