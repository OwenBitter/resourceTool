import axios from 'axios';
import type { Book, PaginatedResponse, ParseResult, ImportResult, TagsResponse, OverviewStats, Image, Movie } from './types';

const http = axios.create({
  baseURL: '/api',
  timeout: 30000,
  paramsSerializer: {
    indexes: null,
  },
});

// ── Books ───────────────────────────────────────────────────────────────

export async function fetchBooks(params?: {
  page?: number;
  per_page?: number;
  search?: string;
  tags?: string[];
  status?: string;
  sort_by?: string;
  sort_order?: string;
}): Promise<PaginatedResponse<Book>> {
  const res = await http.get('/books', { params });
  return res.data;
}

export async function fetchBook(id: string): Promise<Book> {
  const res = await http.get(`/books/${id}`);
  return res.data;
}

export async function updateBook(id: string, data: Partial<Book>): Promise<void> {
  await http.patch(`/books/${id}`, data);
}

export async function deleteBook(id: string): Promise<void> {
  await http.delete(`/books/${id}`);
}

export async function importBooks(filePaths: string[]): Promise<ImportResult[]> {
  const res = await http.post('/books/import', { file_paths: filePaths });
  return res.data.results;
}

export async function parseFilename(filename: string): Promise<ParseResult> {
  const res = await http.post('/books/parse', { filename });
  return res.data;
}

export async function scanDirectories(dirs: string[]): Promise<{
  found: number;
  books: any[];
  duplicates_count: number;
  duplicates: any[][];
}> {
  const res = await http.post('/books/scan', { search_dirs: dirs });
  return res.data;
}

// ── Movies ─────────────────────────────────────────────────────────────

export async function fetchMovies(params?: {
  page?: number;
  per_page?: number;
  search?: string;
  tags?: string[];
  actor?: string;
  rating_min?: number;
  rating_max?: number;
  status?: string;
  size_min?: number;
  size_max?: number;
  date_from?: string;
  date_to?: string;
  sort_by?: string;
  sort_order?: string;
}): Promise<PaginatedResponse<Movie>> {
  const res = await http.get('/movies', { params });
  return res.data;
}

export async function fetchMovie(id: string): Promise<Movie> {
  const res = await http.get(`/movies/${id}`);
  return res.data;
}

export async function updateMovie(id: string, data: Partial<Movie>): Promise<void> {
  await http.patch(`/movies/${id}`, data);
}

export async function fetchMovieStats(): Promise<{
  total: number;
  rated: number;
  unrated: number;
  status: Record<string, number>;
  top_tags: Record<string, number>;
  year_distribution: Record<string, number>;
}> {
  const res = await http.get('/movies/stats');
  return res.data;
}

export interface ActorItem {
  name: string;
  count: number;
}

export async function fetchActors(): Promise<ActorItem[]> {
  const res = await http.get('/movies/actors');
  return res.data;
}

export async function fetchActressDetail(name: string): Promise<{
  name: string;
  total: number;
  rated: number;
  avg_rating: number;
  total_size: string;
  rating_distribution: Record<number, number>;
  top_tags: Record<string, number>;
  movies: Movie[];
}> {
  const res = await http.get(`/movies/actress/${encodeURIComponent(name)}`);
  return res.data;
}

export async function playMovie(id: string): Promise<void> {
  await http.post(`/movies/${id}/play`);
}

export async function openMovieFolder(id: string): Promise<void> {
  await http.post(`/movies/${id}/open-folder`);
}

export async function validateMoviePaths(): Promise<{
  total: number;
  valid: number;
  missing_count: number;
  missing: Array<{ movie_id: string; file_name: string; file_path: string; movie_name: string }>;
}> {
  const res = await http.post('/movies/validate-paths');
  return res.data;
}

export async function repairMoviePath(movieId: string): Promise<{ success: boolean; file_path?: string }> {
  const res = await http.post('/movies/repair-path', { movie_id: movieId });
  return res.data;
}

export async function fetchQuickRateMovie(): Promise<Movie> {
  const res = await http.get('/movies/quick-rate');
  return res.data;
}

export async function exportMoviesCSV(params?: Record<string, any>): Promise<Blob> {
  const res = await http.get('/movies/export', { params, responseType: 'blob' });
  return res.data;
}

export async function scanMetadata(resource: string = 'movies'): Promise<{
  task_id: string;
  resource: string;
}> {
  const res = await http.post('/metadata/scan', { resource });
  return res.data;
}

export async function getMetadataStatus(taskId: string): Promise<{
  running: boolean;
  total: number;
  done: number;
  current: string;
}> {
  const res = await http.get('/metadata/status', { params: { task_id: taskId } });
  return res.data;
}

// ── Batch Operations ──────────────────────────────────────────────────

export async function batchTag(params: {
  resource: string;
  ids: string[];
  add_tags?: string[];
  remove_tags?: string[];
}): Promise<{ success: boolean; updated: number }> {
  const res = await http.post('/batch/tags', params);
  return res.data;
}

export async function batchDelete(resource: string, ids: string[]): Promise<{ success: boolean; deleted: number }> {
  const res = await http.post('/batch/delete', { resource, ids });
  return res.data;
}

export async function batchStatus(resource: string, ids: string[], status: string): Promise<{ success: boolean; updated: number }> {
  const res = await http.post('/batch/status', { resource, ids, status });
  return res.data;
}

// ── Cross-type Search ─────────────────────────────────────────────────

export interface SearchResult {
  type: 'book' | 'image' | 'movie';
  id: string;
  title: string;
  subtitle: string;
  tags: string;
  rating?: number;
}

export async function searchAll(q: string, limit?: number): Promise<{
  books: SearchResult[];
  images: SearchResult[];
  movies: SearchResult[];
  total: number;
}> {
  const res = await http.get('/search', { params: { q, limit } });
  return res.data;
}

// ── Tags ───────────────────────────────────────────────────────────────

export async function fetchTags(resource?: string): Promise<TagsResponse> {
  const res = await http.get('/tags', { params: { resource } });
  return res.data;
}

export interface TagUsageItem {
  name: string;
  count: number;
  per_resource: Record<string, number>;
}

export interface TagsUsageResponse {
  predefined: TagUsageItem[];
  custom: TagUsageItem[];
  total_tags: number;
  by_resource: Record<string, number>;
}

export async function fetchTagsUsage(): Promise<TagsUsageResponse> {
  const res = await http.get('/tags/usage');
  return res.data;
}

export async function addPredefinedTag(tag: string): Promise<{ success: boolean; tag: string; tags: string[] }> {
  const res = await http.post('/tags/predefined', { tag });
  return res.data;
}

export async function removePredefinedTag(tag: string): Promise<{ success: boolean; tag: string; tags: string[] }> {
  const res = await http.delete('/tags/predefined', { params: { tag } });
  return res.data;
}

export async function renamePredefinedTag(oldName: string, newName: string): Promise<{
  success: boolean; old: string; new: string; updated_records: number;
}> {
  const res = await http.put(`/tags/predefined/${encodeURIComponent(oldName)}`, { new_name: newName });
  return res.data;
}

export async function deletePredefinedTagRecords(tag: string, cleanRecords: boolean = true): Promise<{
  success: boolean; removed: string; cleaned_records: number;
}> {
  const res = await http.delete(`/tags/predefined/${encodeURIComponent(tag)}`, {
    data: { clean_records: cleanRecords },
  });
  return res.data;
}

// ── Backup Management ─────────────────────────────────────────────────

export interface BackupItem {
  name: string;
  size: string;
  mtime: number;
  mtime_str: string;
  resource: string;
}

export async function fetchBackups(resource: string = 'books'): Promise<{
  backups: BackupItem[];
  dir: string;
  resource: string;
}> {
  const res = await http.get('/backups', { params: { resource } });
  return res.data;
}

export async function createBackup(resource: string = 'books'): Promise<{
  success: boolean;
  path?: string;
  resource: string;
}> {
  const res = await http.post('/backups/create', { resource });
  return res.data;
}

export async function restoreBackup(filename: string, resource: string = 'books'): Promise<{
  success: boolean;
  restored?: string;
  resource: string;
}> {
  const res = await http.post(`/backups/restore/${encodeURIComponent(filename)}`, null, {
    params: { resource },
  });
  return res.data;
}

export async function deleteBackup(filename: string): Promise<{
  success: boolean;
  deleted?: string;
}> {
  const res = await http.delete(`/backups/${encodeURIComponent(filename)}`);
  return res.data;
}

// ── Stats ──────────────────────────────────────────────────────────────

export async function fetchOverview(): Promise<OverviewStats> {
  const res = await http.get('/stats/overview');
  return res.data;
}

// ── Files ──────────────────────────────────────────────────────────────

export async function browseDirectory(path: string): Promise<any[]> {
  const res = await http.post('/files/browse', { path });
  return res.data;
}

export async function openFile(path: string): Promise<void> {
  await http.post('/files/open', { path });
}

// ── Images ──────────────────────────────────────────────────────────────

export async function fetchImages(params?: {
  page?: number;
  per_page?: number;
  search?: string;
  tags?: string[];
  sort_by?: string;
  sort_order?: string;
}): Promise<PaginatedResponse<Image>> {
  const res = await http.get('/images', { params });
  return res.data;
}

export async function fetchImage(id: string): Promise<Image> {
  const res = await http.get(`/images/${id}`);
  return res.data;
}

export async function updateImage(id: string, data: Partial<Image>): Promise<void> {
  await http.patch(`/images/${id}`, data);
}

export async function deleteImage(id: string): Promise<void> {
  await http.delete(`/images/${id}`);
}

export async function importImages(filePaths: string[]): Promise<ImportResult[]> {
  const res = await http.post('/images/import', { file_paths: filePaths });
  return res.data.results;
}

export async function previewImportImages(filePaths: string[]): Promise<{
  results: any[];
  total: number;
}> {
  const res = await http.post('/images/preview', { file_paths: filePaths });
  return res.data;
}

export async function scanImageDirectories(dirs: string[]): Promise<{
  found: number;
  items: Array<{ file_path: string; file_name: string; size: number; already_imported: boolean }>;
}> {
  const res = await http.post('/images/scan', { search_dirs: dirs });
  return res.data;
}

export async function fetchImageDuplicates(threshold?: number): Promise<{
  exact: any[];
  similar: any[];
  exact_count: number;
  similar_count: number;
}> {
  const res = await http.get('/images/duplicates', { params: { threshold } });
  return res.data;
}
