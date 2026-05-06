export interface Project {
  id: string;
  name: string;
  description?: string;
  created_at: string;
  updated_at: string;
  document_count: number;
  total_size_bytes: number;
}

export interface TocEntry {
  title: string;
  level: number;
  page: number;
  section_order?: number;
}

export interface Document {
  id: string;
  project_id: string;
  filename: string;
  file_type: string;
  file_size: number;
  page_count?: number;
  status: string;
  language?: string;
  toc_json?: TocEntry[];
  created_at: string;
  updated_at: string;
  section_count: number;
}

export interface DocumentSection {
  id: string;
  document_id: string;
  section_order: number;
  page_number?: number;
  section_type: string;
  content_original?: string;
  content_translated?: string;
  latex?: string;
  metadata_json?: Record<string, unknown>;
  created_at: string;
}

export interface Task {
  id: string;
  project_id?: string;
  task_type: string;
  status: string;
  progress_percent: number;
  current_step?: number;
  total_steps?: number;
  estimated_completion?: string;
  result_json?: Record<string, unknown>;
  error_message?: string;
  created_at: string;
  started_at?: string;
  completed_at?: string;
}

export interface CrawlJob {
  id: string;
  task_id: string;
  url?: string;
  status: string;
  pages_crawled: number;
  pages_total?: number;
  content_extracted?: string;
  document_id?: string;
  error_message?: string;
  created_at: string;
  updated_at: string;
}

export interface LLMConfig {
  id: string;
  name: string;
  provider_type: string;
  base_url: string;
  api_key?: string;
  model_name: string;
  rank: string;
  is_active: boolean;
  is_default: boolean;
  created_at: string;
  updated_at: string;
}

export interface Highlight {
  id: string;
  document_id: string;
  section_id?: string;
  selected_text: string;
  position_json?: Record<string, unknown>;
  action_type: string;
  agent_results_json?: Record<string, unknown>;
  created_at: string;
}

export interface PaginatedResponse<T> {
  items: T[];
  total: number;
  page: number;
  page_size: number;
}

export interface StorageSummary {
  total_bytes: number;
  total_human: string;
  by_type: Record<string, number>;
  by_project: Array<Record<string, unknown>>;
  orphaned_bytes: number;
}

export interface WorkerNode {
  id: string;
  name: string;
  queue_name: string;
  concurrency: number;
  is_active: boolean;
  last_seen_at?: string;
  created_at: string;
  updated_at: string;
}
