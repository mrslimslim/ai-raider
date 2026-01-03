import type { Source, ItemSummary, ItemDetail, JobStatus, CrawlRequest } from '../types';

async function request<T>(path: string, options: RequestInit = {}): Promise<T> {
  const res = await fetch(path, {
    headers: { 'Content-Type': 'application/json' },
    ...options,
  });
  if (!res.ok) {
    const text = await res.text();
    throw new Error(`${res.status} ${res.statusText}: ${text}`);
  }
  return res.json();
}

async function requestText(path: string): Promise<string> {
  const res = await fetch(path);
  if (!res.ok) {
    const text = await res.text();
    throw new Error(`${res.status} ${res.statusText}: ${text}`);
  }
  return res.text();
}

export const api = {
  async getSources(): Promise<Source[]> {
    const data = await request<{ sources: Source[] }>('/api/sources');
    return data.sources;
  },

  async getItems(q?: string): Promise<ItemSummary[]> {
    const params = q ? `?q=${encodeURIComponent(q)}` : '';
    const data = await request<{ items: ItemSummary[] }>(`/api/items${params}`);
    return data.items;
  },

  async getItem(id: string): Promise<ItemDetail> {
    return request<ItemDetail>(`/api/items/${encodeURIComponent(id)}`);
  },

  async startCrawl(req: CrawlRequest): Promise<{ job_id: string }> {
    return request<{ job_id: string }>('/api/crawl', {
      method: 'POST',
      body: JSON.stringify(req),
    });
  },

  async getJob(jobId: string): Promise<JobStatus> {
    return request<JobStatus>(`/api/jobs/${encodeURIComponent(jobId)}`);
  },

  async getJobLog(jobId: string, tail = 200): Promise<string> {
    return requestText(`/api/jobs/${encodeURIComponent(jobId)}/log?tail=${tail}`);
  },
};


