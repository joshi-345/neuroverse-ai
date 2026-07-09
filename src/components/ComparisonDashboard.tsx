import React from 'react';
import { X, ArrowRight, Activity, Brain } from 'lucide-react';
import { ScatterPlot } from './ScatterPlot';

interface Session {
  id: string;
  name: string;
  age: number;
  gender: string;
  clinicalNotes: string;
  medications: string;
  restingHr: number;
  bloodPressure: string;
  type: string;
  date: string;
  mmse?: number;
}

interface ComparisonDashboardProps {
  sessions: Session[];
  allSessions?: Session[];
  onClose: () => void;
}

export function ComparisonDashboard({ sessions, allSessions = [], onClose }: ComparisonDashboardProps) {
  if (sessions.length !== 2) return null;
  const [s1, s2] = sessions;

  return (
    <div className="flex-1 p-6 max-w-7xl w-full mx-auto relative z-10 flex flex-col h-[calc(100vh-140px)]">
      <div className="flex items-center justify-between mb-4">
        <h2 className="text-xl font-bold tracking-tight bg-gradient-to-r from-amber-300 via-rose-400 to-indigo-400 bg-clip-text text-transparent uppercase">
          Cross-Session Diagnostic Comparison
        </h2>
        <button 
          onClick={onClose}
          className="flex items-center space-x-2 px-3 py-1.5 rounded-lg bg-rose-500/10 border border-rose-500/30 text-rose-400 hover:bg-rose-500/20 hover:text-rose-300 transition-colors"
        >
          <X className="w-4 h-4" />
          <span className="font-bold text-xs tracking-wider">CLOSE COMPARISON</span>
        </button>
      </div>

      <div className="grid grid-cols-2 gap-6 flex-1 overflow-hidden">
        {/* Session 1 */}
        <div className="bg-slate-900 border border-slate-700/60 rounded-xl flex flex-col overflow-y-auto">
          <div className="bg-slate-950/80 p-4 border-b border-slate-700/60 sticky top-0 z-10">
            <div className="flex justify-between items-start">
              <div>
                <h3 className="text-lg font-bold text-slate-100">{s1.name}</h3>
                <p className="text-xs text-slate-400 font-mono mt-1">{s1.id} • {new Date(s1.date).toLocaleString()}</p>
              </div>
              <span className="px-2 py-1 bg-indigo-500/20 text-indigo-300 text-[10px] font-bold tracking-wider rounded border border-indigo-500/30">
                {s1.type}
              </span>
            </div>
          </div>
          <div className="p-5 space-y-6 text-sm">
            <div>
              <h4 className="text-xs font-bold text-slate-500 mb-2 border-b border-slate-800 pb-1">CLINICAL PROFILE</h4>
              <div className="grid grid-cols-2 gap-4 text-slate-300">
                <div><span className="text-slate-500 block text-[10px] uppercase">Age/Gender</span>{s1.age} / {s1.gender}</div>
                <div><span className="text-slate-500 block text-[10px] uppercase">Vitals</span>{s1.bloodPressure} | {s1.restingHr} BPM</div>
                <div className="col-span-2"><span className="text-slate-500 block text-[10px] uppercase">Medications</span>{s1.medications}</div>
              </div>
            </div>
            <div>
              <h4 className="text-xs font-bold text-slate-500 mb-2 border-b border-slate-800 pb-1">DIAGNOSTIC NOTES</h4>
              <p className="text-slate-300 leading-relaxed bg-slate-950/50 p-3 rounded-lg border border-slate-800/50">
                {s1.clinicalNotes}
              </p>
            </div>
            <div>
              <h4 className="text-xs font-bold text-slate-500 mb-2 border-b border-slate-800 pb-1">DIAGNOSTIC SNAPSHOT</h4>
              <div className="h-40 bg-slate-950/80 border border-slate-800 rounded-lg flex items-center justify-center relative overflow-hidden">
                <Brain className="w-16 h-16 text-slate-700/50" />
                <div className="absolute inset-0 clinical-grid opacity-30"></div>
                <div className="absolute bottom-2 left-2 text-[9px] text-slate-500 font-mono">SIMULATED SCANS ARCHIVED</div>
              </div>
            </div>
          </div>
        </div>

        {/* Session 2 */}
        <div className="bg-slate-900 border border-slate-700/60 rounded-xl flex flex-col overflow-y-auto">
          <div className="bg-slate-950/80 p-4 border-b border-slate-700/60 sticky top-0 z-10">
            <div className="flex justify-between items-start">
              <div>
                <h3 className="text-lg font-bold text-slate-100">{s2.name}</h3>
                <p className="text-xs text-slate-400 font-mono mt-1">{s2.id} • {new Date(s2.date).toLocaleString()}</p>
              </div>
              <span className="px-2 py-1 bg-emerald-500/20 text-emerald-300 text-[10px] font-bold tracking-wider rounded border border-emerald-500/30">
                {s2.type}
              </span>
            </div>
          </div>
          <div className="p-5 space-y-6 text-sm">
            <div>
              <h4 className="text-xs font-bold text-slate-500 mb-2 border-b border-slate-800 pb-1">CLINICAL PROFILE</h4>
              <div className="grid grid-cols-2 gap-4 text-slate-300">
                <div><span className="text-slate-500 block text-[10px] uppercase">Age/Gender</span>{s2.age} / {s2.gender}</div>
                <div><span className="text-slate-500 block text-[10px] uppercase">Vitals</span>{s2.bloodPressure} | {s2.restingHr} BPM</div>
                <div className="col-span-2"><span className="text-slate-500 block text-[10px] uppercase">Medications</span>{s2.medications}</div>
              </div>
            </div>
            <div>
              <h4 className="text-xs font-bold text-slate-500 mb-2 border-b border-slate-800 pb-1">DIAGNOSTIC NOTES</h4>
              <p className="text-slate-300 leading-relaxed bg-slate-950/50 p-3 rounded-lg border border-slate-800/50">
                {s2.clinicalNotes}
              </p>
            </div>
            <div>
              <h4 className="text-xs font-bold text-slate-500 mb-2 border-b border-slate-800 pb-1">DIAGNOSTIC SNAPSHOT</h4>
              <div className="h-40 bg-slate-950/80 border border-slate-800 rounded-lg flex items-center justify-center relative overflow-hidden">
                <Activity className="w-16 h-16 text-slate-700/50" />
                <div className="absolute inset-0 clinical-grid opacity-30"></div>
                <div className="absolute bottom-2 left-2 text-[9px] text-slate-500 font-mono">SIMULATED SCANS ARCHIVED</div>
              </div>
            </div>
          </div>
        </div>
      </div>

      {allSessions.length > 0 && (
        <div className="mt-6 h-56 bg-slate-900 border border-slate-700/60 rounded-xl p-4 shrink-0">
          <ScatterPlot 
            data={allSessions.map(s => ({ id: s.id, name: s.name, age: s.age, mmse: s.mmse }))} 
            highlightIds={sessions.map(s => s.id)} 
          />
        </div>
      )}
    </div>
  );
}
