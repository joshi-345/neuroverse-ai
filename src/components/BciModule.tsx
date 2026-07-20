import React, { useState, useEffect } from 'react';
import { Compass, RefreshCw } from 'lucide-react';
import { BciImageryType, BciState } from '../types';
import ModulePanel from './ui/ModulePanel';
import ModuleHeader from './ui/ModuleHeader';
import ClinicalSafetyBanner from './ui/ClinicalSafetyBanner';

export default function BciModule() {
  const [bci, setBci] = useState<BciState>({
    currentImagery: 'neutral',
    decodedCommand: 'neutral',
    confidence: 0,
    cursorPosition: { x: 50, y: 50 },
    signalToNoiseRatioDb: 0,
    successRate: 0
  });

  const [isAutoLoop, setIsAutoLoop] = useState(false);
  const [targetPos, setTargetPos] = useState({ x: 80, y: 25 });
  const [acknowledged, setAcknowledged] = useState(false);
  const [modelStatus] = useState({ name: 'CSP decoder', version: 'not connected', detail: 'No versioned BCI inference endpoint mounted' });

  const moveTarget = () => {
    const rx = Math.floor(Math.random() * 60) + 20;
    const ry = Math.floor(Math.random() * 60) + 20;
    setTargetPos({ x: rx, y: ry });
  };

  const executeImagery = (type: BciImageryType) => {
    let dx = 0;
    let dy = 0;

    if (type === 'left_hand') dx = -8;
    if (type === 'right_hand') dx = 8;
    if (type === 'tongue') dy = -8;
    if (type === 'feet') dy = 8;

    setBci(prev => {
      const nextX = Math.max(5, Math.min(95, prev.cursorPosition.x + dx));
      const nextY = Math.max(5, Math.min(95, prev.cursorPosition.y + dy));

      return {
        ...prev,
        currentImagery: type,
        decodedCommand: 'neutral',
        confidence: 0,
        cursorPosition: { x: nextX, y: nextY },
        signalToNoiseRatioDb: 0,
        successRate: 0
      };
    });

    const dist = Math.sqrt(
      Math.pow(bci.cursorPosition.x + dx - targetPos.x, 2) +
      Math.pow(bci.cursorPosition.y + dy - targetPos.y, 2)
    );
    if (dist < 10) {
      moveTarget();
    }
  };

  useEffect(() => {
    if (!isAutoLoop) return;

    const timer = setInterval(() => {
      const xDiff = targetPos.x - bci.cursorPosition.x;
      const yDiff = targetPos.y - bci.cursorPosition.y;

      let chosen: BciImageryType = 'neutral';
      if (Math.abs(xDiff) > Math.abs(yDiff)) {
        chosen = xDiff > 0 ? 'right_hand' : 'left_hand';
      } else {
        chosen = yDiff > 0 ? 'feet' : 'tongue';
      }

      executeImagery(chosen);
    }, 750);

    return () => clearInterval(timer);
  }, [isAutoLoop, targetPos, bci.cursorPosition]);

  return (
    <ModulePanel id="bci-simulation-module">
      <ModuleHeader
        icon={<Compass className="w-6 h-6 animate-spin" style={{ animationDuration: '6s' }} />}
        iconAccent="indigo"
        title="Brain-Computer Interface"
        subtitle="MODULE 05: MOTOR IMAGERY VIRTUAL TARGETING"
        statusLabel="CSP_DECODER_READY"
        statusDotColor="indigo"
      />

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 flex-1">
        <div className="lg:col-span-12">
          <ClinicalSafetyBanner
            modelName={modelStatus.name}
            modelVersion={modelStatus.version}
            status={modelStatus.detail}
            uncertainty="BCI decoded intent is not presented as a clinical command or control signal."
            abstention="No actuation or treatment action is enabled from this module."
            showAcknowledgement
            acknowledged={acknowledged}
            onAcknowledgementChange={setAcknowledged}
          />
        </div>
        {/* Left column: Joystick arena */}
        <div className="lg:col-span-7 flex flex-col justify-between bg-slate-950/50 p-4 rounded-xl border border-slate-800/60">
          <div className="flex items-center justify-between mb-2">
            <span className="text-[10px] font-mono text-slate-400 uppercase tracking-wider">2D Assistive Target Grid</span>
            <button 
              onClick={moveTarget} 
              className="text-slate-400 hover:text-slate-200 text-[10px] font-mono flex items-center gap-1 bg-slate-900 px-2 py-1 rounded border border-slate-800 cursor-pointer"
            >
              <RefreshCw className="w-3 h-3" /> Re-target
            </button>
          </div>

          {/* Interactive BCI Grid */}
          <div className="relative aspect-square max-w-[260px] mx-auto w-full bg-slate-950 rounded-xl border-2 border-slate-800/80 overflow-hidden">
            {/* Grid coordinate markers */}
            <div className="absolute inset-0 grid grid-cols-4 grid-rows-4 pointer-events-none opacity-5">
              {Array.from({ length: 16 }).map((_, i) => (
                <div key={i} className="border border-slate-100"></div>
              ))}
            </div>

            {/* Target Coordinate Dot */}
            <div 
              className="absolute w-6 h-6 bg-rose-500/20 border border-rose-500 rounded-full flex items-center justify-center -translate-x-1/2 -translate-y-1/2 transition-all duration-300"
              style={{ left: `${targetPos.x}%`, top: `${targetPos.y}%` }}
            >
              <span className="w-2 h-2 bg-rose-500 rounded-full animate-ping absolute"></span>
              <span className="w-1.5 h-1.5 bg-rose-500 rounded-full"></span>
            </div>

            {/* Controlled BCI Cursor Dot */}
            <div 
              className="absolute w-8 h-8 bg-indigo-500/30 border border-indigo-400 rounded-full flex items-center justify-center -translate-x-1/2 -translate-y-1/2 transition-all duration-300"
              style={{ left: `${bci.cursorPosition.x}%`, top: `${bci.cursorPosition.y}%` }}
            >
              <div className="w-3 h-3 bg-indigo-400 rounded-full relative">
                <span className="absolute inset-0 bg-indigo-400 rounded-full animate-ping opacity-60"></span>
              </div>
            </div>
          </div>

          <div className="flex justify-between items-center mt-3 text-[9px] font-mono text-slate-500 uppercase tracking-wide">
            <span>Coordinates: X:{Math.round(bci.cursorPosition.x)}% Y:{Math.round(bci.cursorPosition.y)}%</span>
            <span>Target: X:{targetPos.x}% Y:{targetPos.y}%</span>
          </div>
        </div>

        {/* Right column: BCI command console */}
        <div className="lg:col-span-5 flex flex-col justify-between space-y-4">
          
          {/* Active Imagery triggers */}
          <div className="space-y-2">
            <div className="flex justify-between items-center">
              <span className="text-[10px] font-mono text-slate-400 uppercase tracking-wider">Trigger Motor Imagery</span>
              <label className="text-[10px] font-mono text-indigo-400 cursor-pointer flex items-center gap-1.5 select-none uppercase tracking-wide">
                <input 
                  type="checkbox" checked={isAutoLoop} 
                  onChange={(e) => setIsAutoLoop(e.target.checked)}
                  className="rounded bg-slate-900 border-slate-800 text-indigo-500 focus:ring-0 cursor-pointer" 
                />
                Closed-Loop Dec.
              </label>
            </div>

            <div className="grid grid-cols-2 gap-2 text-xs font-mono">
              <button 
                onClick={() => executeImagery('tongue')}
                className="py-2 px-3 bg-slate-900/60 hover:bg-slate-800 text-slate-300 rounded border border-slate-800 hover:border-slate-700 active:scale-95 transition-all text-center cursor-pointer uppercase text-[10px] font-semibold"
              >
                ▲ Tongue (Up)
              </button>
              <button 
                onClick={() => executeImagery('feet')}
                className="py-2 px-3 bg-slate-900/60 hover:bg-slate-800 text-slate-300 rounded border border-slate-800 hover:border-slate-700 active:scale-95 transition-all text-center cursor-pointer uppercase text-[10px] font-semibold"
              >
                ▼ Feet (Down)
              </button>
              <button 
                onClick={() => executeImagery('left_hand')}
                className="py-2 px-3 bg-slate-900/60 hover:bg-slate-800 text-slate-300 rounded border border-slate-800 hover:border-slate-700 active:scale-95 transition-all text-center cursor-pointer uppercase text-[10px] font-semibold"
              >
                ◀ Left Hand
              </button>
              <button 
                onClick={() => executeImagery('right_hand')}
                className="py-2 px-3 bg-slate-900/60 hover:bg-slate-800 text-slate-300 rounded border border-slate-800 hover:border-slate-700 active:scale-95 transition-all text-center cursor-pointer uppercase text-[10px] font-semibold"
              >
                ▶ Right Hand
              </button>
            </div>
          </div>

          {/* Decoding Metrics */}
          <div className="bg-slate-900/40 p-4 rounded-xl border border-slate-800/80 space-y-3.5 flex-1 justify-center flex flex-col">
            <span className="text-[10px] font-mono text-slate-400 block uppercase tracking-wider border-b border-slate-800/80 pb-1.5">BCI EEG Signal Decoders</span>

            <div className="space-y-2 text-[10px] font-mono">
              <div className="flex justify-between border-b border-slate-900/40 pb-1.5">
                <span className="text-slate-500">IMAGINED:</span>
                <span className="text-indigo-400 font-bold uppercase">{bci.currentImagery}</span>
              </div>
              <div className="flex justify-between border-b border-slate-900/40 pb-1.5">
                <span className="text-slate-500">DECODED COMMAND:</span>
                <span className="text-amber-400 font-bold uppercase">Not available</span>
              </div>
              <div className="flex justify-between border-b border-slate-900/40 pb-1.5">
                <span className="text-slate-500">DECODER CONFIDENCE:</span>
                <span className="text-slate-200 font-bold">Not available</span>
              </div>
              <div className="flex justify-between border-b border-slate-900/40 pb-1.5">
                <span className="text-slate-500">SIGNAL-TO-NOISE RATIO:</span>
                <span className="text-slate-200 font-bold">Not available</span>
              </div>
              <div className="flex justify-between">
                <span className="text-slate-500">TOTAL BCI ACCURACY:</span>
                <span className="text-indigo-400 font-bold">Not available</span>
              </div>
              <div className="rounded border border-slate-800 bg-slate-950/60 px-2 py-2 mt-2 text-[9px] font-mono text-slate-400 uppercase tracking-wider">
                <div>Model: {modelStatus.name}</div>
                <div>Version: {modelStatus.version}</div>
                <div className="mt-1 normal-case tracking-normal text-slate-500">{modelStatus.detail}</div>
              </div>
            </div>
          </div>
        </div>
      </div>
    </ModulePanel>
  );
}
