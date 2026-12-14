<script setup lang="ts">
import { ArrowUp, BookOpen, Files, NotepadText, Paperclip, Search, Sparkles } from "@lucide/vue";
import { useQueryClient } from "@tanstack/vue-query";
import { Button } from "@/components/ui/button";
import { InputGroup, InputGroupAddon, InputGroupButton, InputGroupTextarea } from "@/components/ui/input-group";
import { Spinner } from "@/components/ui/spinner";
import { conversationStarters } from "@/utils/conversation-starters";

const route = useRoute();
const draft = useChatDraft();
const api = useConversationApi();
const queryClient = useQueryClient();
const sending = ref(false);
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
  if (!draft.value.trim() && !sending.value) conversationId = undefined;
});

function useSuggestion(prompt: string) {
  draft.value = prompt;
  document.getElementById("workspace-question")?.focus();
}

async function submitDraft() {
  const question = draft.value.trim();
  if (!question || sending.value) return;
  if (!api.signedIn.value) {
    error.value = "Sign in to send a message.";
    return;
  }

  if (previous?.question !== question) previous = { question, requestId: crypto.randomUUID() };
  const requestId = previous.requestId;
  const scope = api.scope.value;
  sending.value = true;
  error.value = "";
  try {
    if (!conversationId) {
      const conversation = await api.json<ConversationSummary>("/conversations", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ title: Array.from(question.replace(/\s+/g, " ")).slice(0, 160).join("") }),
        signal: controller.signal,
      });
      conversationId = conversation.id;
      void queryClient.invalidateQueries({ queryKey: ["conversations", ...scope] });
    }
    await api.send(conversationId, question, requestId, controller.signal);
    draft.value = "";
    await navigateTo(`/chat/${conversationId}`);
  } catch (cause) {
    if (!controller.signal.aborted) error.value = cause instanceof Error ? cause.message : "Sending failed. Try again.";
  } finally {
    sending.value = false;
  }
}

useHead({ title: "Chat · Document AI" });
</script>

<template>
  <section class="mx-auto flex w-full max-w-2xl flex-1 flex-col justify-center gap-4 py-5 sm:py-6">
    <div class="flex flex-col items-center gap-2.5 text-center sm:gap-3">
      <Sparkles class="size-6 text-(--color-accent)" aria-hidden="true" />
      <p class="text-xs tracking-wide text-(--color-link) uppercase">
        Your intelligent workspace
      </p>
      <h1 class="w-full text-balance font-heading text-[clamp(1.875rem,4.5vw,3.25rem)] leading-tight font-semibold tracking-(--tracking-display)">
        Knowledge,
        <em class="block">beautifully refined.</em>
      </h1>
      <p class="max-w-lg text-pretty text-sm text-muted-foreground">
        Explore your documents and discover meaningful insights.
      </p>
    </div>

    <form aria-label="Chat composer" class="flex flex-col gap-2" @submit.prevent="submitDraft">
      <InputGroup class="rounded-xl border-(--champagne-300) bg-card shadow-none">
        <InputGroupTextarea
          id="workspace-question"
          v-model="draft"
          aria-label="Ask about your documents"
          placeholder="Ask anything about your documents..."
          rows="2"
          maxlength="4000"
          :disabled="sending"
          class="min-h-12 px-3 pt-2 pb-0 text-sm pointer-coarse:text-base"
        />
        <InputGroupAddon align="block-end" class="flex justify-between gap-2 px-2 pb-2">
          <InputGroupButton as-child size="sm" class="pointer-coarse:min-h-11">
            <NuxtLink to="/documents">
              <Paperclip data-icon="inline-start" aria-hidden="true" />
              Documents
            </NuxtLink>
          </InputGroupButton>
          <InputGroupButton
            type="submit"
            variant="default"
            size="icon-sm"
            aria-label="Send message"
            :disabled="!draft.trim() || sending"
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

    <div class="grid grid-cols-1 gap-2 min-[400px]:grid-cols-2">
      <Button
        v-for="suggestion in suggestions"
        :key="suggestion.label"
        type="button"
        variant="outline"
        size="sm"
        class="h-auto min-h-16 min-w-0 justify-start gap-2 rounded-xl bg-card p-2.5 text-left whitespace-normal shadow-none"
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
