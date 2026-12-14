import { useAuth } from "@clerk/nuxt/composables";
import { useQuery } from "@tanstack/vue-query";

export function useClerkIdentity() {
  const { isLoaded, isSignedIn, userId, sessionId, getToken } = useAuth();
  const { apiBase } = useRuntimeConfig().public;
  const identity = useQuery({
    queryKey: ["clerk-identity", userId, sessionId],
    enabled: computed(() => isSignedIn.value === true && Boolean(userId.value && sessionId.value)),
    retry: false,
    queryFn: async ({ queryKey, signal }) => {
      const token = await getToken.value();
      if (!token) throw new Error("Sign in again to continue.");
      const actor = await $fetch<{ id: string }>("/me", {
        baseURL: apiBase,
        headers: { Authorization: `Bearer ${token}` },
        signal,
      });
      if (actor.id !== queryKey[1]) throw new Error("The active account changed.");
      return actor;
    },
  });
  return { isLoaded, isSignedIn, ...identity };
}
