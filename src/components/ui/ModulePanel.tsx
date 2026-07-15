import React from 'react';

interface ModulePanelProps {
  id?: string;
  className?: string;
  children: React.ReactNode;
}

const BASE_PANEL_CLASS =
  'bg-slate-950/80 border border-slate-800/90 rounded-2xl p-6 shadow-2xl flex flex-col h-full relative overflow-hidden backdrop-blur-md';

/**
 * Standard dashboard module container used across all NeuroVerse modules.
 */
export default function ModulePanel({ id, className, children }: ModulePanelProps) {
  return (
    <div className={className ? `${BASE_PANEL_CLASS} ${className}` : BASE_PANEL_CLASS} id={id}>
      {children}
    </div>
  );
}
