import { createRouter, createWebHistory } from "vue-router";
import MainLayout from "@/layouts/MainLayout.vue";

export const router = createRouter({
  history: createWebHistory(import.meta.env.BASE_URL),
  routes: [
    {
      path: "/",
      component: MainLayout,
      children: [
        { path: "", name: "overview", component: () => import("@/pages/index.vue") },
        { path: "documents", name: "documents", component: () => import("@/pages/DocumentsPage.vue") },
        { path: "conversations", name: "conversations", component: () => import("@/pages/ConversationsPage.vue") },
        { path: ":pathMatch(.*)*", name: "not-found", component: () => import("@/pages/NotFoundPage.vue") },
      ],
    },
    {
      path: "/auth",
      component: () => import("@/layouts/AuthLayout.vue"),
      children: [
        { path: "", redirect: { name: "login" } },
        {
          path: "login",
          name: "login",
          component: () => import("@/pages/AuthPage.vue"),
          props: { mode: "login" },
        },
        {
          path: "register",
          name: "register",
          component: () => import("@/pages/AuthPage.vue"),
          props: { mode: "register" },
        },
        {
          path: ":pathMatch(.*)*",
          name: "auth-not-found",
          component: () => import("@/pages/NotFoundPage.vue"),
          props: { auth: true },
        },
      ],
    },
  ],
  scrollBehavior(to, _from, savedPosition) {
    return savedPosition ?? (to.hash ? { el: to.hash } : { top: 0 });
  },
});
