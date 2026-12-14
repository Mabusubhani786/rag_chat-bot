<script setup lang="ts">
import { ShieldCheck } from "@lucide/vue";
import AppSidebar from "@/components/AppSidebar.vue";
import { SidebarInset, SidebarProvider, SidebarTrigger } from "@/components/ui/sidebar";
import { SIDEBAR_COOKIE_NAME } from "@/components/ui/sidebar/utils";

const sidebarOpen = useCookie<boolean>(SIDEBAR_COOKIE_NAME, { readonly: true });
const route = useRoute();
const workspaceContent = useTemplateRef<HTMLDivElement>("workspace-content");

watch(() => route.path, () => {
  workspaceContent.value?.scrollTo({ top: 0 });
}, { flush: "post" });
</script>

<template>
  <SidebarProvider :default-open="sidebarOpen !== false" class="h-screen min-h-0 overflow-hidden">
    <AppSidebar />

    <SidebarInset class="min-h-0 min-w-0 bg-transparent">
      <header class="flex min-h-12 shrink-0 items-center gap-2 px-3 py-1 sm:px-4">
        <ShieldCheck class="size-4 shrink-0 text-(--color-link)" aria-hidden="true" />
        <span class="min-w-0 flex-1 text-sm text-muted-foreground">Private workspace</span>
        <SidebarTrigger class="size-9 shrink-0 text-muted-foreground pointer-coarse:min-h-11 pointer-coarse:min-w-11" />
      </header>

      <div
        ref="workspace-content"
        role="region"
        aria-label="Workspace content"
        tabindex="0"
        class="min-h-0 flex-1 overflow-y-auto overscroll-y-contain"
      >
        <div class="flex min-h-full flex-col">
          <div class="mx-auto flex w-full max-w-4xl flex-1 flex-col px-3 sm:px-4">
            <slot />
          </div>

          <footer class="px-3 pt-4 pb-3 text-center text-xs text-muted-foreground sm:px-4">
            Your documents. Your knowledge. Your privacy.
          </footer>
        </div>
      </div>
    </SidebarInset>
  </SidebarProvider>
</template>
