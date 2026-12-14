<script setup lang="ts">
import { useClerk, useSignIn, useSignUp } from "@clerk/nuxt/composables";
import { useForm } from "vee-validate";
import { Button } from "@/components/ui/button";
import { Field, FieldError, FieldGroup, FieldLabel } from "@/components/ui/field";
import { Input } from "@/components/ui/input";
import { Spinner } from "@/components/ui/spinner";

const props = defineProps<{ disabled?: boolean }>();
const emit = defineEmits<{ busy: [value: boolean] }>();
const awaitingCode = defineModel<boolean>("verifying", { default: false });
const clerk = useClerk();
const { signIn } = useSignIn();
const { signUp } = useSignUp();
const { defineField } = useForm({ initialValues: { email: "", code: "" } });
const [email] = defineField("email");
const [code] = defineField("code");
const creatingAccount = ref(false);
const pending = ref(false);
const error = ref("");
let emailAddressId = "";

watch(pending, (value) => emit("busy", value), { flush: "sync" });
watch([email, code], () => { error.value = ""; });
watch(awaitingCode, (value) => {
  document.getElementById(value ? "clerk-email-code" : "clerk-email")?.focus();
}, { flush: "post" });
onScopeDispose(() => emit("busy", false));

function changeMode() {
  creatingAccount.value = !creatingAccount.value;
  error.value = "";
}

function changeEmail() {
  awaitingCode.value = false;
  code.value = "";
  emailAddressId = "";
  error.value = "";
}

async function sendCode() {
  const address = email.value.trim();
  if (!address || pending.value || props.disabled) return;
  pending.value = true;
  error.value = "";
  try {
    if (creatingAccount.value) {
      const attempt = signUp.value;
      if (!attempt) throw new Error();
      if (!awaitingCode.value) {
        const result = await attempt.create({ emailAddress: address });
        if (result.missingFields.includes("password")) {
          error.value = "Email sign-up is unavailable. Continue with Google to create an account.";
          return;
        }
      }
      await attempt.prepareEmailAddressVerification({ strategy: "email_code" });
    } else {
      const attempt = signIn.value;
      if (!attempt) throw new Error();
      if (!awaitingCode.value) {
        const result = await attempt.create({ identifier: address });
        const factor = result.supportedFirstFactors?.find(item => item.strategy === "email_code");
        if (!factor || !("emailAddressId" in factor)) {
          error.value = "Email code sign-in is unavailable for this address.";
          return;
        }
        emailAddressId = factor.emailAddressId;
      }
      await attempt.prepareFirstFactor({ strategy: "email_code", emailAddressId });
    }
    code.value = "";
    awaitingCode.value = true;
  } catch {
    error.value = "We couldn’t send a code. Check the email address and try again.";
  } finally {
    pending.value = false;
  }
}

async function verifyCode() {
  if (pending.value || props.disabled || !clerk.value || !/^\d{6}$/.test(code.value.trim())) return;
  pending.value = true;
  error.value = "";
  try {
    const value = code.value.trim();
    const result = creatingAccount.value
      ? await signUp.value?.attemptEmailAddressVerification({ code: value })
      : await signIn.value?.attemptFirstFactor({ strategy: "email_code", code: value });
    if (result?.status !== "complete" || !result.createdSessionId) {
      error.value = "This account needs an additional verification step. Try Google sign-in or contact your admin.";
      return;
    }
    await clerk.value.setActive({ session: result.createdSessionId });
    await navigateTo("/", { replace: true });
  } catch {
    error.value = "That code didn’t work. Try again or request a new code.";
  } finally {
    pending.value = false;
  }
}
</script>

<template>
  <form v-if="!awaitingCode" aria-label="Continue with email" @submit.prevent="sendCode">
    <FieldGroup class="gap-5">
      <Field class="gap-2" :data-invalid="Boolean(error)" :data-disabled="disabled || pending">
        <FieldLabel for="clerk-email">Email address</FieldLabel>
        <Input
          id="clerk-email"
          v-model="email"
          type="email"
          autocomplete="email"
          placeholder="you@example.com"
          required
          class="h-11 lg:h-12"
          :disabled="disabled || pending"
          :aria-invalid="Boolean(error)"
          :aria-describedby="error ? 'clerk-email-error' : undefined"
        />
        <FieldError v-if="error" id="clerk-email-error" :errors="[error]" />
      </Field>
      <div v-if="creatingAccount" id="clerk-captcha" />
      <Button type="submit" class="h-11 w-full lg:h-12" :disabled="disabled || pending">
        <Spinner v-if="pending" data-icon="inline-start" aria-hidden="true" />
        {{ creatingAccount ? "Send sign-up code" : "Send verification code" }}
      </Button>
      <div class="flex flex-wrap items-center gap-x-2 text-sm text-muted-foreground">
        <span>{{ creatingAccount ? "Already have an account?" : "New to Document AI?" }}</span>
        <Button type="button" variant="link" size="sm" class="px-0 underline pointer-coarse:min-h-11" :disabled="disabled || pending" @click="changeMode">
          {{ creatingAccount ? "Sign in" : "Create an account" }}
        </Button>
      </div>
    </FieldGroup>
  </form>
  <form v-else aria-label="Verify email code" @submit.prevent="verifyCode">
    <FieldGroup class="gap-5">
      <p id="clerk-code-destination" class="wrap-anywhere text-sm text-muted-foreground">We sent a code to <strong class="font-medium text-foreground">{{ email.trim() }}</strong>.</p>
      <Field class="gap-2" :data-invalid="Boolean(error)" :data-disabled="disabled || pending">
        <FieldLabel for="clerk-email-code">Verification code</FieldLabel>
        <Input
          id="clerk-email-code"
          v-model="code"
          type="text"
          inputmode="numeric"
          autocomplete="one-time-code"
          maxlength="6"
          required
          class="h-11 lg:h-12"
          :disabled="disabled || pending"
          :aria-invalid="Boolean(error)"
          :aria-describedby="error ? 'clerk-code-destination clerk-code-error' : 'clerk-code-destination'"
        />
        <FieldError v-if="error" id="clerk-code-error" :errors="[error]" />
      </Field>
      <Button type="submit" class="h-11 w-full lg:h-12" :disabled="disabled || pending || !/^\d{6}$/.test(code.trim())">
        <Spinner v-if="pending" data-icon="inline-start" aria-hidden="true" />
        Verify code
      </Button>
      <div class="flex flex-wrap gap-x-4">
        <Button type="button" variant="link" size="sm" class="px-0 underline pointer-coarse:min-h-11" :disabled="disabled || pending" @click="sendCode">Send a new code</Button>
        <Button type="button" variant="link" size="sm" class="px-0 underline pointer-coarse:min-h-11" :disabled="disabled || pending" @click="changeEmail">Change email</Button>
      </div>
    </FieldGroup>
  </form>
</template>
