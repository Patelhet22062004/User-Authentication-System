"use client";

import { create } from "zustand";

import { apiFetch } from "@/lib/api";
import type { AuthResponse, MessageResponse, User } from "@/lib/types";

interface AuthState {
  user: User | null;
  isLoading: boolean;
  isInitialized: boolean;
  initSession: () => Promise<void>;
  login: (email: string, password: string) => Promise<void>;
  register: (name: string, email: string, password: string) => Promise<void>;
  logout: () => Promise<void>;
}

export const useAuthStore = create<AuthState>((set, get) => ({
  user: null,
  isLoading: false,
  isInitialized: false,

  initSession: async () => {
    if (get().isInitialized || get().isLoading) {
      return;
    }
    set({ isLoading: true });
    try {
      const user = await apiFetch<User>("/api/auth/me");
      set({ user, isLoading: false, isInitialized: true });
    } catch {
      set({ user: null, isLoading: false, isInitialized: true });
    }
  },

  login: async (email: string, password: string) => {
    set({ isLoading: true });
    try {
      const data = await apiFetch<AuthResponse>("/api/auth/login", {
        method: "POST",
        body: JSON.stringify({ email, password }),
      });
      set({ user: data.user, isLoading: false, isInitialized: true });
    } catch (err) {
      set({ isLoading: false });
      throw err;
    }
  },

  register: async (name: string, email: string, password: string) => {
    set({ isLoading: true });
    try {
      await apiFetch<User>("/api/auth/register", {
        method: "POST",
        body: JSON.stringify({ name, email, password }),
      });
      set({ isLoading: false });
    } catch (err) {
      set({ isLoading: false });
      throw err;
    }
  },

  logout: async () => {
    await apiFetch<MessageResponse>("/api/auth/logout", { method: "POST" });
    set({ user: null, isInitialized: true });
  },
}));
