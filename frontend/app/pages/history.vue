<script setup lang="ts">
import { ChevronRight, History } from "@lucide/vue";
import { useInfiniteQuery } from "@tanstack/vue-query";
import { Button } from "@/components/ui/button";
import { Empty, EmptyHeader, EmptyMedia, EmptyTitle } from "@/components/ui/empty";
import { Skeleton } from "@/components/ui/skeleton";
import { Spinner } from "@/components/ui/spinner";

useHead({ title: "History · DocuMind" });
const api = useConversationApi();
const { data, isPending, isError, isFetching, fetchNextPage, hasNextPage, refetch } = useInfiniteQuery({
  queryKey: computed(() => ["conversations", ...api.scope.value]),
  enabled: api.signedIn,
  initialPageParam: 0,
  queryFn: ({ pageParam, signal }) =>
    api.json<ConversationSummary[]>(`/conversations?limit=${historyPageSize}&offset=${pageParam}`, { signal }),
  getNextPageParam: (last, _pages, offset) => last.length === historyPageSize ? offset + last.length : undefined,
});
const conversations = computed(() =>
  [...new Map(data.value?.pages.flat().map((item) => [item.id, item] as const)).values()],
);
</script>

<template>
  <section class="workspace-page">
    <div class="workspace-page-header">
      <h1 class="workspace-title">Conversation history</h1>
      <p class="text-sm text-muted-foreground">Pick up where you left off.</p>
    </div>
    <p v-if="!api.signedIn.value" class="text-sm text-muted-foreground">Sign in to view your history.</p>
    <div v-else-if="isPending && !isError" role="status">
      <span class="sr-only">Loading conversations</span>
      <ul class="divide-y rounded-xl border bg-card" aria-hidden="true">
        <li v-for="row in 4" :key="row" class="flex min-h-11 items-center justify-between gap-3 px-3">
          <Skeleton class="h-4 w-40 max-w-[58%]" />
          <Skeleton class="h-3 w-16 shrink-0" />
        </li>
      </ul>
    </div>
    <div v-else-if="isError" class="flex items-center gap-2" role="alert">
      <p class="text-sm">Your history could not be loaded.</p>
      <Button size="sm" variant="outline" :disabled="isFetching" @click="refetch()">Try again</Button>
    </div>
    <Empty v-else-if="!conversations.length" class="gap-3 border p-4 md:p-6">
      <EmptyHeader>
        <EmptyMedia variant="icon">
          <History aria-hidden="true" />
        </EmptyMedia>
        <EmptyTitle>No conversations yet</EmptyTitle>
      </EmptyHeader>
    </Empty>
    <template v-else>
      <ul class="divide-y rounded-xl border bg-card">
        <li v-for="conversation in conversations" :key="conversation.id">
          <NuxtLink
            :to="`/chat/${conversation.id}`"
            class="flex min-h-13 items-center gap-3 px-4 py-2 text-sm hover:bg-accent focus-visible:outline-2 focus-visible:-outline-offset-2 focus-visible:outline-ring"
          >
            <span class="min-w-0 flex-1 font-medium wrap-anywhere">{{ conversation.title }}</span>
            <NuxtTime :datetime="conversation.created_at" year="numeric" month="short" day="numeric" class="shrink-0 text-xs text-muted-foreground" />
            <ChevronRight class="size-4 shrink-0 text-(--color-link)" aria-hidden="true" />
          </NuxtLink>
        </li>
      </ul>
      <Button v-if="hasNextPage" size="sm" variant="outline" class="self-start" :disabled="isFetching" @click="fetchNextPage()">
        <Spinner v-if="isFetching" aria-hidden="true" />
        Load more
      </Button>
    </template>
  </section>
</template>
