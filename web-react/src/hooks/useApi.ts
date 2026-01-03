import { useState, useEffect, useCallback } from 'react';
import { api } from '../services/api';
import type { Source, ItemSummary, ItemDetail, JobStatus, CrawlRequest } from '../types';

export function useSources() {
  const [sources, setSources] = useState<Source[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api.getSources()
      .then(setSources)
      .catch((e) => setError(e.message))
      .finally(() => setLoading(false));
  }, []);

  return { sources, loading, error };
}

export function useItems(searchQuery: string) {
  const [items, setItems] = useState<ItemSummary[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const refresh = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await api.getItems(searchQuery || undefined);
      setItems(data);
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setLoading(false);
    }
  }, [searchQuery]);

  useEffect(() => {
    refresh();
  }, [refresh]);

  return { items, loading, error, refresh };
}

export function useItemDetail(id: string | null) {
  const [item, setItem] = useState<ItemDetail | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!id) {
      setItem(null);
      return;
    }
    setLoading(true);
    setError(null);
    api.getItem(id)
      .then(setItem)
      .catch((e) => setError(e.message))
      .finally(() => setLoading(false));
  }, [id]);

  return { item, loading, error };
}

export function useCrawlJob() {
  const [jobId, setJobId] = useState<string | null>(null);
  const [job, setJob] = useState<JobStatus | null>(null);
  const [log, setLog] = useState<string>('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const startCrawl = useCallback(async (req: CrawlRequest) => {
    setLoading(true);
    setError(null);
    setJob(null);
    setLog('');
    try {
      const { job_id } = await api.startCrawl(req);
      setJobId(job_id);
      return job_id;
    } catch (e) {
      setError((e as Error).message);
      return null;
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    if (!jobId) return;

    let cancelled = false;
    const poll = async () => {
      while (!cancelled) {
        try {
          const status = await api.getJob(jobId);
          if (cancelled) break;
          setJob(status);

          try {
            const logText = await api.getJobLog(jobId);
            if (!cancelled) setLog(logText);
          } catch {
            // ignore log errors
          }

          if (status.status === 'completed' || status.status === 'failed') {
            break;
          }
        } catch (e) {
          if (!cancelled) setError((e as Error).message);
          break;
        }
        await new Promise((r) => setTimeout(r, 1200));
      }
    };

    poll();
    return () => { cancelled = true; };
  }, [jobId]);

  const reset = useCallback(() => {
    setJobId(null);
    setJob(null);
    setLog('');
    setError(null);
  }, []);

  return { job, log, loading, error, startCrawl, reset, isActive: !!jobId };
}


