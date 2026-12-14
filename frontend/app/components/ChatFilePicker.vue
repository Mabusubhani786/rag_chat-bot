<script setup lang="ts">
import { Paperclip } from "@lucide/vue";
import { InputGroupButton } from "@/components/ui/input-group";
import { Spinner } from "@/components/ui/spinner";

defineProps<{ busy: boolean; disabled?: boolean }>();
const emit = defineEmits<{ select: [file: File]; invalid: [message: string] }>();
const picker = useTemplateRef<HTMLInputElement>("chat-file-input");

function selectFile(event: Event) {
  const input = event.target as HTMLInputElement;
  const file = input.files?.item(0);
  input.value = "";
  if (!file) return;
  if (!/\.(pdf|docx|txt)$/i.test(file.name)) {
    emit("invalid", "Choose a PDF, DOCX, or TXT file.");
  } else if (!file.size || file.size > 50 * 1024 * 1024) {
    emit("invalid", "Choose a nonempty file up to 50 MB.");
  } else {
    emit("select", file);
  }
}
</script>

<template>
  <input ref="chat-file-input" type="file" accept=".pdf,.docx,.txt" hidden @change="selectFile">
  <InputGroupButton
    type="button" size="sm" :disabled="disabled || busy"
    title="PDF, DOCX, or TXT up to 50 MB" class="pointer-coarse:min-h-11"
    @click="picker?.click()"
  >
    <Spinner v-if="busy" aria-hidden="true" />
    <Paperclip v-else data-icon="inline-start" aria-hidden="true" />
    {{ busy ? "Uploading…" : "Attach file" }}
  </InputGroupButton>
</template>
