import React from 'react';

export type ModuleAccent = 'rose' | 'blue' | 'emerald' | 'amber' | 'indigo' | 'cyan';

// Literal class strings so Tailwind can statically detect them.
const ICON_BOX: Record<ModuleAccent, string> = {
  rose: 'bg-rose-500/10 text-rose-400 border-rose-500/20',
  blue: 'bg-blue-500/10 text-blue-400 border-blue-500/20',
  emerald: 'bg-emerald-500/10 text-emerald-400 border-emerald-500/20',
  amber: 'bg-amber-500/10 text-amber-400 border-amber-500/20',
  indigo: 'bg-indigo-500/10 text-indigo-400 border-indigo-500/20',
  cyan: 'bg-cyan-500/10 text-cyan-400 border-cyan-500/20',
};

const STATUS_DOT: Record<ModuleAccent, string> = {
  rose: 'bg-rose-500',
  blue: 'bg-blue-500',
  emerald: 'bg-emerald-500',
  amber: 'bg-amber-500',
  indigo: 'bg-indigo-500',
  cyan: 'bg-cyan-500',
};

const STATUS_PULSE: Record<'pulse' | 'ping', string> = {
  pulse: 'animate-pulse',
  ping: 'animate-ping',
};

interface ModuleHeaderProps {
  /** Rendered icon element; caller controls size and animation. */
  icon: React.ReactNode;
  iconAccent: ModuleAccent;
  title: string;
  subtitle: string;
  statusLabel: string;
  statusDotColor?: ModuleAccent;
  statusDotAnimation?: 'pulse' | 'ping';
  statusTextClassName?: string;
  /** Extra classes for the outer bordered container (e.g. `space-y-3.5`). */
  containerClassName?: string;
  /** Optional content rendered below the title row (e.g. a tab switcher). */
  children?: React.ReactNode;
}

/**
 * Standard module header: accent icon badge, title/subtitle, and a live status pill.
 */
export default function ModuleHeader({
  icon,
  iconAccent,
  title,
  subtitle,
  statusLabel,
  statusDotColor = 'emerald',
  statusDotAnimation = 'pulse',
  statusTextClassName = 'text-slate-300',
  containerClassName,
  children,
}: ModuleHeaderProps) {
  return (
    <div
      className={
        containerClassName
          ? `border-b border-slate-800/80 pb-4 mb-4 ${containerClassName}`
          : 'border-b border-slate-800/80 pb-4 mb-4'
      }
    >
      <div className="flex items-center justify-between">
        <div className="flex items-center space-x-3">
          <div className={`p-2 rounded-lg border ${ICON_BOX[iconAccent]}`}>{icon}</div>
          <div>
            <h2 className="text-lg font-bold tracking-tight font-display text-slate-100 uppercase">{title}</h2>
            <p className="text-[10px] text-slate-400 font-mono">{subtitle}</p>
          </div>
        </div>
        <div
          className={`flex items-center bg-slate-900/80 px-3 py-1.5 rounded text-[10px] font-mono border border-slate-800 tracking-wider ${statusTextClassName}`}
        >
          <span
            className={`w-2 h-2 rounded-full mr-2 ${STATUS_DOT[statusDotColor]} ${STATUS_PULSE[statusDotAnimation]}`}
          ></span>
          {statusLabel}
        </div>
      </div>
      {children}
    </div>
  );
}
