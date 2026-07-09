import React from 'react';
import { Smile, Target, HelpCircle, Activity, Play } from 'lucide-react';
import { StressEmotionState } from '../types';

export const SIMULATION_SCENARIOS = {
  resting: {
    id: 'resting',
    name: 'Resting Baseline',
    description: 'Patient is sitting comfortably with eyes open, listening to soft white noise.',
    state: {
      valence: 0.25,
      arousal: -0.2,
      stressIndex: 25,
      attentionLevel: 45,
      fatigueIndex: 30,
      emotionalState: 'Calm'
    } as StressEmotionState
  },
  stroop: {
    id: 'stroop',
    name: 'Stroop Color Test',
    description: 'Cognitive interference stress test matching word colors with semantic names under time pressure.',
    state: {
      valence: -0.55,
      arousal: 0.65,
      stressIndex: 78,
      attentionLevel: 85,
      fatigueIndex: 45,
      emotionalState: 'Anxious'
    } as StressEmotionState
  },
  meditation: {
    id: 'meditation',
    name: 'Guided Breathwork',
    description: 'Slow diaphragmatic breathing exercises focused on stimulating the parasympathetic vagal nerve.',
    state: {
      valence: 0.75,
      arousal: -0.6,
      stressIndex: 12,
      attentionLevel: 60,
      fatigueIndex: 15,
      emotionalState: 'Calm'
    } as StressEmotionState
  },
  math: {
    id: 'math',
    name: 'Mental Arithmetic Task',
    description: 'Rapid serial subtractions of 7 from 1000 under constant audio-visual pace indicators.',
    state: {
      valence: -0.15,
      arousal: 0.45,
      stressIndex: 58,
      attentionLevel: 92,
      fatigueIndex: 65,
      emotionalState: 'Excited'
    } as StressEmotionState
  }
};

type ScenarioId = 'resting' | 'stroop' | 'meditation' | 'math';

interface StressEmotionModuleProps {
  activeScenario: ScenarioId;
  onChangeScenario: (scenario: ScenarioId) => void;
}

export default function StressEmotionModule({ activeScenario, onChangeScenario }: StressEmotionModuleProps) {
  const current = SIMULATION_SCENARIOS[activeScenario];
  const { valence, arousal, stressIndex, attentionLevel, fatigueIndex, emotionalState } = current.state;

  // Convert Valence-Arousal (-1 to 1) to percentage coordinates for 2D plot (0% to 100%)
  const posX = ((valence + 1) / 2) * 100;
  const posY = ((1 - arousal) / 2) * 100; // Invert Y so high arousal is at the top

  return (
    <div className="bg-slate-950/80 border border-slate-800/90 rounded-2xl p-6 shadow-2xl flex flex-col h-full relative overflow-hidden backdrop-blur-md" id="stress-emotion-detector-module">
      {/* Header */}
      <div className="flex items-center justify-between border-b border-slate-800/80 pb-4 mb-4">
        <div className="flex items-center space-x-3">
          <div className="p-2 bg-emerald-500/10 rounded-lg text-emerald-400 border border-emerald-500/20">
            <Smile className="w-6 h-6" />
          </div>
          <div>
            <h2 className="text-lg font-bold tracking-tight font-display text-slate-100 uppercase">Affective Analytics & Stress</h2>
            <p className="text-[10px] text-slate-400 font-mono">MODULE 03: MENTAL STRESS & EMOTION COGNITION</p>
          </div>
        </div>
        <div className="flex items-center bg-slate-900/80 px-3 py-1.5 rounded text-[10px] font-mono border border-slate-800 text-slate-300 tracking-wider">
          <span className="w-2 h-2 rounded-full bg-emerald-500 mr-2 animate-pulse"></span>
          GALVANIC_EEG_FUSION
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 flex-1">
        {/* Left: 2D Circumplex Model Grid */}
        <div className="lg:col-span-6 flex flex-col justify-between bg-slate-950/50 p-4 rounded-xl border border-slate-800/60">
          <span className="text-[10px] font-mono text-slate-400 uppercase mb-2 tracking-wider">Russell Circumplex Affect Map</span>

          <div className="relative aspect-square max-w-[280px] mx-auto w-full border border-slate-800/80 bg-slate-950/90 rounded-xl overflow-hidden">
            {/* Axes */}
            <div className="absolute inset-0 flex items-center justify-center pointer-events-none">
              {/* Horizontal axis (Valence) */}
              <div className="w-full border-t border-slate-800/60"></div>
              {/* Vertical axis (Arousal) */}
              <div className="h-full border-l border-slate-800/60 absolute"></div>
            </div>

            {/* Quadrant labels */}
            <div className="absolute top-2 left-2 text-[8px] font-mono text-rose-400/80 font-bold uppercase tracking-wider">
              Stressed / Anxious
            </div>
            <div className="absolute top-2 right-2 text-[8px] font-mono text-amber-400/80 font-bold uppercase tracking-wider text-right">
              Happy / Excited
            </div>
            <div className="absolute bottom-2 left-2 text-[8px] font-mono text-indigo-400/80 font-bold uppercase tracking-wider">
              Fatigued / Calm
            </div>
            <div className="absolute bottom-2 right-2 text-[8px] font-mono text-emerald-400/80 font-bold uppercase tracking-wider text-right">
              Relaxed / Serene
            </div>

            {/* Axis labels */}
            <div className="absolute left-1/2 -translate-x-1/2 top-1 text-[7px] font-mono text-slate-500 uppercase tracking-wider">
              + Arousal (Excited)
            </div>
            <div className="absolute left-1/2 -translate-x-1/2 bottom-1 text-[7px] font-mono text-slate-500 uppercase tracking-wider">
              - Arousal (Sleepy)
            </div>
            <div className="absolute left-1 -translate-y-1/2 top-1/2 text-[7px] font-mono text-slate-500 uppercase rotate-90 origin-left tracking-wider">
              - Valence (Unpleasant)
            </div>
            <div className="absolute right-1 -translate-y-1/2 top-1/2 text-[7px] font-mono text-slate-500 uppercase -rotate-90 origin-right tracking-wider">
              + Valence (Pleasant)
            </div>

            {/* Plotted state point */}
            <div 
              className="absolute w-4 h-4 bg-emerald-400 rounded-full border-2 border-slate-950 shadow-lg shadow-emerald-500/50 -translate-x-1/2 -translate-y-1/2 transition-all duration-700 ease-out"
              style={{ left: `${posX}%`, top: `${posY}%` }}
            >
              <span className="absolute -inset-2 rounded-full border border-emerald-400/60 animate-ping"></span>
            </div>
          </div>

          <div className="flex items-center justify-between text-[9px] font-mono text-slate-500 mt-2 border-t border-slate-900/60 pt-2 uppercase tracking-wide">
            <span>Valence: {valence.toFixed(2)}</span>
            <span>Arousal: {arousal.toFixed(2)}</span>
          </div>
        </div>

        {/* Right: Metrics & Test Selector */}
        <div className="lg:col-span-6 flex flex-col justify-between space-y-4">
          {/* Task stimulator selectors */}
          <div className="space-y-2">
            <span className="text-[10px] font-mono text-slate-400 block uppercase tracking-wider">Simulate Affective Stimulation</span>
            <div className="grid grid-cols-2 gap-2">
              {(Object.keys(SIMULATION_SCENARIOS) as ScenarioId[]).map((id) => (
                <button
                  key={id}
                  onClick={() => onChangeScenario(id)}
                  className={`text-left p-2.5 rounded-lg border transition-all text-xs cursor-pointer flex flex-col justify-between ${
                    activeScenario === id
                      ? 'bg-emerald-500/15 border-emerald-500/50 text-white shadow font-bold'
                      : 'bg-slate-900/60 border-slate-800 hover:border-slate-700 text-slate-300'
                  }`}
                >
                  <div className="flex items-center justify-between w-full">
                    <span className="font-semibold uppercase text-[10px] font-mono tracking-wider">{SIMULATION_SCENARIOS[id].name}</span>
                    <Play className={`w-3 h-3 ${activeScenario === id ? 'text-emerald-400' : 'text-slate-500'}`} />
                  </div>
                  <span className="text-[9px] text-slate-500 truncate mt-1 w-full block uppercase font-mono">{SIMULATION_SCENARIOS[id].description}</span>
                </button>
              ))}
            </div>
          </div>

          {/* Physiological Readings Indicators */}
          <div className="bg-slate-900/40 p-4 rounded-xl border border-slate-800/80 space-y-4 flex-1 justify-center flex flex-col">
            <div className="flex justify-between items-center border-b border-slate-800/60 pb-2">
              <span className="text-[9px] font-mono text-slate-500 uppercase tracking-wider">Physiological Indices</span>
              <span className="bg-emerald-500/10 border border-emerald-500/30 text-emerald-400 font-mono text-[9px] px-2.5 py-0.5 rounded uppercase tracking-wide font-bold">
                State: {emotionalState}
              </span>
            </div>

            <div className="grid grid-cols-3 gap-3">
              {/* Stress Index */}
              <div className="bg-slate-950 p-3 rounded border border-slate-800/60 text-center space-y-1">
                <span className="text-[9px] font-mono text-slate-500 block uppercase tracking-wider">STRESS INDEX</span>
                <span className={`text-base font-mono font-extrabold block ${stressIndex > 60 ? 'text-rose-400' : stressIndex > 30 ? 'text-amber-400' : 'text-emerald-400'}`}>
                  {stressIndex}%
                </span>
                <div className="w-full bg-slate-900 h-1 rounded-full overflow-hidden">
                  <div 
                    className={`h-full rounded-full ${stressIndex > 60 ? 'bg-rose-500' : stressIndex > 30 ? 'bg-amber-500' : 'bg-emerald-500'}`}
                    style={{ width: `${stressIndex}%` }}
                  ></div>
                </div>
              </div>

              {/* Attention Level */}
              <div className="bg-slate-950 p-3 rounded border border-slate-800/60 text-center space-y-1">
                <span className="text-[9px] font-mono text-slate-500 block uppercase tracking-wider">ATTENTION</span>
                <span className="text-base font-mono font-extrabold text-cyan-400 block">{attentionLevel}%</span>
                <div className="w-full bg-slate-900 h-1 rounded-full overflow-hidden">
                  <div 
                    className="bg-cyan-500 h-full rounded-full"
                    style={{ width: `${attentionLevel}%` }}
                  ></div>
                </div>
              </div>

              {/* Fatigue Index */}
              <div className="bg-slate-950 p-3 rounded border border-slate-800/60 text-center space-y-1">
                <span className="text-[9px] font-mono text-slate-500 block uppercase tracking-wider">FATIGUE INDEX</span>
                <span className="text-base font-mono font-extrabold text-indigo-400 block">{fatigueIndex}%</span>
                <div className="w-full bg-slate-900 h-1 rounded-full overflow-hidden">
                  <div 
                    className="bg-indigo-500 h-full rounded-full"
                    style={{ width: `${fatigueIndex}%` }}
                  ></div>
                </div>
              </div>
            </div>

            <p className="text-[11px] text-slate-400 italic leading-relaxed font-sans bg-slate-950/40 p-2 rounded border border-slate-900/60">
              {current.description}
            </p>
          </div>
        </div>
      </div>
    </div>
  );
}
