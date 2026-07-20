import React, { useEffect, useMemo, useRef, useState } from 'react';
import { AlertTriangle, CheckCircle2, ChevronRight, Clock3, Database, FileUp, RefreshCw, ShieldAlert, UploadCloud } from 'lucide-react';
import { pythonApi, type IngestionFile, type IngestionJobListItem, type StorageObject, getErrorMessage } from '../api';

type QueueStatus = 'queued' | 'uploading' | 'processing' | 'ready' | 'duplicate' | 'failed' | 'skipped';

interface QueueItem {
  id: string;
  file: File;
  progress: number;
  status: QueueStatus;
  message: string;
  jobId?: string;
  validationStatus?: string;
  duplicateDetected?: boolean;
  duplicateReason?: string;
  metadata?: IngestionFile | null;
  backendErrors: string[];
}

const formatBytes = (value: number) => {
  if (!value) return '0 B';
  const units = ['B', 'KB', 'MB', 'GB'];
  const exponent = Math.min(Math.floor(Math.log(value) / Math.log(1024)), units.length - 1);
  const size = value / 1024 ** exponent;
  return `${size.toFixed(exponent === 0 ? 0 : 1)} ${units[exponent]}`;
};

const sleep = (ms: number) => new Promise((resolve) => window.setTimeout(resolve, ms));

export default function IngestionWorkflowPanel() {
  const fileInputRef = useRef<HTMLInputElement>(null);
  const [queueItems, setQueueItems] = useState<QueueItem[]>([]);
  const [isUploading, setIsUploading] = useState(false);
  const [reviewStep, setReviewStep] = useState<'queue' | 'review' | 'finalized'>('queue');
  const [jobHistory, setJobHistory] = useState<IngestionJobListItem[]>([]);
  const [storageObjects, setStorageObjects] = useState<StorageObject[]>([]);
  const [isRefreshing, setIsRefreshing] = useState(false);
  const [statusMessage, setStatusMessage] = useState('Select one or more files to build an ingestion queue.');

  const refreshBrowserData = async () => {
    setIsRefreshing(true);
    try {
      const [jobs, storage] = await Promise.all([
        pythonApi.listIngestionJobs({ limit: 8 }),
        pythonApi.listStorageObjects(),
      ]);
      setJobHistory(jobs);
      setStorageObjects(storage.items);
    } catch (error) {
      setStatusMessage(`Browser refresh failed: ${getErrorMessage(error)}`);
    } finally {
      setIsRefreshing(false);
    }
  };

  useEffect(() => {
    void refreshBrowserData();
  }, []);

  const queueSummary = useMemo(() => {
    const totals = { queued: 0, ready: 0, duplicate: 0, failed: 0, skipped: 0 };
    queueItems.forEach((item) => {
      if (item.status in totals) {
        totals[item.status as keyof typeof totals] += 1;
      }
    });
    return totals;
  }, [queueItems]);

  const handleAddFiles = (event: React.ChangeEvent<HTMLInputElement>) => {
    const files = Array.from(event.target.files ?? []);
    if (!files.length) return;

    const nextItems = files.map((file) => ({
      id: `${file.name}-${file.size}-${file.lastModified}-${Math.random().toString(36).slice(2, 8)}`,
      file,
      progress: 0,
      status: 'queued' as QueueStatus,
      message: 'Queued for upload.',
      backendErrors: [],
    }));

    setQueueItems((prev) => [...prev, ...nextItems]);
    setReviewStep('queue');
    setStatusMessage(`${files.length} file${files.length > 1 ? 's' : ''} added to the upload queue.`);
    event.target.value = '';
  };

  const updateItem = (itemId: string, updater: (item: QueueItem) => QueueItem) => {
    setQueueItems((prev) => prev.map((item) => (item.id === itemId ? updater(item) : item)));
  };

  const handleStartQueue = async () => {
    const pending = queueItems.filter((item) => item.status === 'queued');
    if (!pending.length) return;

    setIsUploading(true);
    setReviewStep('queue');
    setStatusMessage('Uploading files and fetching backend metadata...');

    for (const item of pending) {
      updateItem(item.id, (current) => ({
        ...current,
        status: 'uploading',
        progress: 12,
        message: `Uploading ${current.file.name}...`,
      }));

      try {
        const uploadResponse = await pythonApi.uploadIngestion(item.file, 'dashboard-ingestion');
        const jobId = uploadResponse.job_id;

        updateItem(item.id, (current) => ({
          ...current,
          progress: 24,
          jobId,
          status: 'processing',
          message: `Processing ${current.file.name} in the dataset platform...`,
        }));

        let progress = 24;
        for (let attempt = 0; attempt < 8; attempt += 1) {
          const statusResponse = await pythonApi.getIngestionStatus(jobId);
          progress = Math.max(progress, Math.round(statusResponse.progress));
          updateItem(item.id, (current) => ({
            ...current,
            progress: Math.min(95, progress),
            message: `Waiting for job ${jobId.slice(0, 8)}...`,
          }));
          if (statusResponse.progress >= 100) break;
          await sleep(900);
        }

        const [metadataResponse, logsResponse] = await Promise.all([
          pythonApi.getIngestionMetadata(jobId),
          pythonApi.getIngestionLogs(jobId),
        ]);

        const firstFile = metadataResponse.files[0];
        const backendErrors = logsResponse
          .filter((entry) => entry.level === 'error' || /validation|duplicate|failed/i.test(entry.message))
          .map((entry) => entry.message);

        if (firstFile?.is_duplicate) {
          updateItem(item.id, (current) => ({
            ...current,
            progress: 100,
            status: 'duplicate',
            message: 'Duplicate detected by the backend. Review before finalizing.',
            validationStatus: firstFile.validation_status,
            duplicateDetected: true,
            duplicateReason: 'The backend flagged this file as a duplicate of an existing ingested asset.',
            metadata: firstFile,
            backendErrors,
          }));
        } else if (firstFile?.validation_status === 'failed' || backendErrors.length) {
          updateItem(item.id, (current) => ({
            ...current,
            progress: 100,
            status: 'failed',
            message: 'The backend reported a validation issue for this file.',
            validationStatus: firstFile?.validation_status ?? 'failed',
            metadata: firstFile,
            backendErrors,
          }));
        } else {
          updateItem(item.id, (current) => ({
            ...current,
            progress: 100,
            status: 'ready',
            message: 'Upload completed and passed backend validation.',
            validationStatus: firstFile?.validation_status ?? 'passed',
            metadata: firstFile,
            backendErrors,
          }));
        }
      } catch (error) {
        updateItem(item.id, (current) => ({
          ...current,
          progress: 100,
          status: 'failed',
          message: `Upload failed: ${getErrorMessage(error)}`,
          backendErrors: [getErrorMessage(error)],
        }));
      }
    }

    setIsUploading(false);
    setReviewStep('review');
    setStatusMessage('Upload queue completed. Review metadata and confirm visible items before finalizing.');
    void refreshBrowserData();
  };

  const handleDuplicateChoice = (itemId: string, decision: 'keep' | 'skip') => {
    updateItem(itemId, (current) => ({
      ...current,
      status: decision === 'keep' ? 'ready' : 'skipped',
      message: decision === 'keep' ? 'Duplicate retained for review and finalization.' : 'Duplicate skipped by the operator.',
    }));
  };

  const handleFinalizeQueue = () => {
    setReviewStep('finalized');
    setStatusMessage('Upload review finalized. The accepted files remain visible in the ingestion history and storage browser.');
  };

  const canFinalize = !isUploading && queueItems.some((item) => item.status === 'ready' || item.status === 'skipped' || item.status === 'failed') && !queueItems.some((item) => item.status === 'duplicate' || item.status === 'uploading' || item.status === 'processing');

  return (
    <div className="space-y-4">
      <div className="rounded-xl border border-slate-800 bg-slate-950/70 p-4">
        <div className="flex items-start justify-between gap-3">
          <div>
            <div className="flex items-center gap-2 text-sm font-semibold text-slate-100">
              <UploadCloud className="h-4 w-4 text-amber-400" />
              Ingestion workflow
            </div>
            <p className="mt-1 text-xs text-slate-400">
              Queue uploads, review backend validation results, and inspect the current storage catalog in one place.
            </p>
          </div>
          <button
            onClick={() => fileInputRef.current?.click()}
            className="flex items-center gap-2 rounded-lg border border-amber-500/30 bg-amber-500/10 px-3 py-2 text-xs font-semibold text-amber-300"
          >
            <FileUp className="h-4 w-4" /> Add files
          </button>
          <input ref={fileInputRef} type="file" multiple className="hidden" onChange={handleAddFiles} />
        </div>

        <div className="mt-4 grid gap-3 md:grid-cols-3">
          <div className="rounded-lg border border-slate-800 bg-slate-900/70 p-3">
            <div className="text-[10px] font-mono uppercase tracking-wide text-slate-500">Queue status</div>
            <div className="mt-1 text-sm font-semibold text-slate-100">{queueSummary.ready + queueSummary.duplicate + queueSummary.skipped} ready / {queueItems.length} total</div>
          </div>
          <div className="rounded-lg border border-slate-800 bg-slate-900/70 p-3">
            <div className="text-[10px] font-mono uppercase tracking-wide text-slate-500">Validation outcomes</div>
            <div className="mt-1 text-sm font-semibold text-slate-100">{queueSummary.failed} failed • {queueSummary.duplicate} duplicate</div>
          </div>
          <div className="rounded-lg border border-slate-800 bg-slate-900/70 p-3">
            <div className="text-[10px] font-mono uppercase tracking-wide text-slate-500">Browser snapshot</div>
            <div className="mt-1 text-sm font-semibold text-slate-100">{storageObjects.length} stored objects</div>
          </div>
        </div>

        <div className="mt-4 flex flex-wrap gap-2">
          <button
            onClick={handleStartQueue}
            disabled={isUploading || !queueItems.some((item) => item.status === 'queued')}
            className="rounded-lg bg-amber-500 px-3 py-2 text-xs font-semibold text-slate-950 transition disabled:cursor-not-allowed disabled:bg-slate-800 disabled:text-slate-500"
          >
            {isUploading ? 'Uploading…' : 'Start queue'}
          </button>
          <button
            onClick={() => void refreshBrowserData()}
            disabled={isRefreshing}
            className="rounded-lg border border-slate-700 bg-slate-900 px-3 py-2 text-xs font-semibold text-slate-300"
          >
            {isRefreshing ? <RefreshCw className="mr-2 inline h-3.5 w-3.5 animate-spin" /> : <RefreshCw className="mr-2 inline h-3.5 w-3.5" />}
            Refresh browser
          </button>
          <button
            onClick={handleFinalizeQueue}
            disabled={!canFinalize}
            className="rounded-lg border border-emerald-400/30 bg-emerald-500/10 px-3 py-2 text-xs font-semibold text-emerald-300 disabled:cursor-not-allowed disabled:opacity-50"
          >
            Finalize review
          </button>
        </div>

        <div className="mt-3 rounded-lg border border-slate-800 bg-slate-900/60 px-3 py-2 text-xs text-slate-400">
          {statusMessage}
        </div>
      </div>

      <div className="grid gap-4 xl:grid-cols-[1.2fr_0.8fr]">
        <div className="rounded-xl border border-slate-800 bg-slate-950/70 p-4">
          <div className="flex items-center justify-between">
            <div>
              <div className="text-sm font-semibold text-slate-100">Upload queue</div>
              <p className="text-xs text-slate-400">Each file shows live progress and the backend validation outcome.</p>
            </div>
            <div className="text-[10px] font-mono uppercase tracking-wide text-slate-500">{reviewStep === 'finalized' ? 'Finalized' : 'In progress'}</div>
          </div>

          <div className="mt-4 space-y-3">
            {queueItems.length === 0 && (
              <div className="rounded-lg border border-dashed border-slate-800 p-4 text-center text-sm text-slate-500">
                No files queued yet. Use the Add files control to begin.
              </div>
            )}

            {queueItems.map((item) => (
              <div key={item.id} className="rounded-lg border border-slate-800 bg-slate-900/70 p-3">
                <div className="flex items-start justify-between gap-2">
                  <div className="min-w-0">
                    <div className="truncate text-sm font-semibold text-slate-100">{item.file.name}</div>
                    <div className="mt-1 text-[11px] text-slate-500">{formatBytes(item.file.size)} • {item.file.type || 'unknown type'}</div>
                  </div>
                  <div className={`rounded-full px-2.5 py-1 text-[10px] font-semibold uppercase ${
                    item.status === 'ready' ? 'bg-emerald-500/15 text-emerald-300' :
                    item.status === 'duplicate' ? 'bg-amber-500/15 text-amber-300' :
                    item.status === 'failed' ? 'bg-rose-500/15 text-rose-300' :
                    item.status === 'skipped' ? 'bg-slate-700/70 text-slate-300' :
                    'bg-sky-500/15 text-sky-300'
                  }`}>
                    {item.status}
                  </div>
                </div>

                <div className="mt-3 h-2 overflow-hidden rounded-full bg-slate-800">
                  <div className="h-full rounded-full bg-amber-500 transition-all" style={{ width: `${item.progress}%` }} />
                </div>

                <div className="mt-2 text-xs text-slate-400">{item.message}</div>

                {item.backendErrors.length > 0 && (
                  <div className="mt-2 rounded border border-rose-500/20 bg-rose-500/10 p-2 text-[11px] text-rose-200">
                    <div className="flex items-center gap-1.5 font-semibold">
                      <AlertTriangle className="h-3.5 w-3.5" /> Backend notes
                    </div>
                    <ul className="mt-1 list-disc space-y-1 pl-4">
                      {item.backendErrors.map((entry) => <li key={entry}>{entry}</li>)}
                    </ul>
                  </div>
                )}

                {item.duplicateDetected && (
                  <div className="mt-3 flex flex-wrap gap-2">
                    <button onClick={() => handleDuplicateChoice(item.id, 'keep')} className="rounded border border-emerald-400/30 bg-emerald-500/10 px-2.5 py-1.5 text-[11px] font-semibold text-emerald-300">
                      Keep and finalize
                    </button>
                    <button onClick={() => handleDuplicateChoice(item.id, 'skip')} className="rounded border border-slate-700 bg-slate-900 px-2.5 py-1.5 text-[11px] font-semibold text-slate-300">
                      Skip duplicate
                    </button>
                  </div>
                )}

                {item.metadata && (
                  <div className="mt-3 rounded border border-slate-800 bg-slate-950/70 p-2 text-[11px] text-slate-400">
                    <div className="flex items-center gap-1.5 text-slate-300">
                      <Database className="h-3.5 w-3.5" /> Backend metadata
                    </div>
                    <div className="mt-1 flex flex-wrap gap-2">
                      <span className="rounded bg-slate-900 px-2 py-1">Type: {item.metadata.file_type || 'unknown'}</span>
                      <span className="rounded bg-slate-900 px-2 py-1">Validation: {item.metadata.validation_status || 'unknown'}</span>
                      <span className="rounded bg-slate-900 px-2 py-1">Duplicate: {item.metadata.is_duplicate ? 'yes' : 'no'}</span>
                    </div>
                  </div>
                )}
              </div>
            ))}
          </div>
        </div>

        <div className="space-y-4">
          <div className="rounded-xl border border-slate-800 bg-slate-950/70 p-4">
            <div className="flex items-center justify-between">
              <div>
                <div className="text-sm font-semibold text-slate-100">Metadata review</div>
                <p className="text-xs text-slate-400">Inspect the backend response before closing the workflow.</p>
              </div>
              <ChevronRight className="h-4 w-4 text-slate-500" />
            </div>

            <div className="mt-3 space-y-2">
              {queueItems.length === 0 ? (
                <div className="rounded border border-dashed border-slate-800 p-3 text-xs text-slate-500">No metadata to review yet.</div>
              ) : queueItems.map((item) => (
                <div key={`${item.id}-review`} className="rounded border border-slate-800 bg-slate-900/70 p-2 text-xs text-slate-400">
                  <div className="flex items-center justify-between gap-2">
                    <span className="truncate font-semibold text-slate-200">{item.file.name}</span>
                    <span className={`rounded-full px-2 py-1 text-[10px] uppercase ${item.status === 'ready' ? 'bg-emerald-500/15 text-emerald-300' : item.status === 'failed' ? 'bg-rose-500/15 text-rose-300' : item.status === 'duplicate' ? 'bg-amber-500/15 text-amber-300' : 'bg-slate-800 text-slate-300'}`}>
                      {item.status}
                    </span>
                  </div>
                  <div className="mt-1 flex flex-wrap gap-2">
                    <span className="rounded bg-slate-900 px-2 py-1">Validation: {item.validationStatus ?? 'pending'}</span>
                    <span className="rounded bg-slate-900 px-2 py-1">Duplicate: {item.duplicateDetected ? 'detected' : 'none'}</span>
                  </div>
                </div>
              ))}
            </div>
          </div>

          <div className="rounded-xl border border-slate-800 bg-slate-950/70 p-4">
            <div className="flex items-center gap-2 text-sm font-semibold text-slate-100">
              <ShieldAlert className="h-4 w-4 text-amber-400" /> Stored objects browser
            </div>
            <p className="mt-1 text-xs text-slate-400">A live view of the current MinIO-backed storage catalog is shown below.</p>

            <div className="mt-3 space-y-2">
              {storageObjects.length === 0 ? (
                <div className="rounded border border-dashed border-slate-800 p-3 text-xs text-slate-500">No stored objects available yet.</div>
              ) : storageObjects.slice(0, 6).map((item) => (
                <div key={item.id} className="rounded border border-slate-800 bg-slate-900/70 p-2 text-xs text-slate-400">
                  <div className="flex items-center justify-between gap-2">
                    <span className="truncate font-semibold text-slate-200">{item.storage_path.split('/').pop() || item.id}</span>
                    <span className="rounded-full bg-slate-800 px-2 py-1 text-[10px] uppercase text-slate-300">{item.validation_status}</span>
                  </div>
                  <div className="mt-1 flex flex-wrap gap-2">
                    <span className="rounded bg-slate-900 px-2 py-1">{item.modality}</span>
                    <span className="rounded bg-slate-900 px-2 py-1">{item.file_type}</span>
                    <span className="rounded bg-slate-900 px-2 py-1">{formatBytes(item.size_bytes)}</span>
                  </div>
                </div>
              ))}
            </div>
          </div>

          <div className="rounded-xl border border-slate-800 bg-slate-950/70 p-4">
            <div className="flex items-center gap-2 text-sm font-semibold text-slate-100">
              <Clock3 className="h-4 w-4 text-indigo-400" /> Recent ingestion jobs
            </div>
            <div className="mt-3 space-y-2">
              {jobHistory.length === 0 ? (
                <div className="rounded border border-dashed border-slate-800 p-3 text-xs text-slate-500">No ingestion jobs have been recorded yet.</div>
              ) : jobHistory.map((job) => (
                <div key={job.job_id} className="rounded border border-slate-800 bg-slate-900/70 p-2 text-xs text-slate-400">
                  <div className="flex items-center justify-between gap-2">
                    <span className="truncate font-semibold text-slate-200">{job.job_id.slice(0, 8)}…</span>
                    <span className="rounded-full bg-slate-800 px-2 py-1 text-[10px] uppercase text-slate-300">{job.status}</span>
                  </div>
                  <div className="mt-1 flex flex-wrap gap-2">
                    <span className="rounded bg-slate-900 px-2 py-1">{job.job_type}</span>
                    <span className="rounded bg-slate-900 px-2 py-1">{job.progress}%</span>
                    <span className="rounded bg-slate-900 px-2 py-1">{job.total_files} files</span>
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
