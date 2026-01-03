import { FC, useState } from 'react';
import type { ItemDetail } from '../types';
import ReactMarkdown from 'react-markdown';
import clsx from 'clsx';

interface Props {
  item: ItemDetail | null;
  loading?: boolean;
}

const DetailPanel: FC<Props> = ({ item, loading }) => {
  const [activeTab, setActiveTab] = useState<'zh' | 'en'>('zh');
  const [imagePreview, setImagePreview] = useState<string | null>(null);

  if (loading) {
    return (
      <div className="card h-full p-6 lg:p-10 flex flex-col">
        <div className="space-y-6 animate-pulse">
          <div className="h-8 w-3/4 bg-zinc-800 rounded-lg" />
          <div className="flex gap-3">
            <div className="h-6 w-24 bg-zinc-800 rounded-md" />
            <div className="h-6 w-32 bg-zinc-800 rounded-md" />
          </div>
          <div className="h-px bg-zinc-800 w-full my-6" />
          <div className="space-y-4">
            <div className="h-4 w-full bg-zinc-800 rounded" />
            <div className="h-4 w-5/6 bg-zinc-800 rounded" />
            <div className="h-4 w-4/5 bg-zinc-800 rounded" />
            <div className="h-4 w-2/3 bg-zinc-800 rounded" />
          </div>
        </div>
      </div>
    );
  }

  if (!item) {
    return (
      <div className="card h-full flex flex-col items-center justify-center p-8 text-center bg-zinc-900/30 border-dashed border-zinc-800">
        <div className="w-20 h-20 mb-6 bg-zinc-900 rounded-2xl flex items-center justify-center shadow-inner">
          <svg className="w-10 h-10 text-zinc-700" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M19 20H5a2 2 0 01-2-2V6a2 2 0 012-2h10a2 2 0 012 2v1m2 13a2 2 0 01-2-2V7m2 13a2 2 0 002-2V9a2 2 0 00-2-2h-2m-4-3H9M7 16h6M7 8h6v4H7V8z" />
          </svg>
        </div>
        <h3 className="text-xl font-semibold text-content-primary mb-2">选择文章</h3>
        <p className="text-content-secondary max-w-xs mx-auto">从左侧列表选择一篇文章查看详细内容和翻译</p>
      </div>
    );
  }

  const hasZh = item.has_translation && item.markdown_zh;
  const markdown = activeTab === 'zh' && hasZh ? item.markdown_zh : item.markdown;

  return (
    <div className="card h-full flex flex-col bg-bg-card animate-enter">
      {/* 头部固定区域 */}
      <div className="flex-shrink-0 p-6 lg:p-8 border-b border-border bg-zinc-900/50 backdrop-blur-sm">
        <div className="flex items-start justify-between gap-6 mb-4">
          <h2 className="text-2xl font-bold text-content-primary leading-tight">
            {item.title || item.url}
          </h2>
          
          {/* Actions */}
          <div className="flex items-center gap-2 flex-shrink-0">
             <a
              href={item.url}
              target="_blank"
              rel="noreferrer"
              className="btn-secondary text-xs py-2 px-3"
              title="Open Original"
            >
              <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M10 6H6a2 2 0 00-2 2v10a2 2 0 002 2h10a2 2 0 002-2v-4M14 4h6m0 0v6m0-6L10 14" />
              </svg>
            </a>
          </div>
        </div>

        <div className="flex items-center justify-between flex-wrap gap-4">
          <div className="flex items-center gap-3">
             <span className="tag bg-zinc-800 text-content-secondary border border-zinc-700">
              {item.source}
            </span>
             <span className="text-sm text-content-tertiary font-mono">
              {new Date(item.crawled_at || item.discovered_at).toLocaleString()}
            </span>
          </div>

          {/* Tab Switcher */}
          {hasZh && (
            <div className="flex bg-zinc-950 rounded-lg p-1 border border-zinc-800">
              <button
                onClick={() => setActiveTab('zh')}
                className={clsx(
                  'px-4 py-1.5 rounded-md text-sm font-medium transition-all duration-200',
                  activeTab === 'zh'
                    ? 'bg-zinc-800 text-content-primary shadow-sm'
                    : 'text-content-secondary hover:text-content-primary'
                )}
              >
                中文
              </button>
              <button
                onClick={() => setActiveTab('en')}
                className={clsx(
                  'px-4 py-1.5 rounded-md text-sm font-medium transition-all duration-200',
                  activeTab === 'en'
                    ? 'bg-zinc-800 text-content-primary shadow-sm'
                    : 'text-content-secondary hover:text-content-primary'
                )}
              >
                English
              </button>
            </div>
          )}
        </div>
      </div>

      {/* 可滚动内容区域 */}
      <div className="flex-1 overflow-y-auto custom-scrollbar">

        {/* Content */}
        <div className="p-6 lg:p-10 max-w-4xl">
          {markdown ? (
            <div className="markdown-content">
              <ReactMarkdown>{markdown}</ReactMarkdown>
            </div>
          ) : (
            <div className="py-20 text-center text-content-tertiary">
              <p>暂无内容</p>
            </div>
          )}
        </div>
      </div>

      {/* Image Preview Modal */}
      {imagePreview && (
        <div 
          className="fixed inset-0 z-[100] flex items-center justify-center bg-black/90 backdrop-blur-md animate-enter p-4"
          onClick={() => setImagePreview(null)}
        >
          <button
            onClick={() => setImagePreview(null)}
            className="absolute top-6 right-6 p-2 text-zinc-400 hover:text-white bg-zinc-800 rounded-full transition-colors"
          >
            <svg className="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
            </svg>
          </button>
          <img
            src={imagePreview}
            alt="Preview"
            className="max-w-full max-h-full object-contain rounded-lg shadow-2xl"
            onClick={(e) => e.stopPropagation()}
          />
        </div>
      )}
    </div>
  );
};

export default DetailPanel;
