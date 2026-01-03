import { FC } from 'react';
import type { ItemSummary } from '../types';
import clsx from 'clsx';

interface Props {
  items: ItemSummary[];
  selectedId: string | null;
  onSelect: (id: string) => void;
  loading?: boolean;
}

const formatTime = (iso: string | null) => {
  if (!iso) return '';
  try {
    const date = new Date(iso);
    const now = new Date();
    const diff = now.getTime() - date.getTime();
    
    // Less than 24 hours
    if (diff < 86400000) {
      return date.toLocaleTimeString('zh-CN', { hour: '2-digit', minute: '2-digit' });
    }
    return date.toLocaleDateString('zh-CN', { month: 'short', day: 'numeric' });
  } catch {
    return iso;
  }
};

const getSourceColor = (source: string) => {
  if (source.includes('github')) return 'text-purple-400 bg-purple-500/10 border-purple-500/20';
  if (source.includes('hacker')) return 'text-emerald-400 bg-emerald-500/10 border-emerald-500/20';
  if (source.includes('anthropic')) return 'text-amber-400 bg-amber-500/10 border-amber-500/20';
  return 'text-zinc-400 bg-zinc-800 border-zinc-700';
};

const ItemList: FC<Props> = ({ items, selectedId, onSelect, loading }) => {
  if (loading) {
    return (
      <div className="space-y-2">
        {[1, 2, 3, 4, 5].map((i) => (
          <div
            key={i}
            className="h-20 w-full bg-zinc-900/50 rounded-xl animate-pulse"
            style={{ animationDelay: `${i * 80}ms` }}
          />
        ))}
      </div>
    );
  }

  if (items.length === 0) {
    return (
      <div className="flex flex-col items-center justify-center py-12 text-center text-content-tertiary">
        <svg className="w-12 h-12 mb-3 opacity-20" fill="none" stroke="currentColor" viewBox="0 0 24 24">
          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M20 13V6a2 2 0 00-2-2H6a2 2 0 00-2 2v7m16 0v5a2 2 0 01-2 2H6a2 2 0 01-2-2v-5m16 0h-2.586a1 1 0 00-.707.293l-2.414 2.414a1 1 0 01-.707.293h-3.172a1 1 0 01-.707-.293l-2.414-2.414A1 1 0 006.586 13H4" />
        </svg>
        <p className="text-sm">暂无数据</p>
      </div>
    );
  }

  return (
    <div className="space-y-1">
      {items.map((item) => {
        const isSelected = selectedId === item.id;
        
        return (
          <button
            key={item.id}
            onClick={() => onSelect(item.id)}
            className={clsx(
              'w-full text-left p-3.5 rounded-xl border transition-all duration-150 group',
              isSelected
                ? 'bg-zinc-800 border-zinc-700 shadow-sm'
                : 'bg-transparent border-transparent hover:bg-zinc-800/50 hover:border-zinc-800'
            )}
          >
            <div className="flex items-start justify-between gap-3 mb-2">
               {/* Source Badge */}
               <span className={clsx(
                'inline-flex items-center px-1.5 py-0.5 rounded text-[10px] font-medium border',
                getSourceColor(item.source)
              )}>
                {item.source}
              </span>
              
              {/* Time */}
              <span className="text-[11px] text-content-tertiary tabular-nums flex-shrink-0">
                {formatTime(item.crawled_at || item.discovered_at)}
              </span>
            </div>

            {/* Title */}
            <h4 className={clsx(
              'text-sm font-medium leading-snug line-clamp-2 transition-colors',
              isSelected ? 'text-content-primary' : 'text-content-secondary group-hover:text-content-primary'
            )}>
              {item.title || item.url}
            </h4>
            
            {/* Footer / Flags */}
            <div className="mt-2 flex items-center gap-2">
              {item.has_translation && (
                <span className="text-[10px] font-bold text-primary flex items-center gap-1 opacity-80">
                  <span className="w-1 h-1 rounded-full bg-primary" />
                  ZH
                </span>
              )}
            </div>
          </button>
        );
      })}
    </div>
  );
};

export default ItemList;
