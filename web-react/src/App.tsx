import { useState, useEffect, useCallback } from 'react';
import Header from './components/Header';
import SourceSelector from './components/SourceSelector';
import CrawlOptions from './components/CrawlOptions';
import JobStatus from './components/JobStatus';
import ItemList from './components/ItemList';
import DetailPanel from './components/DetailPanel';
import SearchBar from './components/SearchBar';
import { useSources, useItems, useItemDetail, useCrawlJob } from './hooks/useApi';

function App() {
  // 来源选择
  const { sources, loading: sourcesLoading } = useSources();
  const [selectedSources, setSelectedSources] = useState<Set<string>>(new Set());

  // 初始化默认选中的来源
  useEffect(() => {
    if (sources.length > 0 && selectedSources.size === 0) {
      const defaults = sources.filter((s) => s.enabled_by_default).map((s) => s.id);
      setSelectedSources(new Set(defaults));
    }
  }, [sources, selectedSources.size]);

  // 抓取选项
  const [limit, setLimit] = useState(5);
  const [translate, setTranslate] = useState(true);
  const [force, setForce] = useState(false);

  // 搜索和列表
  const [searchQuery, setSearchQuery] = useState('');
  const { items, loading: itemsLoading, refresh: refreshItems } = useItems(searchQuery);
  
  // 详情
  const [selectedItemId, setSelectedItemId] = useState<string | null>(null);
  const { item: selectedItem, loading: detailLoading } = useItemDetail(selectedItemId);

  // 抓取任务
  const { job, log, loading: crawlLoading, error: crawlError, startCrawl, reset: resetJob, isActive: jobActive } = useCrawlJob();

  const handleStartCrawl = useCallback(async () => {
    if (selectedSources.size === 0) return;
    
    await startCrawl({
      sources: Array.from(selectedSources),
      limit_per_source: limit,
      translate,
      force,
    });
  }, [selectedSources, limit, translate, force, startCrawl]);

  // 任务完成后刷新列表
  useEffect(() => {
    if (job?.status === 'completed' || job?.status === 'failed') {
      refreshItems();
    }
  }, [job?.status, refreshItems]);

  return (
    <div className="min-h-screen bg-bg-main text-content-primary selection:bg-primary/30 selection:text-white">
      <Header />

      <main className="max-w-[1600px] mx-auto px-4 sm:px-6 lg:px-8 py-6 space-y-6">
        
        {/* Compact Control Panel */}
        <section className="card p-4">
          <div className="flex flex-col xl:flex-row gap-6 xl:items-start">
            {/* Left: Sources (Flexible) */}
            <div className="flex-1 min-w-0">
              <SourceSelector
                sources={sources}
                selected={selectedSources}
                onChange={setSelectedSources}
                loading={sourcesLoading}
              />
            </div>

            {/* Divider (Desktop) */}
            <div className="hidden xl:block w-px self-stretch bg-border" />
            <div className="xl:hidden h-px w-full bg-border" />

            {/* Right: Options & Action (Fixed) */}
            <div className="flex flex-col sm:flex-row xl:flex-col gap-4 shrink-0">
              <CrawlOptions
                limit={limit}
                translate={translate}
                force={force}
                onLimitChange={setLimit}
                onTranslateChange={setTranslate}
                onForceChange={setForce}
              />

              <button
                onClick={handleStartCrawl}
                disabled={selectedSources.size === 0 || crawlLoading || jobActive}
                className="btn btn-primary w-full py-2 shadow-lg shadow-blue-500/20"
              >
                {(crawlLoading || jobActive) ? (
                  <>
                    <svg className="w-4 h-4 animate-spin" fill="none" viewBox="0 0 24 24">
                      <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
                      <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z" />
                    </svg>
                    <span>Running...</span>
                  </>
                ) : (
                  <>
                    <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M13 10V3L4 14h7v7l9-11h-7z" />
                    </svg>
                    <span>Start Crawl</span>
                  </>
                )}
              </button>
            </div>
          </div>

          {/* Job Status Overlay / Expandable */}
          {(job || crawlError) && (
            <div className="mt-6 pt-6 border-t border-border animate-slide-up">
              <JobStatus
                job={job}
                log={log}
                error={crawlError}
                onClose={job?.status !== 'running' && job?.status !== 'queued' ? resetJob : undefined}
              />
            </div>
          )}
        </section>

        {/* Main Content */}
        <section className="grid grid-cols-1 lg:grid-cols-12 gap-6 h-[calc(100vh-220px)] min-h-[500px]">
          {/* Left: List (4/12 columns) */}
          <div className="lg:col-span-4 flex flex-col gap-4 h-full overflow-hidden">
            {/* Search */}
            <div className="card p-3 shrink-0">
              <SearchBar
                value={searchQuery}
                onChange={setSearchQuery}
                onSearch={refreshItems}
              />
              <div className="mt-2 flex items-center justify-between px-1">
                <span className="text-[10px] font-medium text-content-tertiary uppercase tracking-wider">
                  Knowledge Base
                </span>
                <span className="text-[10px] font-mono text-content-secondary bg-bg-main px-1.5 py-0.5 rounded border border-border">
                  {items.length} items
                </span>
              </div>
            </div>

            {/* List */}
            <div className="card flex-1 overflow-hidden flex flex-col min-h-0">
              <div className="flex-1 overflow-y-auto p-2 scroll-smooth">
                <ItemList
                  items={items}
                  selectedId={selectedItemId}
                  onSelect={setSelectedItemId}
                  loading={itemsLoading}
                />
              </div>
            </div>
          </div>

          {/* Right: Detail (8/12 columns) */}
          <div className="lg:col-span-8 h-full min-h-0">
            <DetailPanel item={selectedItem} loading={detailLoading} />
          </div>
        </section>
      </main>

      {/* Footer */}
      <footer className="max-w-7xl mx-auto px-6 py-6 text-center">
        <p className="text-[10px] text-zinc-600 font-medium">
          AI Raider · Edge AI Knowledge Finder
        </p>
      </footer>
    </div>
  );
}

export default App;
