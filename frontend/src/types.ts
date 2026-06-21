/** 图书记录 */
export interface Book {
  book_id: string;
  title: string;
  author: string;
  isbn: string;
  publisher: string;
  category: string;
  volume: string;
  file_name: string;
  file_path: string;
  file_size: string;
  format: string;
  tags: string;
  status: string;
  added_at: string;
}

/** 图片记录 */
export interface Image {
  image_id: string;
  file_name: string;
  file_path: string;
  file_size: string;
  width: number;
  height: number;
  camera: string;
  taken_at: string;
  gps: string;
  md5: string;
  phash: string;
  tags: string;
  added_at: string;
  /** 缩略图 URL（动态生成） */
  thumb_url?: string;
}

/** 电影记录 */
export interface Movie {
  movie_id: string;
  file_name: string;
  movie_name: string;
  actor: string;
  release_year: string;
  rating: number;
  file_size: string;
  file_path: string;
  status: string;
  tags: string;
  downloaded_at: string;
  cover_url?: string;
}

/** 资源类型 */
export type ResourceType = 'books' | 'images' | 'movies';

/** 分页响应 */
export interface PaginatedResponse<T> {
  records: T[];
  total: number;
  page: number;
  per_page: number;
}

/** 导入结果 */
export interface ImportResult {
  file_path: string;
  file_name: string;
  title: string;
  author: string;
  status: string;
}

/** 解析结果 */
export interface ParseResult {
  title: string;
  author: string;
  volume: string;
  isbn: string;
  original: string;
  cleaned: string;
  clean_title: string;
  confidence: number;
}

/** 标签 */
export interface TagItem {
  name: string;
  count: number;
}

/** 标签分组 */
export interface TagsResponse {
  predefined: TagItem[];
  custom: TagItem[];
  total_tags: number;
}

/** 概览统计 */
export interface OverviewStats {
  books: { total: number; file_types: Record<string, number> };
  images: { total: number; file_types: Record<string, number> };
  movies: { total: number; file_types: Record<string, number> };
}
