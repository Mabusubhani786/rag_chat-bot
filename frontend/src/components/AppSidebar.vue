<script setup lang="ts">
import { Files, LayoutGrid, MessageSquareText } from "@lucide/vue";
import { RouterLink, useRoute } from "vue-router";
import {
  Sidebar,
  SidebarContent,
  SidebarGroup,
  SidebarGroupContent,
  SidebarGroupLabel,
  SidebarHeader,
  SidebarMenu,
  SidebarMenuButton,
  SidebarMenuItem,
  SidebarRail,
  SidebarTrigger,
  useSidebar,
} from "@/components/ui/sidebar";

const items = [
  { title: "Overview", name: "overview", icon: LayoutGrid },
  { title: "Documents", name: "documents", icon: Files },
  { title: "Conversations", name: "conversations", icon: MessageSquareText },
];

const { setOpenMobile } = useSidebar();
const route = useRoute();
</script>

<template>
  <Sidebar variant="inset" collapsible="icon">
    <SidebarHeader class="flex-row items-center justify-between p-2">
      <RouterLink
        :to="{ name: 'overview' }"
        aria-label="qivo overview"
        class="flex min-h-11 items-center gap-2 rounded-md focus-visible:ring-2 focus-visible:ring-sidebar-ring"
        @click="setOpenMobile(false)"
      >
        <span
          aria-hidden="true"
          class="grid size-8 shrink-0 place-items-center rounded-lg bg-sidebar-primary font-semibold text-sidebar-primary-foreground"
          >q</span
        >
        <span
          class="text-base font-semibold tracking-tight group-data-[collapsible=icon]:sr-only"
          >qivo</span
        >
      </RouterLink>
      <SidebarTrigger class="size-10 md:hidden" aria-label="Close navigation" />
    </SidebarHeader>
    <SidebarContent>
      <SidebarGroup>
        <SidebarGroupLabel>Workspace</SidebarGroupLabel>
        <SidebarGroupContent>
          <nav aria-label="Workspace">
            <SidebarMenu>
              <SidebarMenuItem v-for="item in items" :key="item.name">
                <SidebarMenuButton
                  as-child
                  :tooltip="item.title"
                  :is-active="route.name === item.name"
                  class="h-11 md:h-9"
                >
                  <RouterLink :to="{ name: item.name }" @click="setOpenMobile(false)">
                    <component :is="item.icon" aria-hidden="true" />
                    <span>{{ item.title }}</span>
                  </RouterLink>
                </SidebarMenuButton>
              </SidebarMenuItem>
            </SidebarMenu>
          </nav>
        </SidebarGroupContent>
      </SidebarGroup>
    </SidebarContent>
    <SidebarRail class="max-md:hidden" />
  </Sidebar>
</template>
