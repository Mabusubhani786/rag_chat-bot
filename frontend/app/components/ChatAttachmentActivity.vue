<script setup lang="ts">
import { useInfiniteQuery } from "@tanstack/vue-query";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";

const props = defineProps<{ conversationId: string; attachment: ChatAttachment }>();
const emit = defineEmits<{ retry: [id: string] }>();
const api = useConversationApi();
const expanded = ref(false);
const pageSize = 25;
const statusLabels: Record<ChatAttachment["status"], string> = {
  queued: "Queued", processing: "Processing", ready: "Ready",
  failed: "Failed", deleting: "Removing", deleted: "Removed",
};
const jobs = useInfiniteQuery({
  queryKey: computed(() => ["attachment-activity", ...api.scope.value, props.conversationId,
    props.attachment.id, props.attachment.updated_at]),
  enabled: computed(() => expanded.value && api.signedIn.value),
  initialPageParam: 0,
  queryFn: ({ signal, pageParam }) => api.json<AttachmentEvent[]>(
    `/conversations/${encodeURIComponent(props.conversationId)}/documents/${encodeURIComponent(props.attachment.id)}/jobs?limit=${pageSize}&offset=${pageParam}`,
    { signal },
  ),
  getNextPageParam: (last, _pages, offset) => last.length === pageSize ? offset + last.length : undefined,
});
</script>

<template>
  <details class="min-w-0 px-3 py-2" @toggle="expanded = ($event.target as HTMLDetailsElement).open">
    <summary class="cursor-pointer rounded-md py-1 text-sm focus-visible:outline-2 focus-visible:outline-ring">
      <span class="inline-flex max-w-[calc(100%-1.5rem)] flex-wrap items-center gap-2 align-middle">
        <span class="min-w-0 font-medium wrap-anywhere">{{ attachment.filename }}</span>
        <Badge variant="secondary" role="status">{{ statusLabels[attachment.status] }}</Badge>
      </span>
    </summary>
    <div v-if="expanded" class="flex flex-col gap-2 py-2 text-xs text-muted-foreground">
      <p v-if="jobs.isPending.value" role="status">Loading file activity…</p>
      <p v-else-if="jobs.isError.value" role="alert">
        File activity could not be loaded.
        <Button variant="link" size="sm" @click="jobs.refetch()">Try again</Button>
      </p>
      <ol v-else class="flex flex-col gap-2" aria-label="File activity">
        <li v-for="event in jobs.data.value?.pages.flat()" :key="event.id" class="flex flex-wrap items-baseline gap-x-2">
          <span class="font-semibold text-foreground">{{ statusLabels[event.status] }}</span>
          <NuxtTime :datetime="event.created_at" month="short" day="numeric" hour="numeric" minute="2-digit" />
          <p v-if="event.error" class="basis-full wrap-anywhere">{{ event.error }}</p>
        </li>
      </ol>
      <Button v-if="jobs.hasNextPage.value" class="self-start" size="sm" variant="outline" @click="jobs.fetchNextPage()">Older events</Button>
      <Button v-if="attachment.status === 'failed'" class="self-start" size="sm" variant="outline" @click="emit('retry', attachment.id)">Retry processing</Button>
    </div>
  </details>
</template>
