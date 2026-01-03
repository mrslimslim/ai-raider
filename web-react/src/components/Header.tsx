import { FC } from 'react';

const Header: FC = () => {
  return (
    <header className="border-b border-border bg-bg-main/80 backdrop-blur-md sticky top-0 z-50">
      <div className="max-w-[1600px] mx-auto px-4 sm:px-6 lg:px-8 h-16">
        <div className="flex items-center justify-between h-full">
          {/* Logo 和标题 */}
          <div className="flex items-center gap-3">
            <div className="w-9 h-9 bg-primary rounded-lg flex items-center justify-center shadow-lg shadow-blue-500/20">
              <svg className="w-5 h-5 text-white" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2.5} d="M13 10V3L4 14h7v7l9-11h-7z" />
              </svg>
            </div>
            
            <div className="flex items-baseline gap-2">
              <h1 className="text-lg font-bold text-content-primary tracking-tight">
                AI Raider
              </h1>
              <span className="px-1.5 py-0.5 rounded text-[10px] font-bold bg-zinc-800 text-zinc-400 border border-zinc-700/50">
                BETA
              </span>
            </div>
          </div>

          {/* 数据源指示器 - 简化版 */}
          <div className="hidden md:flex items-center gap-3">
            <span className="text-xs text-zinc-500 font-medium uppercase tracking-wider">Connected to</span>
            <div className="flex items-center gap-2">
              {['GitHub', 'HackerNoon', 'Anthropic'].map((source) => (
                <span 
                  key={source}
                  className="text-xs text-content-secondary font-medium px-2 py-1 rounded-md bg-zinc-900 border border-zinc-800"
                >
                  {source}
                </span>
              ))}
            </div>
          </div>
        </div>
      </div>
    </header>
  );
};

export default Header;
