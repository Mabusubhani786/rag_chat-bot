<script setup lang="ts">
import { Files, History, MessageSquare } from "@lucide/vue";
import {
  Sidebar,
  SidebarContent,
  SidebarGroup,
  SidebarGroupContent,
  SidebarMenu,
  SidebarMenuButton,
  SidebarMenuItem,
  useSidebar,
} from "@/components/ui/sidebar";

const items = [
  { label: "Chat", to: "/", icon: MessageSquare },
  { label: "Documents", to: "/documents", icon: Files },
  { label: "History", to: "/history", icon: History },
];

const route = useRoute();
const { setOpenMobile } = useSidebar();
</script>

<template>
  <Sidebar collapsible="icon">
    <SidebarContent>
      <SidebarGroup>
        <SidebarGroupContent>
          <nav aria-label="Workspace">
            <SidebarMenu>
              <SidebarMenuItem v-for="item in items" :key="item.to">
                <SidebarMenuButton as-child :is-active="route.path === item.to" :tooltip="item.label">
                  <NuxtLink :to="item.to" @click="setOpenMobile(false)">
                    <component :is="item.icon" aria-hidden="true" />
                    <span>{{ item.label }}</span>
                  </NuxtLink>
                </SidebarMenuButton>
              </SidebarMenuItem>
            </SidebarMenu>
          </nav>
        </SidebarGroupContent>
      </SidebarGroup>
    </SidebarContent>
  </Sidebar>
</template>
