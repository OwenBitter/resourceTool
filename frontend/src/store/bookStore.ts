import { message } from 'antd';
import { create } from 'zustand';
import type { Book, ImportResult, ParseResult } from '../types';
import { fetchBooks, importBooks, deleteBook } from '../api';

interface BookStore {
  books: Book[];
  total: number;
  page: number;
  per_page: number;
  loading: boolean;
  search: string;
  category: string;
  selectedIds: string[];

  loadBooks: (params?: { page?: number; search?: string; category?: string; per_page?: number; sort_by?: string }) => Promise<void>;
  setSearch: (search: string) => void;
  setCategory: (category: string) => void;
  importFiles: (paths: string[]) => Promise<ImportResult[]>;
  removeBook: (id: string) => Promise<void>;
  toggleSelect: (id: string) => void;
  selectAll: (ids: string[]) => void;
  clearSelection: () => void;
}

export const useBookStore = create<BookStore>((set, get) => ({
  books: [],
  total: 0,
  page: 1,
  per_page: 50,
  loading: false,
  search: '',
  category: '',
  selectedIds: [],

  loadBooks: async (params) => {
    set({ loading: true });
    try {
      const { search, category } = get();
      const res = await fetchBooks({
        page: params?.page || 1,
        search: params?.search ?? search,
        category: (params?.category ?? category) || undefined,
        sort_by: params?.sort_by || 'category',
        per_page: params?.per_page ?? 5000,
      });
      set({ books: res.records, total: res.total, page: res.page, loading: false });
    } catch {
      set({ loading: false });
      message.error('加载图书数据失败');
    }
  },

  setSearch: (search) => set({ search }),
  setCategory: (category) => set({ category }),

  importFiles: async (paths) => {
    const results = await importBooks(paths);
    await get().loadBooks();
    return results;
  },

  removeBook: async (id) => {
    await deleteBook(id);
    await get().loadBooks();
  },

  toggleSelect: (id) => {
    const { selectedIds } = get();
    set({
      selectedIds: selectedIds.includes(id)
        ? selectedIds.filter((i) => i !== id)
        : [...selectedIds, id],
    });
  },

  selectAll: (ids) => set({ selectedIds: ids }),
  clearSelection: () => set({ selectedIds: [] }),
}));
