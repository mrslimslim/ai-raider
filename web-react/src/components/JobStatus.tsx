import { FC } from 'react';
import type { JobStatus as JobStatusType } from '../types';
import clsx from 'clsx';

interface Props {
  job: JobStatusType | null;
  log: string;
  error: string | null;
  onClose?: () => void;
}

const JobStatus: FC<Props> = ({ job, log, error, onClose }) => {
  if (!job && !error) return null;

  const progress = job?.total ? Math.round((job.done / job.total) * 100) : 0;
  const isRunning = job?.status === 'queued' || job?.status === 'running';
  const isCompleted = job?.status === 'completed';
  const isFailed = job?.status === 'failed';

  return (
    <div className="space-y-4 animate-enter">
      {/* Main Card */}
      <div
        className={clsx(
          'card p-6 bg-zinc-900',
          isCompleted && 'border-success/30',
          isFailed && 'border-danger/30',
          isRunning && 'border-primary/30'
        )}
      >
        <div className="flex items-start justify-between gap-6">
          <div className="flex-1 min-w-0">
            {/* Header */}
            <div className="flex items-center gap-4 mb-5">
              {/* Status Icon */}
              {isRunning && (
                <div className="relative w-10 h-10 flex items-center justify-center">
                   <div className="w-10 h-10 border-4 border-zinc-800 rounded-full" />
                   <div className="absolute inset-0 border-4 border-primary border-t-transparent rounded-full animate-spin" />
                </div>
              )}
              {isCompleted && (
                <div className="w-10 h-10 bg-success-subtle rounded-full flex items-center justify-center">
                  <svg className="w-6 h-6 text-success" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2.5} d="M5 13l4 4L19 7" />
                  </svg>
                </div>
              )}
              {isFailed && (
                <div className="w-10 h-10 bg-danger-subtle rounded-full flex items-center justify-center">
                  <svg className="w-6 h-6 text-danger" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2.5} d="M6 18L18 6M6 6l12 12" />
                  </svg>
                </div>
              )}
              
              <div className="min-w-0">
                <h3 className={clsx(
                  'font-bold text-lg leading-tight',
                  isRunning && 'text-primary',
                  isCompleted && 'text-success',
                  isFailed && 'text-danger'
                )}>
                  {isRunning ? 'Processing...' : isCompleted ? 'Completed' : 'Failed'}
                </h3>
                <p className="text-xs text-content-tertiary font-mono truncate mt-0.5">
                  Job ID: {job?.job_id}
                </p>
              </div>
            </div>

            {/* Progress Bar */}
            {job && (
              <div className="mb-6">
                <div className="flex justify-between items-center mb-2">
                  <span className="text-xs font-semibold text-content-secondary uppercase tracking-wider">Progress</span>
                  <span className="text-xs font-mono text-content-secondary">
                    {job.done} / {job.total} <span className="text-content-tertiary">({progress}%)</span>
                  </span>
                </div>
                <div className="h-2 w-full bg-zinc-800 rounded-full overflow-hidden">
                  <div
                    className={clsx(
                      'h-full transition-all duration-500 ease-out rounded-full',
                      isCompleted ? 'bg-success' : isFailed ? 'bg-danger' : 'bg-primary'
                    )}
                    style={{ width: `${progress}%` }}
                  />
                </div>
              </div>
            )}

            {/* Stats Grid */}
            {job && (
              <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 mb-4">
                <StatCard value={job.created} label="Created" variant="success" />
                <StatCard value={job.skipped} label="Skipped" variant="neutral" />
                <StatCard value={job.failed} label="Failed" variant="danger" />
                <StatCard value={job.translated} label="Translated" variant="primary" />
              </div>
            )}

            {/* Current Activity */}
            {job && isRunning && (job.stage || job.current_title) && (
              <div className="space-y-1.5 p-3 bg-zinc-950/50 rounded-lg border border-zinc-800/50">
                {job.stage && (
                  <div className="flex items-center gap-2 text-xs">
                    <span className="text-content-tertiary font-medium">Stage:</span>
                    <span className="text-content-secondary">{job.stage}</span>
                    {job.current_source && (
                      <span className="px-1.5 py-0.5 rounded text-[10px] bg-zinc-800 text-zinc-400 border border-zinc-700">
                        {job.current_source}
                      </span>
                    )}
                  </div>
                )}
                {job.current_title && (
                  <div className="text-xs truncate">
                    <span className="text-content-tertiary font-medium mr-2">Current:</span>
                    <span className="text-content-secondary">{job.current_title}</span>
                  </div>
                )}
              </div>
            )}

            {/* Error Display */}
            {(error || job?.last_error) && (
              <div className="mt-4 p-4 bg-danger-subtle border border-danger/20 rounded-xl">
                <p className="text-sm text-red-400 font-medium">{error || job?.last_error}</p>
              </div>
            )}
          </div>

          {/* Close Button */}
          {!isRunning && onClose && (
            <button
              onClick={onClose}
              className="p-2 -mr-2 -mt-2 text-content-tertiary hover:text-content-primary hover:bg-zinc-800 rounded-lg transition-colors"
            >
              <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
              </svg>
            </button>
          )}
        </div>
      </div>

      {/* Log Panel */}
      {log && (
        <div className="card overflow-hidden bg-zinc-950 border-zinc-800">
          <div className="flex items-center justify-between px-4 py-3 bg-zinc-900 border-b border-zinc-800">
            <span className="text-xs font-semibold text-content-secondary flex items-center gap-2 uppercase tracking-wider">
              <svg className="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M8 9l3 3-3 3m5 0h3M5 20h14a2 2 0 002-2V6a2 2 0 00-2-2H5a2 2 0 00-2 2v12a2 2 0 002 2z" />
              </svg>
              Live Log
            </span>
            <a
              href={`/api/jobs/${job?.job_id}/log`}
              target="_blank"
              rel="noreferrer"
              className="text-xs text-primary hover:text-primary-hover font-medium transition-colors"
            >
              Open Raw Log ↗
            </a>
          </div>
          <pre className="p-4 max-h-48 overflow-auto text-[11px] font-mono text-zinc-400 whitespace-pre-wrap scrollbar-thin scrollbar-thumb-zinc-700 scrollbar-track-transparent">
            {log}
          </pre>
        </div>
      )}
    </div>
  );
};

// Stat Card
interface StatCardProps {
  value: number;
  label: string;
  variant: 'success' | 'danger' | 'primary' | 'neutral';
}

const StatCard: FC<StatCardProps> = ({ value, label, variant }) => {
  const variants = {
    success: 'text-success bg-success-subtle border-success/20',
    danger: 'text-danger bg-danger-subtle border-danger/20',
    primary: 'text-primary bg-primary-subtle border-primary/20',
    neutral: 'text-content-secondary bg-zinc-800/50 border-zinc-700/50',
  };

  return (
    <div className={clsx('rounded-lg p-3 text-center border', variants[variant])}>
      <div className="text-lg font-bold font-mono leading-none mb-1">
        {value}
      </div>
      <div className="text-[10px] font-medium opacity-80 uppercase tracking-wider">{label}</div>
    </div>
  );
};

export default JobStatus;
