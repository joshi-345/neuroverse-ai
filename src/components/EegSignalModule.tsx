import React, { useState, useEffect, useRef } from 'react';
import { Activity, Zap, Moon, Compass, ShieldAlert } from 'lucide-react';
import { EegStateId, EegStatePreset } from '../types';

export const EEG_PRESETS: Record<EegStateId, EegStatePreset> = {
  resting: {
    id: 'resting',
    name: 'Resting State (Eyes Closed)',
    description: 'Calm, relaxed mental state. Characterized by prominent, rhythmic posterior alpha rhythms.',
    dominantBands: ['Alpha (8-12 Hz)'],
    findings: 'Symmetric, well-regulated 10 Hz alpha wave activity over occipital and parietal channels. Normal resting awake EEG.',
    alpha: 55,
    beta: 20,
    theta: 15,
    delta: 10
  },
  seizure: {
    id: 'seizure',
    name: 'Epileptic Ictal Seizure',
    description: 'Generalized tonic-clonic epileptic discharge. Highly synchronized, high-voltage neural bursts.',
    dominantBands: ['Delta (0.5-4 Hz)', 'Theta (4-8 Hz)'],
    findings: 'Abrupt onset of high-amplitude generalized 3 Hz spike-and-wave complexes. Clear evidence of ictal paroxysmal activity.',
    alpha: 5,
    beta: 10,
    theta: 35,
    delta: 50
  },
  deepsleep: {
    id: 'deepsleep',
    name: 'Deep Sleep (N3 Stage)',
    description: 'Slow-wave sleep (SWS) critical for neural recovery and memory consolidation.',
    dominantBands: ['Delta (0.5-4 Hz)'],
    findings: 'High-voltage, slow delta waves (&gt;75 uV) dominant over frontal channels exceeding 20% of the epoch duration. Absent sleep spindles.',
    alpha: 10,
    beta: 5,
    theta: 25,
    delta: 60
  },
  highfocus: {
    id: 'highfocus',
    name: 'High Focus & Cognitive Load',
    description: 'Active concentration, logical reasoning, and processing complex sensory input.',
    dominantBands: ['Beta (12-30 Hz)'],
    findings: 'Low-voltage, high-frequency beta activity widespread. Occasional frontal gamma synchronization indicating complex problem-solving.',
    alpha: 15,
    beta: 65,
    theta: 12,
    delta: 8
  }
};

interface EegSignalModuleProps {
  activePresetId: EegStateId;
  onChangePreset: (presetId: EegStateId) => void;
}

export default function EegSignalModule({ activePresetId, onChangePreset }: EegSignalModuleProps) {
  const activePreset = EEG_PRESETS[activePresetId];
  const canvasRef = useRef<HTMLCanvasElement | null>(null);
  const animationRef = useRef<number | null>(null);
  const offsetRef = useRef<number>(0);

  // Animating the multi-channel EEG on canvas
  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext('2d');
    if (!ctx) return;

    const resizeCanvas = () => {
      canvas.width = canvas.parentElement?.clientWidth || 500;
      canvas.height = 240;
    };
    resizeCanvas();
    window.addEventListener('resize', resizeCanvas);

    const channels = ['Fp1-F3', 'C3-P3', 'Fp2-F4', 'C4-P4'];
    const numChannels = channels.length;

    const draw = () => {
      ctx.fillStyle = '#020617'; // slate-950
      ctx.fillRect(0, 0, canvas.width, canvas.height);

      // Draw horizontal grid lines
      ctx.strokeStyle = '#1e293b'; // slate-800
      ctx.lineWidth = 0.5;
      for (let i = 1; i < numChannels; i++) {
        const y = (canvas.height / numChannels) * i;
        ctx.beginPath();
        ctx.moveTo(0, y);
        ctx.lineTo(canvas.width, y);
        ctx.stroke();
      }

      // Draw standard time grid
      for (let x = 0; x < canvas.width; x += 60) {
        ctx.beginPath();
        ctx.moveTo(x, 0);
        ctx.lineTo(x, canvas.height);
        ctx.stroke();
      }

      // Draw waveforms
      ctx.lineWidth = 1.25;
      offsetRef.current += 1.5; // Controls scrolling speed

      for (let ch = 0; ch < numChannels; ch++) {
        const centerY = (canvas.height / numChannels) * ch + (canvas.height / numChannels) / 2;

        ctx.strokeStyle = ch % 2 === 0 ? '#60a5fa' : '#38bdf8'; // soft blue / cyan
        if (activePresetId === 'seizure') {
          ctx.strokeStyle = '#f87171'; // red for seizure spikes
        }

        ctx.beginPath();

        for (let x = 0; x < canvas.width; x++) {
          const t = (x + offsetRef.current) * 0.08;
          let y = 0;

          // Waveform math based on selected neurophysiological state
          if (activePresetId === 'resting') {
            // High alpha (10Hz) + tiny background noise
            y = Math.sin(t * 1.0) * 15 + Math.sin(t * 0.3) * 4 + Math.sin(t * 3.5) * 1.5;
          } else if (activePresetId === 'seizure') {
            // Spike-and-wave discharges: high amplitude, sharp spike followed by slow wave
            const spikeCycle = (t * 0.3) % Math.PI;
            const slowWave = Math.sin(t * 0.15) * 22;
            const sharpSpike = Math.pow(Math.sin(spikeCycle), 12) * -45;
            y = slowWave + sharpSpike + Math.random() * 4;
          } else if (activePresetId === 'deepsleep') {
            // Slow high-amplitude delta waves (1-2 Hz)
            y = Math.sin(t * 0.15) * 32 + Math.sin(t * 0.05) * 12 + Math.random() * 2;
          } else if (activePresetId === 'highfocus') {
            // High frequency, low amplitude beta/gamma waves (15-40 Hz)
            y = Math.sin(t * 3.2) * 4 + Math.sin(t * 1.8) * 3 + Math.random() * 3.5;
          }

          if (x === 0) {
            ctx.moveTo(x, centerY + y);
          } else {
            ctx.lineTo(x, centerY + y);
          }
        }
        ctx.stroke();

        // Channel labels
        ctx.fillStyle = '#94a3b8'; // slate-400
        ctx.font = '10px monospace';
        ctx.fillText(channels[ch], 8, (canvas.height / numChannels) * ch + 16);
      }

      animationRef.current = requestAnimationFrame(draw);
    };

    draw();

    return () => {
      window.removeEventListener('resize', resizeCanvas);
      if (animationRef.current) {
        cancelAnimationFrame(animationRef.current);
      }
    };
  }, [activePresetId]);

  return (
    <div className="bg-slate-950/80 border border-slate-800/90 rounded-2xl p-6 shadow-2xl flex flex-col h-full relative overflow-hidden backdrop-blur-md" id="eeg-waveform-explorer">
      {/* Header */}
      <div className="flex items-center justify-between border-b border-slate-800/80 pb-4 mb-4">
        <div className="flex items-center space-x-3">
          <div className="p-2 bg-blue-500/10 rounded-lg text-blue-400 border border-blue-500/20">
            <Activity className="w-6 h-6 animate-pulse" />
          </div>
          <div>
            <h2 className="text-lg font-bold tracking-tight font-display text-slate-100 uppercase">NeuroSignal EEG Analysis</h2>
            <p className="text-[10px] text-slate-400 font-mono">MODULE 02: MULTICHANNEL WAVEFORM SPECTRUM</p>
          </div>
        </div>
        <div className="flex items-center bg-slate-900/80 px-3 py-1.5 rounded text-[10px] font-mono border border-slate-800 text-slate-300 tracking-wider">
          <span className="w-2 h-2 rounded-full bg-cyan-500 mr-2 animate-ping"></span>
          10-20_SYSTEM_250HZ
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 flex-1">
        {/* Left column: Live signal streaming */}
        <div className="lg:col-span-8 flex flex-col justify-between bg-slate-950/50 p-4 rounded-xl border border-slate-800/60">
          <div className="flex items-center justify-between mb-2">
            <span className="text-[10px] font-mono text-slate-400 uppercase tracking-wider">Live EEG Telemetry Stream</span>
            {activePresetId === 'seizure' && (
              <span className="bg-red-500/10 text-red-400 text-[9px] font-mono px-2.5 py-0.5 rounded border border-red-500/30 animate-pulse flex items-center tracking-wide uppercase">
                <ShieldAlert className="w-3.5 h-3.5 mr-1" />
                Seizure Discharge Warning
              </span>
            )}
          </div>

          <div className="relative bg-slate-950 rounded-lg overflow-hidden border border-slate-900 flex-1 flex items-center justify-center">
            <canvas ref={canvasRef} className="w-full h-full block" />
          </div>

          <div className="flex items-center justify-between text-[9px] font-mono text-slate-500 mt-2 border-t border-slate-900/60 pt-2 uppercase tracking-wide">
            <span>Filter: LPF 0.5 - 70Hz</span>
            <span>Sweep Speed: 30 mm/s</span>
            <span>Calibration: 100 µV / 10 mm</span>
          </div>
        </div>

        {/* Right column: EEG analysis & preset controller */}
        <div className="lg:col-span-4 flex flex-col justify-between space-y-4">
          {/* Preset Selector */}
          <div className="space-y-2">
            <span className="text-[10px] font-mono text-slate-400 block uppercase tracking-wider">Select Signal Waveform Mode</span>
            <div className="grid grid-cols-1 gap-2">
              {(Object.keys(EEG_PRESETS) as EegStateId[]).map((id) => {
                const isSelected = activePresetId === id;
                return (
                  <button
                    key={id}
                    onClick={() => onChangePreset(id)}
                    className={`flex items-center space-x-3 p-2.5 rounded-lg border text-left transition-all cursor-pointer ${
                      isSelected
                        ? 'bg-blue-500/15 border-blue-500/50 text-white shadow font-bold'
                        : 'bg-slate-900/60 border-slate-800 hover:border-slate-700 text-slate-300'
                    }`}
                  >
                    <div className={`p-1.5 rounded-md ${isSelected ? 'bg-blue-500/20 text-blue-400' : 'bg-slate-950 text-slate-400'}`}>
                      {id === 'resting' && <Compass className="w-4 h-4" />}
                      {id === 'seizure' && <Zap className="w-4 h-4" />}
                      {id === 'deepsleep' && <Moon className="w-4 h-4" />}
                      {id === 'highfocus' && <Activity className="w-4 h-4" />}
                    </div>
                    <div className="flex-1 min-w-0">
                      <div className="text-[11px] font-mono uppercase tracking-wider font-semibold leading-tight">{EEG_PRESETS[id].name}</div>
                      <div className="text-[9px] text-slate-500 font-mono uppercase truncate mt-0.5">{EEG_PRESETS[id].dominantBands[0]}</div>
                    </div>
                  </button>
                );
              })}
            </div>
          </div>

          {/* Spectral Analysis */}
          <div className="bg-slate-900/40 p-4 rounded-xl border border-slate-800/80 space-y-3.5 flex-1 justify-center flex flex-col">
            <span className="text-[10px] font-mono text-slate-400 block uppercase tracking-wider">FFT Spectral Density (Power Band %)</span>
            
            <div className="space-y-2.5">
              {/* Delta */}
              <div className="space-y-1">
                <div className="flex justify-between text-[10px] font-mono text-slate-400">
                  <span>Delta (0.5 - 4 Hz) — Deep Sleep</span>
                  <span className="font-semibold text-slate-200">{activePreset.delta}%</span>
                </div>
                <div className="w-full bg-slate-900 rounded-full h-1.5 overflow-hidden">
                  <div 
                    className="bg-indigo-500 h-1.5 rounded-full transition-all duration-500" 
                    style={{ width: `${activePreset.delta}%` }}
                  ></div>
                </div>
              </div>

              {/* Theta */}
              <div className="space-y-1">
                <div className="flex justify-between text-[10px] font-mono text-slate-400">
                  <span>Theta (4 - 8 Hz) — Light Sleep / Meditation</span>
                  <span className="font-semibold text-slate-200">{activePreset.theta}%</span>
                </div>
                <div className="w-full bg-slate-900 rounded-full h-1.5 overflow-hidden">
                  <div 
                    className="bg-cyan-500 h-1.5 rounded-full transition-all duration-500" 
                    style={{ width: `${activePreset.theta}%` }}
                  ></div>
                </div>
              </div>

              {/* Alpha */}
              <div className="space-y-1">
                <div className="flex justify-between text-[10px] font-mono text-slate-400">
                  <span>Alpha (8 - 12 Hz) — Relaxation</span>
                  <span className="font-semibold text-slate-200">{activePreset.alpha}%</span>
                </div>
                <div className="w-full bg-slate-900 rounded-full h-1.5 overflow-hidden">
                  <div 
                    className="bg-emerald-500 h-1.5 rounded-full transition-all duration-500" 
                    style={{ width: `${activePreset.alpha}%` }}
                  ></div>
                </div>
              </div>

              {/* Beta */}
              <div className="space-y-1">
                <div className="flex justify-between text-[10px] font-mono text-slate-400">
                  <span>Beta (12 - 30 Hz) — Stress / Focus</span>
                  <span className="font-semibold text-slate-200">{activePreset.beta}%</span>
                </div>
                <div className="w-full bg-slate-900 rounded-full h-1.5 overflow-hidden">
                  <div 
                    className="bg-rose-500 h-1.5 rounded-full transition-all duration-500" 
                    style={{ width: `${activePreset.beta}%` }}
                  ></div>
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
