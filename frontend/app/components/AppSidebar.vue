<script setup lang="ts">
import { BookOpen, FolderClosed, History, MessageSquare, Plus, UserRound } from "@lucide/vue";
import { Button } from "@/components/ui/button";
import {
  Sidebar, SidebarContent, SidebarFooter, SidebarGroup, SidebarHeader,
  SidebarMenu, SidebarMenuButton, SidebarMenuItem, SidebarSeparator, useSidebar,
} from "@/components/ui/sidebar";

const route = useRoute();
const draft = useChatDraft();
const { setOpenMobile } = useSidebar();
const items = [
  { label: "Chat", icon: MessageSquare, to: "/" },
  { label: "Documents", icon: FolderClosed, to: "/documents" },
  { label: "History", icon: History, to: "/history" },
] as const;

function active(path: string) {
  return route.path === path || path === "/history" && route.path.startsWith("/chat/");
}

function startConversation() {
  draft.value = "";
  setOpenMobile(false);
}
</script>

<template>
  <Sidebar collapsible="icon" class="border-sidebar-border motion-reduce:transition-none">
    <SidebarHeader class="gap-5 px-4 pt-4 pb-3 group-data-[collapsible=icon]:px-2">
      <NuxtLink
        to="/"
        aria-label="DocuMind home"
        class="flex min-h-10 min-w-0 items-center gap-3 rounded-lg focus-visible:outline-2 focus-visible:outline-ring group-data-[collapsible=icon]:justify-center"
        @click="setOpenMobile(false)"
      >
        <span class="grid size-9 shrink-0 place-items-center rounded-lg bg-sidebar-primary text-sidebar-primary-foreground">
          <BookOpen class="size-4" aria-hidden="true" />
        </span>
        <span class="truncate font-heading text-2xl leading-none group-data-[collapsible=icon]:hidden">DocuMind</span>
      </NuxtLink>

      <Button as-child size="sm" class="w-full pointer-coarse:min-h-11 group-data-[collapsible=icon]:size-9 group-data-[collapsible=icon]:self-center group-data-[collapsible=icon]:p-0">
        <NuxtLink to="/" aria-label="New conversation" title="New conversation" @click="startConversation">
          <Plus data-icon="inline-start" aria-hidden="true" />
          <span class="group-data-[collapsible=icon]:hidden">New conversation</span>
        </NuxtLink>
      </Button>
    </SidebarHeader>

    <SidebarContent>
      <nav aria-label="Workspace">
        <SidebarGroup class="px-4 group-data-[collapsible=icon]:px-2">
          <SidebarMenu class="gap-1">
            <SidebarMenuItem v-for="item in items" :key="item.to">
              <SidebarMenuButton
                as-child :is-active="active(item.to)" :tooltip="item.label"
                class="min-h-9 pointer-coarse:min-h-11"
              >
                <NuxtLink
                  :to="item.to" :aria-label="item.label"
                  :aria-current="active(item.to) ? 'page' : undefined"
                  @click="setOpenMobile(false)"
                >
                  <component :is="item.icon" aria-hidden="true" />
                  <span>{{ item.label }}</span>
                </NuxtLink>
              </SidebarMenuButton>
            </SidebarMenuItem>
          </SidebarMenu>
        </SidebarGroup>
      </nav>
    </SidebarContent>

    <SidebarFooter class="gap-3 px-4 pb-3 group-data-[collapsible=icon]:px-2">
      <SidebarSeparator class="mx-0 w-full" />
      <SidebarMenu>
        <SidebarMenuItem>
          <SidebarMenuButton as-child tooltip="My account" class="min-h-10 pointer-coarse:min-h-11">
            <NuxtLink to="/login" aria-label="My account" @click="setOpenMobile(false)">
              <UserRound aria-hidden="true" />
              <span>My account</span>
            </NuxtLink>
          </SidebarMenuButton>
        </SidebarMenuItem>
      </SidebarMenu>
    </SidebarFooter>
  </Sidebar>
</template>
