import React, { useState, useEffect, useRef } from 'react';
import { Activity, ShieldAlert, Zap, Cpu } from 'lucide-react';
import { SpikingNeuralMetrics } from '../types';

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
  
  // Simulated stats
  const metrics: SpikingNeuralMetrics = isAbnormal
    ? { firingRateHz: 92, burstRatio: 85, syncIndex: 0.94, isAbnormal: true, neuronCount: 32 }
    : { firingRateHz: 18, burstRatio: 4, syncIndex: 0.11, isAbnormal: false, neuronCount: 32 };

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

    // Initialize 32 neurons with random coordinates and random synapses
    const count = 32;
    const neurons: Neuron[] = [];
    for (let i = 0; i < count; i++) {
      neurons.push({
        id: i,
        x: Math.random() * (canvas.width - 40) + 20,
        y: Math.random() * (canvas.height - 40) + 20,
        spikeTime: 0,
        connections: [],
        charge: Math.random() * 50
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
          
          // Draw synapses glowing based on activity
          ctx.strokeStyle = isAbnormal ? '#ef4444' : '#1e293b'; // red or slate-800
          if (!isAbnormal) {
            // Slight gradient for active firing paths
            const isActive = Math.random() < 0.05;
            ctx.strokeStyle = isActive ? '#10b981' : '#334155';
          }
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

      // Update membrane potentials & draw cells
      for (let i = 0; i < nList.length; i++) {
        const n = nList[i];
        
        // Simulating voltage charge build up
        if (isAbnormal) {
          // Synchronous periodic discharge
          const wave = Math.sin(tick * 0.15);
          if (wave > 0.8) {
            n.charge = 100; // Trigger spike!
            n.spikeTime = tick;
          } else {
            n.charge = Math.max(0, wave * 60 + 30);
          }
        } else {
          // Asynchronous resting state
          n.charge += Math.random() * 3;
          if (n.charge > 95) {
            n.charge = 0;
            n.spikeTime = tick; // Spike!
          }
        }

        // Draw neuron cell body
        const isSpiking = (tick - n.spikeTime) < 4;
        const color = isAbnormal 
          ? (isSpiking ? '#f87171' : '#be123c') 
          : (isSpiking ? '#34d399' : '#047857'); // bright/dark red or bright/dark green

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
    <div className="bg-slate-950/80 border border-slate-800/90 rounded-2xl p-6 shadow-2xl flex flex-col h-full relative overflow-hidden backdrop-blur-md" id="neural-signal-analytics">
      {/* Header */}
      <div className="flex items-center justify-between border-b border-slate-800/80 pb-4 mb-4">
        <div className="flex items-center space-x-3">
          <div className="p-2 bg-rose-500/10 rounded-lg text-rose-400 border border-rose-500/20">
            <Cpu className="w-6 h-6" />
          </div>
          <div>
            <h2 className="text-lg font-bold tracking-tight font-display text-slate-100 uppercase">Neural Cellular Analytics</h2>
            <p className="text-[10px] text-slate-400 font-mono">MODULE 06: MICRO-SYNAPTIC SPIKING NEURAL GRID</p>
          </div>
        </div>
        <div className="flex items-center bg-slate-900/80 px-3 py-1.5 rounded text-[10px] font-mono border border-slate-800 text-slate-300 tracking-wider">
          <span className="w-2 h-2 rounded-full bg-rose-500 mr-2 animate-pulse"></span>
          SPIKING_SIM_32_NEURONS
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 flex-1">
        {/* Left Column: Cellular firing network */}
        <div className="lg:col-span-7 flex flex-col justify-between bg-slate-950/50 p-4 rounded-xl border border-slate-800/60">
          <div className="flex items-center justify-between mb-2">
            <span className="text-[10px] font-mono text-slate-400 uppercase tracking-wider">Live Action Potential Propagation</span>
            <button 
              onClick={() => setIsAbnormal(!isAbnormal)}
              className={`text-[9px] font-mono px-3 py-1.5 rounded border transition-all cursor-pointer uppercase tracking-wider ${
                isAbnormal 
                  ? 'bg-rose-500/10 border-rose-500/30 text-rose-400 hover:bg-rose-500/20 font-bold' 
                  : 'bg-emerald-500/10 border-emerald-500/30 text-emerald-400 hover:bg-emerald-500/20 font-bold'
              }`}
            >
              Mode: {isAbnormal ? 'Epileptic Bursting' : 'Normal Poisson'}
            </button>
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
              {isAbnormal 
                ? 'Clinical Indication: Severe rhythmic, synchronous firing. Action potential propagation speed is saturated, resembling seizure-onset paroxysmal depolarization shifts.'
                : 'Clinical Indication: Normal Poisson-distributed, sparse resting activity. Action potentials are balanced by normal local interneuron inhibitory feedback.'
              }
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
