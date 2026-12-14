<script setup lang="ts">
import { ArrowUp, BookOpen, Files, NotepadText, Search } from "@lucide/vue";
import { useQueryClient } from "@tanstack/vue-query";
import { Button } from "@/components/ui/button";
import { InputGroup, InputGroupAddon, InputGroupButton, InputGroupTextarea } from "@/components/ui/input-group";
import { Spinner } from "@/components/ui/spinner";
import { conversationStarters } from "@/utils/conversation-starters";

const route = useRoute();
const draft = useChatDraft();
const draftTransfer = useChatDraftTransfer();
const api = useConversationApi();
const queryClient = useQueryClient();
const sending = ref(false);
const attaching = ref(false);
const error = ref("");
const controller = new AbortController();
let conversationId: string | undefined;
let previous: { question: string; requestId: string } | undefined;
onScopeDispose(() => controller.abort());
const suggestions = [
  { label: "Summarize", description: "Extract key insights", icon: NotepadText, prompt: "Summarize the key insights in my documents." },
  { label: "Explore", description: "Find precise answers", icon: Search, prompt: "Which sections of my documents address " },
  { label: "Compare", description: "Identify differences", icon: Files, prompt: "Compare the main arguments and differences across my documents." },
  { label: "Discover", description: "Understand your sources", icon: BookOpen, prompt: "What sources do my documents use, and how do they support the conclusions?" },
] as const;

watch(
  () => route.query.starter,
  (id) => {
    const starter = conversationStarters.find((item) => item.id === id);
    if (starter) draft.value = starter.prompt;
  },
  { immediate: true },
);

watch(draft, () => {
  error.value = "";
  if (!draft.value.trim() && !sending.value && !attaching.value) conversationId = undefined;
});

function useSuggestion(prompt: string) {
  draft.value = prompt;
  document.getElementById("workspace-question")?.focus();
}

async function ensureConversation(title: string) {
  if (conversationId) return conversationId;
  const scope = api.scope.value;
  const conversation = await api.json<ConversationSummary>("/conversations", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ title: Array.from(title.replace(/\s+/g, " ").trim()).slice(0, 160).join("") || "New conversation" }),
    signal: controller.signal,
  });
  conversationId = conversation.id;
  void queryClient.invalidateQueries({ queryKey: ["conversations", ...scope] });
  return conversation.id;
}

async function attachFile(file: File) {
  if (attaching.value || sending.value || !api.signedIn.value) return;
  attaching.value = true;
  error.value = "";
  try {
    const id = await ensureConversation(file.name);
    await api.attach(id, file, controller.signal);
    draftTransfer.value = { id, text: draft.value };
    draft.value = "";
    await navigateTo(`/chat/${id}`);
  } catch (cause) {
    if (!controller.signal.aborted) error.value = cause instanceof Error ? cause.message : "Upload failed. Try again.";
  } finally {
    attaching.value = false;
  }
}

async function submitDraft() {
  const question = draft.value.trim();
  if (!question || sending.value || attaching.value) return;
  if (!api.signedIn.value) {
    error.value = "Sign in to send a message.";
    return;
  }

  if (previous?.question !== question) previous = { question, requestId: crypto.randomUUID() };
  const requestId = previous.requestId;
  sending.value = true;
  error.value = "";
  try {
    const id = await ensureConversation(question);
    await api.send(id, question, requestId, controller.signal);
    draft.value = "";
    await navigateTo(`/chat/${id}`);
  } catch (cause) {
    if (!controller.signal.aborted) error.value = cause instanceof Error ? cause.message : "Sending failed. Try again.";
  } finally {
    sending.value = false;
  }
}

useHead({ title: "Chat · DocuMind" });
</script>

<template>
  <section class="mx-auto flex w-full max-w-3xl flex-1 flex-col gap-6 px-4 py-7 sm:justify-center sm:gap-7 sm:px-8 sm:py-10">
    <div class="flex flex-col items-center gap-3 text-center">
      <span class="grid size-11 place-items-center rounded-xl border border-(--champagne-300) bg-card text-(--color-link)">
        <BookOpen class="size-5" aria-hidden="true" />
      </span>
      <h1 class="text-balance font-heading text-[clamp(2.4rem,5.8vw,4.25rem)] leading-[1.06] font-medium tracking-(--tracking-display)">
        Knowledge,
        <em class="block font-normal">beautifully refined.</em>
      </h1>
      <p class="max-w-md text-pretty text-sm leading-relaxed text-muted-foreground">
        Ask a question about your documents and follow the citations back to the source.
      </p>
    </div>

    <form aria-label="Chat composer" class="flex flex-col gap-2" @submit.prevent="submitDraft">
      <InputGroup class="rounded-2xl border-(--champagne-400) bg-card shadow-sm">
        <InputGroupTextarea
          id="workspace-question"
          v-model="draft"
          aria-label="Ask about your documents"
          placeholder="Ask anything about your documents..."
          rows="2"
          maxlength="4000"
          :disabled="sending"
          class="min-h-15 px-4 pt-3.5 pb-0 text-sm pointer-coarse:text-base"
        />
        <InputGroupAddon align="block-end" class="flex justify-between gap-2 px-3 pb-3">
          <ChatFilePicker :busy="attaching" :disabled="sending || !api.signedIn.value" @select="attachFile" @invalid="error = $event" />
          <InputGroupButton
            type="submit"
            variant="default"
            size="icon-sm"
            aria-label="Send message"
            :disabled="!draft.trim() || sending || attaching"
            class="pointer-coarse:min-h-11 pointer-coarse:min-w-11"
          >
            <Spinner v-if="sending" aria-hidden="true" />
            <ArrowUp v-else aria-hidden="true" />
          </InputGroupButton>
        </InputGroupAddon>
      </InputGroup>
      <p v-if="sending" role="status" class="sr-only">Preparing your reply</p>
      <p v-else-if="error" role="alert" class="text-sm text-muted-foreground">{{ error }}</p>
    </form>

    <div class="grid grid-cols-2 gap-2 sm:gap-3">
      <Button
        v-for="suggestion in suggestions"
        :key="suggestion.label"
        type="button"
        variant="outline"
        size="sm"
        class="h-auto min-h-17 min-w-0 items-start justify-start gap-2 rounded-xl bg-card p-3 text-left whitespace-normal shadow-none sm:items-center sm:gap-3"
        @click="useSuggestion(suggestion.prompt)"
      >
        <component :is="suggestion.icon" data-icon="inline-start" class="text-(--color-link)" aria-hidden="true" />
        <span class="flex min-w-0 flex-col gap-0.5">
          <span class="text-sm font-semibold">{{ suggestion.label }}</span>
          <span class="text-xs font-normal text-muted-foreground">{{ suggestion.description }}</span>
        </span>
      </Button>
    </div>
  </section>
</template>
