<script setup lang="ts">
import { Download, FileText, FolderClosed, RotateCcw, Trash2 } from "@lucide/vue";
import { useInfiniteQuery, useQueryClient } from "@tanstack/vue-query";
import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert";
import {
  AlertDialog, AlertDialogCancel, AlertDialogContent, AlertDialogDescription,
  AlertDialogFooter, AlertDialogHeader, AlertDialogTitle,
} from "@/components/ui/alert-dialog";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Empty, EmptyDescription, EmptyHeader, EmptyMedia, EmptyTitle } from "@/components/ui/empty";
import { Skeleton } from "@/components/ui/skeleton";
import { Spinner } from "@/components/ui/spinner";

interface WorkspaceDocument {
  id: string;
  filename: string;
  status: "queued" | "processing" | "ready" | "failed" | "deleting" | "deleted";
  size: number;
  error: string | null;
  created_at: string;
}

const labels: Record<WorkspaceDocument["status"], string> = {
  queued: "Queued", processing: "Processing", ready: "Ready",
  failed: "Needs attention", deleting: "Removing", deleted: "Removed",
};
const pageSize = 25;
const api = useConversationApi();
const queryClient = useQueryClient();
let removalTrigger: HTMLElement | null = null;
const pendingId = ref<string>();
const removal = ref<WorkspaceDocument>();
const notice = ref("");
const error = ref("");
const controller = new AbortController();
onScopeDispose(() => controller.abort());

const queryKey = computed(() => ["documents", ...api.scope.value]);
const { data, isPending, isError, isFetching, fetchNextPage, hasNextPage, refetch } = useInfiniteQuery({
  queryKey,
  enabled: api.signedIn,
  initialPageParam: 0,
  queryFn: ({ pageParam, signal }) =>
    api.json<WorkspaceDocument[]>(`/documents?limit=${pageSize}&offset=${pageParam}`, { signal }),
  getNextPageParam: (last, _pages, offset) => last.length === pageSize ? offset + pageSize : undefined,
  refetchInterval: (query) => query.state.data?.pages.some((page) =>
    page.some((file) => ["queued", "processing", "deleting"].includes(file.status))) ? 2500 : false,
  refetchIntervalInBackground: true,
});
const documents = computed(() => [...new Map(data.value?.pages.flat().map((file) => [file.id, file])).values()]);
function confirmRemoval(file: WorkspaceDocument, event: MouseEvent) {
  removalTrigger = event.currentTarget as HTMLElement;
  removal.value = file;
}

function restoreRemovalFocus(event: Event) {
  event.preventDefault();
  const target = removalTrigger?.isConnected && !removalTrigger.hasAttribute("disabled")
    ? removalTrigger
    : document.getElementById("document-library-title");
  target?.focus();
  removalTrigger = null;
}

async function documentAction(file: WorkspaceDocument, action: "download" | "retry" | "delete") {
  if (pendingId.value) return;
  const key = queryKey.value;
  pendingId.value = file.id;
  error.value = "";
  notice.value = "";
  const path = `/documents/${encodeURIComponent(file.id)}`;
  try {
    if (action === "download") {
      const response = await api.request(`${path}/content`, { signal: controller.signal });
      const blob = await response.blob();
      if (controller.signal.aborted) return;
      const url = URL.createObjectURL(blob);
      const link = document.createElement("a");
      link.href = url;
      link.download = file.filename;
      link.click();
      window.setTimeout(() => URL.revokeObjectURL(url), 1000);
    } else {
      await api.request(action === "retry" ? `${path}/retry` : path, {
        method: action === "retry" ? "POST" : "DELETE",
        signal: controller.signal,
      });
      if (action === "delete") removal.value = undefined;
      void queryClient.invalidateQueries({ queryKey: key });
      notice.value = action === "retry" ? "Document queued for retry." : "Document queued for removal.";
    }
  } catch (cause) {
    if (!controller.signal.aborted) {
      error.value = cause instanceof Error ? cause.message : "The document action failed. Try again.";
      if (action === "delete") removal.value = undefined;
    }
  } finally {
    pendingId.value = undefined;
  }
}

useHead({ title: "Documents · DocuMind" });
</script>

<template>
  <section class="workspace-page">
    <div class="workspace-page-header">
      <h1 id="document-library-title" tabindex="-1" class="workspace-title">Document library</h1>
      <p class="text-sm text-muted-foreground">Manage the files you’ve attached to your conversations.</p>
    </div>

    <Alert v-if="error" variant="destructive" role="alert">
      <AlertTitle>Document action failed</AlertTitle>
      <AlertDescription>{{ error }}</AlertDescription>
    </Alert>
    <p v-if="notice" role="status" class="text-sm text-muted-foreground">{{ notice }}</p>

    <Empty v-if="!api.signedIn.value" class="border bg-card">
      <EmptyHeader>
        <EmptyMedia variant="icon"><FolderClosed aria-hidden="true" /></EmptyMedia>
        <EmptyTitle>Sign in to open your library</EmptyTitle>
      </EmptyHeader>
      <Button as-child size="sm"><NuxtLink to="/login">Sign in</NuxtLink></Button>
    </Empty>
    <div v-else-if="isPending" role="status" aria-label="Loading documents" class="flex flex-col gap-3 rounded-xl border bg-card p-4">
      <Skeleton v-for="row in 3" :key="row" class="h-9 w-full" />
    </div>
    <Alert v-else-if="isError && !documents.length" role="alert">
      <AlertTitle>Documents could not be loaded</AlertTitle>
      <AlertDescription><Button size="sm" variant="outline" :disabled="isFetching" @click="refetch()">Try again</Button></AlertDescription>
    </Alert>
    <Empty v-else-if="!documents.length" class="border bg-card">
      <EmptyHeader>
        <EmptyMedia variant="icon"><FolderClosed aria-hidden="true" /></EmptyMedia>
        <EmptyTitle>No documents yet</EmptyTitle>
        <EmptyDescription>Attach a file in Chat to start building your library.</EmptyDescription>
      </EmptyHeader>
    </Empty>
    <template v-else>
      <ul aria-label="Documents" class="divide-y rounded-xl border bg-card">
        <li v-for="file in documents" :key="file.id" class="flex flex-wrap items-center gap-3 p-3 sm:px-4">
          <FileText class="size-5 shrink-0 text-(--color-link)" aria-hidden="true" />
          <div class="flex min-w-0 flex-1 basis-44 flex-col gap-1">
            <span class="text-sm font-semibold wrap-anywhere">{{ file.filename }}</span>
            <p v-if="file.error" class="text-xs text-muted-foreground">{{ file.error }}</p>
          </div>
          <Badge variant="secondary">{{ labels[file.status] }}</Badge>
          <div class="flex gap-1">
            <Button v-if="file.status === 'ready'" size="icon-sm" variant="ghost" class="pointer-coarse:min-h-11 pointer-coarse:min-w-11" :aria-label="`Download ${file.filename}`" :disabled="!!pendingId" @click="documentAction(file, 'download')"><Download aria-hidden="true" /></Button>
            <Button v-if="file.status === 'failed'" size="icon-sm" variant="ghost" class="pointer-coarse:min-h-11 pointer-coarse:min-w-11" :aria-label="`Retry ${file.filename}`" :disabled="!!pendingId" @click="documentAction(file, 'retry')"><RotateCcw aria-hidden="true" /></Button>
            <Button v-if="file.status !== 'deleting'" size="icon-sm" variant="ghost" class="pointer-coarse:min-h-11 pointer-coarse:min-w-11" :aria-label="`Remove ${file.filename}`" :disabled="!!pendingId" @click="confirmRemoval(file, $event)"><Trash2 aria-hidden="true" /></Button>
          </div>
        </li>
      </ul>
      <Button v-if="hasNextPage" size="sm" variant="outline" class="self-start" :disabled="isFetching" @click="fetchNextPage()">Load more</Button>
    </template>

    <AlertDialog :open="!!removal" @update:open="(open) => { if (!open && !pendingId) removal = undefined; }">
      <AlertDialogContent @close-auto-focus="restoreRemovalFocus">
        <AlertDialogHeader>
          <AlertDialogTitle>Remove document?</AlertDialogTitle>
          <AlertDialogDescription class="wrap-anywhere">{{ removal?.filename }} will become unavailable in chats and citations.</AlertDialogDescription>
        </AlertDialogHeader>
        <AlertDialogFooter>
          <AlertDialogCancel :disabled="!!pendingId">Cancel</AlertDialogCancel>
          <Button variant="destructive" :disabled="!!pendingId" @click="removal && documentAction(removal, 'delete')">
            <Spinner v-if="pendingId" aria-hidden="true" />
            Remove document
          </Button>
        </AlertDialogFooter>
      </AlertDialogContent>
    </AlertDialog>
  </section>
</template>
