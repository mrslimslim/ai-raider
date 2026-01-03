export interface Source {
  id: string;
  name: string;
  enabled_by_default: boolean;
}

export interface ItemSummary {
  id: string;
  source: string;
  title: string;
  url: string;
  discovered_at: string | null;
  crawled_at: string | null;
  has_translation: boolean;
}

export interface ItemDetail extends ItemSummary {
  markdown: string | null;
  markdown_zh: string | null;
  images: string[];
}

export interface JobStatus {
  job_id: string;
  status: 'queued' | 'running' | 'completed' | 'failed';
  created_at: string;
  started_at: string | null;
  finished_at: string | null;
  total: number;
  done: number;
  created: number;
  skipped: number;
  failed: number;
  translated: number;
  stage: string | null;
  current_source: string | null;
  current_title: string | null;
  current_url: string | null;
  last_error: string | null;
}

export interface CrawlRequest {
  sources: string[];
  limit_per_source: number;
  translate: boolean;
  force: boolean;
}


