import { FC } from 'react';
import clsx from 'clsx';

interface Props {
  limit: number;
  translate: boolean;
  force: boolean;
  onLimitChange: (value: number) => void;
  onTranslateChange: (value: boolean) => void;
  onForceChange: (value: boolean) => void;
}

const CrawlOptions: FC<Props> = ({
  limit,
  translate,
  force,
  onLimitChange,
  onTranslateChange,
  onForceChange,
}) => {
  return (
    <div className="flex flex-wrap items-center gap-4 sm:gap-6">
      {/* Limit Slider - Compact */}
      <div className="flex items-center gap-3">
        <label className="text-xs font-medium text-content-secondary uppercase tracking-wider">
          Limit
        </label>
        <div className="flex items-center gap-2 bg-zinc-900/50 px-2 py-1 rounded-lg border border-border">
          <input
            type="range"
            min={1}
            max={20}
            value={limit}
            onChange={(e) => onLimitChange(Number(e.target.value))}
            className="w-20 h-1 bg-zinc-700 rounded-lg appearance-none cursor-pointer [&::-webkit-slider-thumb]:appearance-none [&::-webkit-slider-thumb]:w-3 [&::-webkit-slider-thumb]:h-3 [&::-webkit-slider-thumb]:bg-primary [&::-webkit-slider-thumb]:rounded-full"
          />
          <span className="text-xs font-mono w-4 text-center text-content-primary">
            {limit}
          </span>
        </div>
      </div>

      <div className="w-px h-4 bg-zinc-800 hidden sm:block" />

      {/* Toggles - Compact Chips */}
      <div className="flex items-center gap-2">
        <button
          onClick={() => onTranslateChange(!translate)}
          className={clsx(
            'flex items-center gap-2 px-3 py-1.5 rounded-lg text-xs font-medium border transition-all duration-200',
            translate
              ? 'bg-primary/10 border-primary/30 text-primary'
              : 'bg-zinc-900/50 border-border text-content-secondary hover:border-zinc-700'
          )}
        >
          <svg className="w-3.5 h-3.5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M3 5h12M9 3v2m1.048 9.5A18.022 18.022 0 016.412 9m6.088 9h7M11 21l5-10 5 10M12.751 5C11.783 10.77 8.07 15.61 3 18.129" />
          </svg>
          Translate
        </button>

        <button
          onClick={() => onForceChange(!force)}
          className={clsx(
            'flex items-center gap-2 px-3 py-1.5 rounded-lg text-xs font-medium border transition-all duration-200',
            force
              ? 'bg-warning-subtle border-warning/30 text-warning'
              : 'bg-zinc-900/50 border-border text-content-secondary hover:border-zinc-700'
          )}
        >
          <svg className="w-3.5 h-3.5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15" />
          </svg>
          Force
        </button>
      </div>
    </div>
  );
};

export default CrawlOptions;
