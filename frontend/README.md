# Vue 3 + TypeScript + Vite

This template should help get you started developing with Vue 3 and TypeScript in Vite. The template uses Vue 3 `<script setup>` SFCs, check out the [script setup docs](https://v3.vuejs.org/api/sfc-script-setup.html#sfc-script-setup) to learn more.

Learn more about the recommended Project Setup and IDE Support in the [Vue Docs TypeScript Guide](https://vuejs.org/guide/typescript/overview.html#project-setup).

## Layouts and routes

- `/`, `/documents`, and `/conversations` share `MainLayout.vue`. The workspace sidebar stays mounted while the page changes.
- `/auth/login` and `/auth/register` use `AuthLayout.vue`. These pages are placeholders for the account flows.

For production hosting, serve `dist/index.html` for frontend routes that do not match a static file so direct links and reloads work.

## Shared state

Pinia is registered in `src/main.ts`. Put shared feature state in a `defineStore()` module under `src/stores/` when a feature needs it. Route state belongs to Vue Router. The sidebar keeps its own layout state.

## Backend URL

Copy `.env.example` to `.env` and set `VITE_API_BASE_URL` to the backend API base, including `/api/v1`. Vue code can read it through `import.meta.env.VITE_API_BASE_URL`. Restart Vite after a local change, or rebuild when changing the URL for deployment.
