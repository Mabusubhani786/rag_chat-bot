<script setup lang="ts">
import { SignOutButton } from "@clerk/nuxt/components";
import { useClerk, useSignIn, useUser } from "@clerk/nuxt/composables";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardFooter, CardHeader, CardTitle } from "@/components/ui/card";
import { FieldSeparator } from "@/components/ui/field";
import { Spinner } from "@/components/ui/spinner";

const { isLoaded, isSignedIn, isError, isFetching } = useClerkIdentity();
const clerk = useClerk();
const { signIn } = useSignIn();
const { user } = useUser();
const email = computed(() => user.value?.primaryEmailAddress?.emailAddress);
const route = useRoute();
const isCallback = computed(() => route.query.google === "callback");
const signingIn = ref(false);
const emailBusy = ref(false);
const verifying = ref(false);
const googleError = ref("");
const incompleteUrl = "/login?google=incomplete";

async function continueWithGoogle() {
  if (!signIn.value || signingIn.value || emailBusy.value) return;
  signingIn.value = true;
  googleError.value = "";
  try {
    await signIn.value.authenticateWithRedirect({
      strategy: "oauth_google",
      redirectUrl: "/login?google=callback",
      redirectUrlComplete: "/",
    });
  } catch {
    googleError.value = "Google sign-in could not start. Try again.";
    signingIn.value = false;
  }
}

watch([isCallback, clerk, isLoaded], async ([callback, client, loaded]) => {
  if (!callback || !client || !loaded || signingIn.value) return;
  signingIn.value = true;
  try {
    await client.handleRedirectCallback({
      signInUrl: "/login",
      signInForceRedirectUrl: "/",
      signUpForceRedirectUrl: "/",
      signUpUrl: incompleteUrl,
      continueSignUpUrl: incompleteUrl,
      firstFactorUrl: incompleteUrl,
      secondFactorUrl: incompleteUrl,
      resetPasswordUrl: incompleteUrl,
      verifyEmailAddressUrl: incompleteUrl,
      verifyPhoneNumberUrl: incompleteUrl,
    });
    if (isCallback.value) await navigateTo(isSignedIn.value ? "/" : incompleteUrl, { replace: true });
  } catch {
    googleError.value = "Google sign-in did not finish. Try again.";
    await navigateTo("/login", { replace: true });
  } finally {
    signingIn.value = false;
  }
}, { immediate: true });
</script>

<template>
  <LoadingIndicator v-if="!isLoaded || isCallback" label="Loading sign-in" class="min-h-40" />
  <Card v-else-if="isSignedIn" class="gap-4 py-4">
    <CardHeader class="px-4">
      <CardTitle as="h1">My account</CardTitle>
      <CardDescription class="break-words">{{ email ?? "Signed in with Clerk." }}</CardDescription>
    </CardHeader>
    <CardContent v-if="isFetching || isError" class="px-4 text-sm">
      <LoadingIndicator v-if="isFetching" label="Checking workspace access" class="min-h-10" />
      <p v-else role="alert">The workspace API could not verify this session.</p>
    </CardContent>
    <CardFooter class="flex-wrap gap-2 px-4">
      <Button as-child size="sm"><NuxtLink to="/">Back to chat</NuxtLink></Button>
      <SignOutButton redirect-url="/login">
        <Button variant="outline" size="sm">Sign out</Button>
      </SignOutButton>
    </CardFooter>
  </Card>
  <Card v-else class="gap-7 rounded-none border-0 bg-transparent py-0 shadow-none">
    <CardHeader class="gap-4 px-0">
      <CardTitle as="h1" class="font-heading text-[clamp(2.75rem,4.3vw,4.25rem)] leading-[1.12] font-normal tracking-tight">
        {{ verifying ? "Check your email" : "Sign in" }}
      </CardTitle>
      <CardDescription v-if="!verifying">Choose how you’d like to sign in.</CardDescription>
    </CardHeader>
    <CardContent class="flex flex-col gap-5 px-0">
      <template v-if="!verifying">
        <Button variant="outline" class="h-11 w-full lg:h-12" :disabled="!signIn || signingIn || emailBusy" @click="continueWithGoogle">
          <Spinner v-if="signingIn" data-icon="inline-start" aria-hidden="true" />
          <img v-else src="/google-g.png" alt="" width="18" height="18" data-icon="inline-start" />
          Continue with Google
        </Button>
        <p v-if="googleError || route.query.google === 'incomplete'" role="alert" class="text-sm text-destructive">
          {{ googleError || "Google sign-in needs an additional step. Try another Google account or contact your admin." }}
        </p>
        <FieldSeparator class="my-0">or</FieldSeparator>
      </template>
      <ClerkEmailForm v-model:verifying="verifying" :disabled="signingIn" @busy="emailBusy = $event" />
    </CardContent>
  </Card>
</template>
