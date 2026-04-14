import axios from 'axios';
import type { Category, Subcategory, MediaItem, MediaUploadResponse, MediaFilterParams } from '../types';

const API_BASE_URL = '/api';

const api = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
});

// Category APIs
export const categoryApi = {
  getAll: async (): Promise<Category[]> => {
    const response = await api.get<Category[]>('/categories');
    return response.data;
  },

  getById: async (id: number): Promise<Category> => {
    const response = await api.get<Category>(`/categories/${id}`);
    return response.data;
  },

  create: async (data: { name: string; description?: string }): Promise<Category> => {
    const response = await api.post<Category>('/categories', data);
    return response.data;
  },

  update: async (id: number, data: { name?: string; description?: string }): Promise<Category> => {
    const response = await api.put<Category>(`/categories/${id}`, data);
    return response.data;
  },

  delete: async (id: number): Promise<void> => {
    await api.delete(`/categories/${id}`);
  },
};

// Subcategory APIs
export const subcategoryApi = {
  getAll: async (categoryId?: number): Promise<Subcategory[]> => {
    const params = categoryId ? { category_id: categoryId } : {};
    const response = await api.get<Subcategory[]>('/subcategories', { params });
    return response.data;
  },

  getById: async (id: number): Promise<Subcategory> => {
    const response = await api.get<Subcategory>(`/subcategories/${id}`);
    return response.data;
  },

  create: async (data: { name: string; category_id: number; description?: string }): Promise<Subcategory> => {
    const response = await api.post<Subcategory>('/subcategories', data);
    return response.data;
  },

  update: async (id: number, data: { name?: string; description?: string }): Promise<Subcategory> => {
    const response = await api.put<Subcategory>(`/subcategories/${id}`, data);
    return response.data;
  },

  delete: async (id: number): Promise<void> => {
    await api.delete(`/subcategories/${id}`);
  },
};

// Media APIs
export const mediaApi = {
  getAll: async (params: MediaFilterParams = {}): Promise<{ items: MediaItem[]; total: number }> => {
    const response = await api.get<MediaItem[]>('/media', { params });
    // The backend returns an array, we'll wrap it with total count
    return {
      items: response.data,
      total: response.data.length, // This is a simplification; in production you'd get actual total from backend
    };
  },

  getById: async (id: number): Promise<MediaItem> => {
    const response = await api.get<MediaItem>(`/media/${id}`);
    return response.data;
  },

  upload: async (formData: FormData): Promise<MediaUploadResponse> => {
    const response = await api.post<MediaUploadResponse>('/media/upload', formData, {
      headers: {
        'Content-Type': 'multipart/form-data',
      },
    });
    return response.data;
  },

  update: async (id: number, data: { model_name?: string; title?: string; description?: string; category_id?: number; subcategory_id?: number }): Promise<MediaItem> => {
    const response = await api.put<MediaItem>(`/media/${id}`, data);
    return response.data;
  },

  delete: async (id: number): Promise<void> => {
    await api.delete(`/media/${id}`);
  },
};
