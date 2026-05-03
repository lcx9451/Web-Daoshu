import { create } from 'zustand';
import { persist } from 'zustand/middleware';

interface SettingState {
  theme: 'light' | 'dark' | 'auto';
  defaultMode: 'fast' | 'deep' | 'expert';
  defaultModel: string;
  showReasoning: boolean;
  showMCPCalls: boolean;

  setTheme: (theme: 'light' | 'dark' | 'auto') => void;
  setDefaultMode: (mode: 'fast' | 'deep' | 'expert') => void;
  setDefaultModel: (model: string) => void;
  setShowReasoning: (show: boolean) => void;
  setShowMCPCalls: (show: boolean) => void;
}

export const useSettingStore = create<SettingState>()(
  persist(
    (set) => ({
      theme: 'auto',
      defaultMode: 'fast',
      defaultModel: 'qwen-max',
      showReasoning: true,
      showMCPCalls: true,

      setTheme: (theme) => set({ theme }),
      setDefaultMode: (mode) => set({ defaultMode: mode }),
      setDefaultModel: (model) => set({ defaultModel: model }),
      setShowReasoning: (show) => set({ showReasoning: show }),
      setShowMCPCalls: (show) => set({ showMCPCalls: show }),
    }),
    {
      name: 'setting-storage',
    }
  )
);
