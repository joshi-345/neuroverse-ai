import React from 'react';
import { AlertTriangle, CheckCircle2, ShieldAlert } from 'lucide-react';

interface ClinicalSafetyBannerProps {
  modelName?: string;
  modelVersion?: string;
  status?: string;
  uncertainty?: string;
  abstention?: string;
  showAcknowledgement?: boolean;
  acknowledged?: boolean;
  onAcknowledgementChange?: (checked: boolean) => void;
  className?: string;
}

export default function ClinicalSafetyBanner({
  modelName,
  modelVersion,
  status,
  uncertainty,
  abstention,
  showAcknowledgement = false,
  acknowledged = false,
  onAcknowledgementChange,
  className = ''
}: ClinicalSafetyBannerProps) {
  return (
    <div className={`rounded-xl border border-amber-500/25 bg-amber-500/10 p-3 text-[11px] text-amber-100 shadow-sm ${className}`.trim()}>
      <div className="flex items-start gap-2">
        <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0 text-amber-300" />
        <div className="flex-1 space-y-2">
          <div className="flex flex-wrap items-center gap-2">
            <span className="font-semibold uppercase tracking-[0.2em] text-amber-200">
              Research Use Only — Not for Clinical Decision-Making
            </span>
            <span className="rounded-full border border-amber-400/30 bg-slate-950/40 px-2 py-0.5 text-[9px] uppercase tracking-[0.2em] text-amber-300">
              Safety overlay
            </span>
          </div>

          {(modelName || modelVersion || status) && (
            <div className="flex flex-wrap items-center gap-3 text-[10px] text-slate-200">
              {modelName && <span>Model: {modelName}</span>}
              {modelVersion && <span>Version: {modelVersion}</span>}
              {status && <span>{status}</span>}
            </div>
          )}

          {(uncertainty || abstention) && (
            <div className="space-y-1 text-[10px] text-slate-300">
              {uncertainty && <div className="flex items-start gap-1"><ShieldAlert className="mt-0.5 h-3.5 w-3.5 shrink-0 text-amber-400" /><span>{uncertainty}</span></div>}
              {abstention && <div className="flex items-start gap-1"><CheckCircle2 className="mt-0.5 h-3.5 w-3.5 shrink-0 text-emerald-400" /><span>{abstention}</span></div>}
            </div>
          )}

          {showAcknowledgement && (
            <label className="flex items-start gap-2 rounded-lg border border-amber-400/20 bg-slate-950/40 px-2.5 py-2 text-[10px] text-slate-200">
              <input
                type="checkbox"
                checked={acknowledged}
                onChange={(event) => onAcknowledgementChange?.(event.target.checked)}
                className="mt-0.5 h-3.5 w-3.5 rounded border-slate-700 bg-slate-900 text-amber-500"
              />
              <span>
                I acknowledge this output is research-only and must not be used for clinical decision-making or treatment changes without qualified review.
              </span>
            </label>
          )}
        </div>
      </div>
    </div>
  );
}
