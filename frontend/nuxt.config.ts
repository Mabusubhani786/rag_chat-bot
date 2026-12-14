// https://nuxt.com/docs/api/configuration/nuxt-config
const clerkPublishableKey = process.env.NUXT_PUBLIC_CLERK_PUBLISHABLE_KEY || "";

export default defineNuxtConfig({
  modules: ["@nuxtjs/tailwindcss", "shadcn-nuxt", ...(clerkPublishableKey ? ["@clerk/nuxt"] : [])],
  clerk: {
    skipServerMiddleware: true,
    signInUrl: "/login",
    signInForceRedirectUrl: "/",
    signUpForceRedirectUrl: "/",
  },
  css: ["~/assets/css/tailwind.css"],
  runtimeConfig: {
    clerk: { secretKey: "" },
    clerkAuthorizedParties: "http://localhost:3000,http://127.0.0.1:3000",
    public: {
      apiBase: "http://127.0.0.1:8000/api/v1",
      clerk: { publishableKey: clerkPublishableKey },
    },
  },
  shadcn: {
    /**
     * Prefix for all the imported component.
     * @default "Ui"
     */
    prefix: "",
    /**
     * Directory that the component lives in.
     * Will respect the Nuxt aliases.
     * @link https://nuxt.com/docs/api/nuxt-config#alias
     * @default "@/components/ui"
     */
    componentDir: "@/components/ui",
  },
  compatibilityDate: "2025-07-15",
  devtools: { enabled: false },
  vite: {
    server: {
      hmr: { overlay: false },
    },
  },
});
