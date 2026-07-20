import React, { useState, useEffect, useRef } from 'react';
import { Cpu } from 'lucide-react';
import { SpikingNeuralMetrics } from '../types';
import ModulePanel from './ui/ModulePanel';
import ModuleHeader from './ui/ModuleHeader';
import ClinicalSafetyBanner from './ui/ClinicalSafetyBanner';

interface Neuron {
  x: number;
  y: number;
  id: number;
  spikeTime: number; // last spike timestamp
  connections: number[]; // index of connected neurons
  charge: number; // current membrane potential (0-100 mV)
}

export default function SpikingNeuralModule() {
  const [isAbnormal, setIsAbnormal] = useState(false);
  const canvasRef = useRef<HTMLCanvasElement | null>(null);
  const animationRef = useRef<number | null>(null);
  const neuronsRef = useRef<Neuron[]>([]);
  const [acknowledged, setAcknowledged] = useState(false);
  const [modelStatus] = useState({ name: 'Spiking neural emulator', version: 'not connected', detail: 'No versioned neural inference endpoint mounted' });

  const metrics: SpikingNeuralMetrics = {
    firingRateHz: 0,
    burstRatio: 0,
    syncIndex: 0,
    isAbnormal: false,
    neuronCount: 0
  };

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext('2d');
    if (!ctx) return;

    const resizeCanvas = () => {
      canvas.width = canvas.parentElement?.clientWidth || 400;
      canvas.height = 240;
    };
    resizeCanvas();

    const count = 32;
    const neurons: Neuron[] = [];
    for (let i = 0; i < count; i++) {
      neurons.push({
        id: i,
        x: 20 + (i % 8) * 40,
        y: 20 + Math.floor(i / 8) * 40,
        spikeTime: 0,
        connections: [],
        charge: 20
      });
    }

    // Connect close neighbors
    for (let i = 0; i < count; i++) {
      const current = neurons[i];
      // Find 2-3 closest neurons and connect
      const distances = neurons
        .map((n, idx) => ({ idx, dist: Math.hypot(n.x - current.x, n.y - current.y) }))
        .filter(d => d.idx !== i)
        .sort((a, b) => a.dist - b.dist);
      
      // Connect to the 2 closest
      current.connections.push(distances[0].idx);
      current.connections.push(distances[1].idx);
    }

    neuronsRef.current = neurons;

    let tick = 0;

    const animate = () => {
      ctx.fillStyle = '#020617'; // slate-950
      ctx.fillRect(0, 0, canvas.width, canvas.height);
      tick++;

      const nList = neuronsRef.current;

      // Draw synapse connections
      ctx.lineWidth = 0.5;
      for (let i = 0; i < nList.length; i++) {
        const source = nList[i];
        for (const targetIdx of source.connections) {
          const target = nList[targetIdx];
          
          ctx.strokeStyle = '#334155';
          ctx.beginPath();
          ctx.moveTo(source.x, source.y);
          ctx.lineTo(target.x, target.y);
          ctx.stroke();

          // Spiking propagation signal traveling along synapse path
          if (isAbnormal && tick % 10 === 0) {
            // synchronous pulses
            ctx.fillStyle = '#f87171';
            ctx.beginPath();
            ctx.arc(source.x + (target.x - source.x) * 0.5, source.y + (target.y - source.y) * 0.5, 2, 0, Math.PI * 2);
            ctx.fill();
          }
        }
      }

for (let i = 0; i < nList.length; i++) {
          const n = nList[i];
          n.charge = Math.max(0, n.charge - 0.5);
          const isSpiking = (tick - n.spikeTime) < 4;
          const color = isSpiking ? '#64748b' : '#0f172a';

        ctx.fillStyle = color;
        ctx.beginPath();
        ctx.arc(n.x, n.y, isSpiking ? 7 : 4, 0, Math.PI * 2);
        ctx.fill();

        if (isSpiking) {
          ctx.strokeStyle = isAbnormal ? 'rgba(239, 68, 68, 0.4)' : 'rgba(16, 185, 129, 0.4)';
          ctx.lineWidth = 1.5;
          ctx.beginPath();
          ctx.arc(n.x, n.y, 14, 0, Math.PI * 2);
          ctx.stroke();
        }
      }

      animationRef.current = requestAnimationFrame(animate);
    };

    animate();

    return () => {
      if (animationRef.current) {
        cancelAnimationFrame(animationRef.current);
      }
    };
  }, [isAbnormal]);

  return (
    <ModulePanel id="neural-signal-analytics">
      <ModuleHeader
        icon={<Cpu className="w-6 h-6" />}
        iconAccent="rose"
        title="Neural Cellular Analytics"
        subtitle="MODULE 06: MICRO-SYNAPTIC SPIKING NEURAL GRID"
        statusLabel="SPIKING_SIM_32_NEURONS"
        statusDotColor="rose"
      />

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 flex-1">
        <div className="lg:col-span-12">
          <ClinicalSafetyBanner
            modelName={modelStatus.name}
            modelVersion={modelStatus.version}
            status={modelStatus.detail}
            uncertainty="Neural firing metrics are informational only and are not used for diagnosis."
            abstention="No clinical interpretation or intervention is derived from this view."
            showAcknowledgement
            acknowledged={acknowledged}
            onAcknowledgementChange={setAcknowledged}
          />
        </div>
        {/* Left Column: Cellular firing network */}
        <div className="lg:col-span-7 flex flex-col justify-between bg-slate-950/50 p-4 rounded-xl border border-slate-800/60">
          <div className="flex items-center justify-between mb-2">
            <span className="text-[10px] font-mono text-slate-400 uppercase tracking-wider">Live Action Potential Propagation</span>
            <div className="text-[9px] font-mono px-3 py-1.5 rounded border border-slate-800 bg-slate-900/60 text-slate-400 uppercase tracking-wider">
              Model unavailable
            </div>
          </div>

          <div className="relative bg-slate-950 rounded-lg overflow-hidden border border-slate-900 flex-1 min-h-[180px] flex items-center justify-center">
            <canvas ref={canvasRef} className="w-full h-full block" />
          </div>
        </div>

        {/* Right Column: Signal Analytics stats */}
        <div className="lg:col-span-5 flex flex-col justify-between space-y-4">
          <div className="bg-slate-900/40 p-4 rounded-xl border border-slate-800/80 space-y-3.5 flex-1 justify-center flex flex-col">
            <span className="text-[10px] font-mono text-slate-400 block uppercase tracking-wider border-b border-slate-800/80 pb-1.5">Spike Train Statistical Metrics</span>

            <div className="grid grid-cols-2 gap-3 text-xs font-mono">
              <div className="bg-slate-950 p-2.5 rounded border border-slate-800/60">
                <span className="text-slate-500 text-[9px] block tracking-wider uppercase">MEAN FIRING RATE</span>
                <span className={`font-extrabold text-sm ${isAbnormal ? 'text-rose-400' : 'text-emerald-400'}`}>
                  {metrics.firingRateHz} Hz
                </span>
              </div>
              <div className="bg-slate-950 p-2.5 rounded border border-slate-800/60">
                <span className="text-slate-500 text-[9px] block tracking-wider uppercase">SYNCHRONIZATION INDEX</span>
                <span className={`font-extrabold text-sm ${isAbnormal ? 'text-rose-400' : 'text-emerald-400'}`}>
                  {(metrics.syncIndex).toFixed(2)}
                </span>
              </div>
              <div className="bg-slate-950 p-2.5 rounded border border-slate-800/60">
                <span className="text-slate-500 text-[9px] block tracking-wider uppercase">BURST-TO-SPIKE RATIO</span>
                <span className={`font-extrabold text-sm ${isAbnormal ? 'text-rose-400' : 'text-emerald-400'}`}>
                  {metrics.burstRatio}%
                </span>
              </div>
              <div className="bg-slate-950 p-2.5 rounded border border-slate-800/60">
                <span className="text-slate-500 text-[9px] block tracking-wider uppercase">PLASTICITY STATE</span>
                <span className="font-extrabold text-slate-200 text-xs">Active LTP</span>
              </div>
            </div>

            <div className="bg-slate-950/60 p-3 rounded text-[11px] text-slate-300 leading-relaxed border border-slate-800/80 font-sans">
              The neural metrics panel is intentionally disconnected from live inference until a versioned backend endpoint is available.
            </div>
          </div>
        </div>
      </div>
    </ModulePanel>
  );
}
