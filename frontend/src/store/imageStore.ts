import { message } from 'antd';
import { create } from 'zustand';
import type { Image } from '../types';
import { fetchImages, deleteImage } from '../api';

interface ImageStore {
  images: Image[];
  total: number;
  page: number;
  per_page: number;
  loading: boolean;
  search: string;
  selectedIds: string[];
  loadImages: (params?: { page?: number }) => Promise<void>;
  setSearch: (search: string) => void;
  removeImage: (id: string) => Promise<void>;
  toggleSelect: (id: string) => void;
  selectAll: (ids: string[]) => void;
  clearSelection: () => void;
}

export const useImageStore = create<ImageStore>((set, get) => ({
  images: [],
  total: 0,
  page: 1,
  per_page: 50,
  loading: false,
  search: '',
  selectedIds: [],

  loadImages: async (params) => {
    set({ loading: true });
    try {
      const { search, per_page } = get();
      const page = params?.page ?? get().page;
      const res = await fetchImages({ page, per_page, search });
      set({
        images: res.records,
        total: res.total,
        page: res.page,
        per_page: res.per_page,
      });
    } catch {
      set({ loading: false });
      message.error('加载图片数据失败');
    }
  },

  setSearch: (search) => set({ search }),

  removeImage: async (id) => {
    await deleteImage(id);
    const { images, total } = get();
    set({
      images: images.filter((img) => img.image_id !== id),
      total: total - 1,
    });
  },

  toggleSelect: (id) => {
    const { selectedIds } = get();
    set({
      selectedIds: selectedIds.includes(id)
        ? selectedIds.filter((sid) => sid !== id)
        : [...selectedIds, id],
    });
  },

  selectAll: (ids) => set({ selectedIds: ids }),

  clearSelection: () => set({ selectedIds: [] }),
}));
