<script setup lang="ts">
import { ChevronDown, FolderClosed, History, Plus, Sparkles, Upload, UserRound } from "@lucide/vue";
import { Button } from "@/components/ui/button";
import { Collapsible, CollapsibleContent, CollapsibleTrigger } from "@/components/ui/collapsible";
import {
  Sidebar,
  SidebarContent,
  SidebarFooter,
  SidebarGroup,
  SidebarHeader,
  SidebarMenu,
  SidebarMenuButton,
  SidebarMenuItem,
  SidebarSeparator,
  useSidebar,
} from "@/components/ui/sidebar";
import { conversationStarters } from "@/utils/conversation-starters";

const route = useRoute();
const draft = useChatDraft();
const { setOpenMobile } = useSidebar();

const documentItems = [
  { label: "Document library", icon: FolderClosed, to: "/documents", upload: false },
  { label: "Upload document", icon: Upload, to: { path: "/documents", query: { upload: "1" } }, upload: true },
] as const;

function startConversation() {
  draft.value = "";
  setOpenMobile(false);
}
</script>

<template>
  <Sidebar collapsible="icon" class="sticky top-0 bottom-auto h-full">
    <SidebarHeader class="gap-2 px-3 py-2 group-data-[collapsible=icon]:px-1">
      <SidebarMenu>
        <SidebarMenuItem>
          <SidebarMenuButton as-child tooltip="Document AI" class="gap-2 px-0 pointer-coarse:min-h-11 group-data-[collapsible=icon]:p-0! pointer-coarse:group-data-[collapsible=icon]:min-w-11">
            <NuxtLink to="/" aria-label="Document AI home" @click="setOpenMobile(false)">
              <span class="grid size-8 shrink-0 place-items-center rounded-xl bg-primary text-primary-foreground">
                <Sparkles class="size-4 text-(--champagne-300)" aria-hidden="true" />
              </span>
              <span class="text-sm font-semibold group-data-[collapsible=icon]:hidden">Document AI</span>
            </NuxtLink>
          </SidebarMenuButton>
        </SidebarMenuItem>
      </SidebarMenu>

      <Button as-child size="sm" class="w-full pointer-coarse:min-h-11 group-data-[collapsible=icon]:size-9 group-data-[collapsible=icon]:p-0 pointer-coarse:group-data-[collapsible=icon]:min-w-11">
        <NuxtLink to="/" aria-label="New conversation" title="New conversation" @click="startConversation">
          <Plus aria-hidden="true" />
          <span class="group-data-[collapsible=icon]:hidden">New conversation</span>
        </NuxtLink>
      </Button>
    </SidebarHeader>

    <SidebarContent>
      <nav aria-label="Workspace" class="flex flex-col gap-1">
        <SidebarGroup class="px-3 py-1 group-data-[collapsible=icon]:px-1">
          <SidebarMenu>
            <SidebarMenuItem v-for="item in documentItems" :key="item.label">
              <SidebarMenuButton
                as-child
                :is-active="route.path === '/documents' && (route.query.upload === '1') === item.upload"
                :tooltip="item.label"
                class="pointer-coarse:min-h-11 pointer-coarse:group-data-[collapsible=icon]:min-w-11"
              >
                <NuxtLink :to="item.to" :aria-label="item.label" @click="setOpenMobile(false)">
                  <component :is="item.icon" class="text-muted-foreground" aria-hidden="true" />
                  <span class="group-data-[collapsible=icon]:hidden">{{ item.label }}</span>
                </NuxtLink>
              </SidebarMenuButton>
            </SidebarMenuItem>
            <SidebarMenuItem class="hidden group-data-[collapsible=icon]:block">
              <SidebarMenuButton as-child :is-active="route.path === '/history' || route.path.startsWith('/chat/')" tooltip="History" class="pointer-coarse:min-h-11 pointer-coarse:min-w-11">
                <NuxtLink to="/history" aria-label="History" @click="setOpenMobile(false)">
                  <History aria-hidden="true" />
                </NuxtLink>
              </SidebarMenuButton>
            </SidebarMenuItem>
          </SidebarMenu>
        </SidebarGroup>

        <Collapsible default-open class="group/conversations flex flex-col gap-1 px-3 group-data-[collapsible=icon]:hidden">
          <SidebarSeparator class="mx-0 my-1 w-full" />
          <CollapsibleTrigger as-child>
            <Button variant="ghost" size="sm" class="justify-between px-2 text-xs tracking-wide text-muted-foreground uppercase pointer-coarse:min-h-11">
              Conversations
              <ChevronDown class="transition-transform group-data-[state=closed]/conversations:-rotate-90" aria-hidden="true" />
            </Button>
          </CollapsibleTrigger>
          <CollapsibleContent>
            <SidebarMenu>
              <SidebarMenuItem v-for="starter in conversationStarters" :key="starter.id">
                <SidebarMenuButton
                  as-child
                  :is-active="route.path === '/' && route.query.starter === starter.id"
                  class="text-muted-foreground pointer-coarse:min-h-11"
                >
                  <NuxtLink :to="{ path: '/', query: { starter: starter.id } }" @click="setOpenMobile(false)">
                    {{ starter.label }}
                  </NuxtLink>
                </SidebarMenuButton>
              </SidebarMenuItem>
              <SidebarMenuItem>
                <SidebarMenuButton as-child :is-active="route.path === '/history' || route.path.startsWith('/chat/')" class="text-muted-foreground pointer-coarse:min-h-11">
                  <NuxtLink to="/history" @click="setOpenMobile(false)">History</NuxtLink>
                </SidebarMenuButton>
              </SidebarMenuItem>
            </SidebarMenu>
          </CollapsibleContent>
        </Collapsible>
      </nav>
    </SidebarContent>

    <SidebarFooter class="gap-2 px-3 pb-2 group-data-[collapsible=icon]:px-1">
      <SidebarSeparator class="mx-0 w-full" />
      <SidebarMenu>
        <SidebarMenuItem>
          <SidebarMenuButton as-child tooltip="My account" class="gap-2 px-0 pointer-coarse:min-h-11 group-data-[collapsible=icon]:p-0! pointer-coarse:group-data-[collapsible=icon]:min-w-11">
            <NuxtLink to="/login" aria-label="My account" @click="setOpenMobile(false)">
              <span class="grid size-8 shrink-0 place-items-center rounded-full bg-(--champagne-300) text-(--obsidian-900)">
                <UserRound class="size-4" aria-hidden="true" />
              </span>
              <span class="group-data-[collapsible=icon]:hidden">My account</span>
            </NuxtLink>
          </SidebarMenuButton>
        </SidebarMenuItem>
      </SidebarMenu>
    </SidebarFooter>
  </Sidebar>
</template>
