import { useAuth } from "@clerk/nuxt/composables";

export default defineNuxtRouteMiddleware((to) => {
  if (!useRuntimeConfig().public.clerk.publishableKey) return;
  if (import.meta.server) useResponseHeader("Cache-Control").value = "private, no-store";
  if (to.path === "/login") return;

  if (import.meta.server) {
    const auth = useRequestEvent()?.context.auth?.({ acceptsToken: "session_token" });
    if (!auth?.userId) return navigateTo("/login");
    return;
  }

  const { isLoaded, isSignedIn } = useAuth();
  if (isLoaded.value && !isSignedIn.value) return navigateTo("/login");
});
