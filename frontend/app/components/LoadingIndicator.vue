<script setup lang="ts">
import { Spinner } from "@/components/ui/spinner";

defineProps<{ label: string }>();
</script>

<template>
  <div class="grid w-full place-items-center" role="status">
    <Spinner class="size-6 text-muted-foreground motion-reduce:animate-none" aria-hidden="true" />
    <span class="sr-only">{{ label }}</span>
  </div>
</template>
