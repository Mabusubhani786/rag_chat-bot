<script setup lang="ts">
import { ArrowUp, BookOpen, Files, NotepadText, Paperclip, Search, Sparkles } from "@lucide/vue";
import { Button } from "@/components/ui/button";
import { InputGroup, InputGroupAddon, InputGroupButton, InputGroupTextarea } from "@/components/ui/input-group";
import { conversationStarters } from "@/utils/conversation-starters";

const route = useRoute();
const draft = useState("chat-draft", () => "");
const sendUnavailable = ref(false);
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
  sendUnavailable.value = false;
});

function useSuggestion(prompt: string) {
  draft.value = prompt;
  document.getElementById("workspace-question")?.focus();
}

function submitDraft() {
  if (draft.value.trim()) sendUnavailable.value = true;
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
            :disabled="!draft.trim()"
            class="pointer-coarse:min-h-11 pointer-coarse:min-w-11"
          >
            <ArrowUp aria-hidden="true" />
          </InputGroupButton>
        </InputGroupAddon>
      </InputGroup>
      <p v-if="sendUnavailable" role="status" class="text-sm text-muted-foreground">
        Sending will be available once sign-in is connected. Your draft is still here.
      </p>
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
