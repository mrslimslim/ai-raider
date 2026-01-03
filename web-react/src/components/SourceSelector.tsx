import { FC } from 'react';
import type { Source } from '../types';
import clsx from 'clsx';

interface Props {
  sources: Source[];
  selected: Set<string>;
  onChange: (selected: Set<string>) => void;
  loading?: boolean;
}

const SourceSelector: FC<Props> = ({ sources, selected, onChange, loading }) => {
  const toggle = (id: string) => {
    const next = new Set(selected);
    if (next.has(id)) {
      next.delete(id);
    } else {
      next.add(id);
    }
    onChange(next);
  };

  const toggleAll = () => {
    if (selected.size === sources.length) {
      onChange(new Set());
    } else {
      onChange(new Set(sources.map((s) => s.id)));
    }
  };

  if (loading) {
    return (
      <div className="flex gap-2 animate-pulse">
        {[1, 2, 3].map((i) => (
          <div key={i} className="h-8 w-24 bg-zinc-800 rounded-lg" />
        ))}
      </div>
    );
  }

  return (
    <div className="flex flex-col gap-2">
      <div className="flex items-center justify-between">
        <label className="text-xs font-semibold text-content-secondary uppercase tracking-wider flex items-center gap-2">
          Sources
          <span className="bg-zinc-800 text-content-tertiary px-1.5 py-0.5 rounded text-[10px]">
            {selected.size}/{sources.length}
          </span>
        </label>
        
        <button
          onClick={toggleAll}
          className="text-[10px] font-medium text-primary hover:text-primary-hover transition-colors"
        >
          {selected.size === sources.length ? 'Clear All' : 'Select All'}
        </button>
      </div>

      <div className="flex flex-wrap gap-2">
        {sources.map((source) => {
          const isSelected = selected.has(source.id);
          return (
            <button
              key={source.id}
              onClick={() => toggle(source.id)}
              className={clsx(
                'group relative flex items-center gap-2 px-3 py-1.5 rounded-lg text-xs font-medium transition-all duration-200',
                isSelected
                  ? 'bg-primary text-white shadow-lg shadow-blue-500/20'
                  : 'bg-zinc-800/50 text-content-secondary hover:bg-zinc-800 hover:text-content-primary border border-transparent hover:border-zinc-700'
              )}
            >
              {/* Status Dot */}
              <div
                className={clsx(
                  'w-1.5 h-1.5 rounded-full transition-colors',
                  isSelected ? 'bg-white' : 'bg-zinc-600 group-hover:bg-zinc-500'
                )}
              />
              {source.name}
            </button>
          );
        })}
      </div>
    </div>
  );
};

export default SourceSelector;
