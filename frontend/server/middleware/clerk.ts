export default defineEventHandler(async (event) => {
  const config = useRuntimeConfig(event);
  if (!config.public.clerk.publishableKey) return;

  const authorizedParties = config.clerkAuthorizedParties
    .split(",")
    .map((origin) => origin.trim())
    .filter(Boolean);
  if (
    !config.clerk.secretKey ||
    !authorizedParties.length ||
    authorizedParties.includes("*")
  ) {
    throw createError({
      statusCode: 503,
      statusMessage: "Clerk verification is not configured",
    });
  }

  const { clerkMiddleware } = await import("@clerk/nuxt/server");
  return clerkMiddleware({ authorizedParties })(event);
});
