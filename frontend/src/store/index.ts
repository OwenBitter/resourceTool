import { create } from 'zustand';
import type { ResourceType } from '../types';

interface AppStore {
  currentResource: ResourceType;
  sidebarCollapsed: boolean;
  setCurrentResource: (type: ResourceType) => void;
  toggleSidebar: () => void;
}

export const useAppStore = create<AppStore>((set) => ({
  currentResource: 'books',
  sidebarCollapsed: false,
  setCurrentResource: (type) => set({ currentResource: type }),
  toggleSidebar: () => set((s) => ({ sidebarCollapsed: !s.sidebarCollapsed })),
}));
