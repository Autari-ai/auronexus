import { create } from "zustand";

import { api } from "@/api/client";

type Status = { initialized: boolean; unlocked: boolean };

type SessionState = {
  status: Status | null;
  refresh: () => Promise<void>;
  initialize: (password: string) => Promise<void>;
  unlock: (password: string) => Promise<void>;
};

export const useSession = create<SessionState>((set) => ({
  status: null,
  async refresh() {
    const status = await api.get<Status>("/api/auth/status");
    set({ status });
  },
  async initialize(password: string) {
    await api.post("/api/auth/initialize", { password });
    const status = await api.get<Status>("/api/auth/status");
    set({ status });
  },
  async unlock(password: string) {
    await api.post("/api/auth/unlock", { password });
    const status = await api.get<Status>("/api/auth/status");
    set({ status });
  },
}));
