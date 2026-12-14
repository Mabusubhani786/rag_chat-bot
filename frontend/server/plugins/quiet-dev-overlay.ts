export default defineNitroPlugin((nitroApp) => {
  if (!import.meta.dev) return;

  nitroApp.hooks.hook("render:html", (html) => {
    // Nuxt 4.7 injects its error and warning badge independently of DevTools.
    html.head = html.head.filter((chunk) => !chunk.includes("window.__NUXT_DEV_ERROR__="));
  });
});
