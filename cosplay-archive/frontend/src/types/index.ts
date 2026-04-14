export interface Category {
  id: number;
  name: string;
  description?: string | null;
  created_at: string;
  subcategories?: Subcategory[];
}

export interface Subcategory {
  id: number;
  name: string;
  description?: string | null;
  category_id: number;
  created_at: string;
  category?: Category;
}

export enum MediaType {
  IMAGE = 'image',
  VIDEO = 'video'
}

export interface MediaItem {
  id: number;
  model_name: string;
  title?: string | null;
  description?: string | null;
  file_path: string;
  thumbnail_path?: string | null;
  media_type: MediaType;
  file_size?: number | null;
  duration?: number | null;
  category_id?: number | null;
  subcategory_id?: number | null;
  upload_date: string;
  created_at: string;
  updated_at: string;
  category?: Category | null;
  subcategory?: Subcategory | null;
  url?: string;
  thumbnail_url?: string | null;
}

export interface MediaUploadResponse extends MediaItem {
  url: string;
  thumbnail_url?: string | null;
}

export interface MediaFilterParams {
  model_name?: string;
  category_id?: number;
  subcategory_id?: number;
  media_type?: MediaType;
  page?: number;
  page_size?: number;
}

export interface PaginatedResponse<T> {
  items: T[];
  total: number;
  page: number;
  page_size: number;
}
