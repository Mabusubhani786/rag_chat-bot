import { dehydrate, hydrate, QueryClient, VueQueryPlugin } from "@tanstack/vue-query";
import type { DehydratedState } from "@tanstack/vue-query";

export default defineNuxtPlugin((nuxtApp) => {
  const queryClient = new QueryClient();
  const queryState = useState<DehydratedState | null>("vue-query", () => null);

  nuxtApp.vueApp.use(VueQueryPlugin, { queryClient });

  if (import.meta.server) {
    nuxtApp.hook("app:rendered", () => {
      queryState.value = dehydrate(queryClient);
    });
  }

  if (import.meta.client && queryState.value) {
    hydrate(queryClient, queryState.value);
  }
});
