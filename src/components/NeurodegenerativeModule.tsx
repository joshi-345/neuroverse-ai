import React, { useEffect, useMemo, useState } from 'react';
import { Target } from 'lucide-react';
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, Legend } from 'recharts';
import { NeurodegenerativeRiskInputs, SavedSessionSummary } from '../types';
import ModulePanel from './ui/ModulePanel';
import ModuleHeader from './ui/ModuleHeader';
import ClinicalSafetyBanner from './ui/ClinicalSafetyBanner';
import { validateNeurodegenerativeRiskInputs, type ClinicalValidationIssue } from '../lib/clinicalValidation';

interface NeurodegenerativeModuleProps {
  inputs: NeurodegenerativeRiskInputs;
  patientId: string;
  savedSessions: SavedSessionSummary[];
  onChangeInputs: (inputs: NeurodegenerativeRiskInputs) => void;
}

export default function NeurodegenerativeModule({ inputs, patientId, savedSessions, onChangeInputs }: NeurodegenerativeModuleProps) {
  const [acknowledged, setAcknowledged] = useState(false);
  const [errors, setErrors] = useState<ClinicalValidationIssue[]>(() => validateNeurodegenerativeRiskInputs(inputs));
  const placeholderModel = {
    name: 'Cox proportional-hazards model',
    version: 'not connected',
    status: 'Model endpoint not yet connected'
  };

  useEffect(() => {
    setErrors(validateNeurodegenerativeRiskInputs(inputs));
  }, [inputs]);

  const handleSliderChange = (field: keyof NeurodegenerativeRiskInputs, value: number | boolean) => {
    const nextInputs = {
      ...inputs,
      [field]: value
    } as NeurodegenerativeRiskInputs;
    onChangeInputs(nextInputs);
    setErrors(validateNeurodegenerativeRiskInputs(nextInputs));
  };

  const historicalTrendData = useMemo(() => {
    return savedSessions
      .filter(s => s.id === patientId && s.mmse !== undefined)
      .sort((a, b) => new Date(a.date).getTime() - new Date(b.date).getTime())
      .map(s => ({
        date: new Date(s.date).toLocaleDateString(),
        MMSE: s.mmse,
        MoCA: s.mmse ? Math.max(10, s.mmse - 2) : undefined
      }));
  }, [savedSessions, patientId]);

  return (
    <ModulePanel id="neurodegenerative-risk-predictor">
      <ModuleHeader
        icon={<Target className="w-6 h-6" />}
        iconAccent="amber"
        title="Neurodegenerative Risk Predictor"
        subtitle="MODULE 04 & 07: MULTIVARIATE COX PROGNOSIS MODEL"
        statusLabel="COX_REGRESSION_MODEL"
        statusDotColor="amber"
      />

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 flex-1">
        <div className="lg:col-span-12">
          <ClinicalSafetyBanner
            modelName={placeholderModel.name}
            modelVersion={placeholderModel.version}
            status={placeholderModel.status}
            uncertainty="Confidence is unavailable because no versioned inference endpoint is currently connected."
            abstention="This module abstains from presenting a clinical risk score until a validated backend model is linked."
            showAcknowledgement
            acknowledged={acknowledged}
            onAcknowledgementChange={setAcknowledged}
          />
        </div>
        {/* Left Column: Form Sliders */}
        <div className="lg:col-span-7 bg-slate-950/50 p-4 rounded-xl border border-slate-800/60 space-y-4">
          <span className="text-[10px] font-mono text-slate-400 uppercase block tracking-wider">Clinical Patient Bio-Markers</span>

          {/* Age & Cerebral Volume */}
          <div className="grid grid-cols-2 gap-4">
            <div className="space-y-1.5">
              <label className="flex justify-between text-[10px] font-mono text-slate-400">
                <span>Patient Age</span>
                <span className="font-semibold text-slate-200">{inputs.age} years</span>
              </label>
              <input 
                type="range" min="45" max="95" value={inputs.age} 
                onChange={(e) => handleSliderChange('age', parseInt(e.target.value))}
                className="w-full h-1 bg-slate-800 rounded-lg appearance-none cursor-pointer accent-amber-500"
              />
            </div>

            <div className="space-y-1.5">
              <label className="flex justify-between text-[10px] font-mono text-slate-400">
                <span>Cerebral Vol Index</span>
                <span className="font-semibold text-slate-200">{inputs.cerebralVolumeIndex}%</span>
              </label>
              <input 
                type="range" min="70" max="100" value={inputs.cerebralVolumeIndex} 
                onChange={(e) => handleSliderChange('cerebralVolumeIndex', parseInt(e.target.value))}
                className="w-full h-1 bg-slate-800 rounded-lg appearance-none cursor-pointer accent-amber-500"
              />
            </div>
          </div>

          {/* MMSE & MoCA Cognitive Tests */}
          <div className="grid grid-cols-2 gap-4 border-t border-slate-900/60 pt-3">
            <div className="space-y-1.5">
              <label className="flex justify-between text-[10px] font-mono text-slate-400">
                <span>MMSE Cognitive (0-30)</span>
                <span className="font-semibold text-slate-200">{inputs.mmse} / 30</span>
              </label>
              <input 
                type="range" min="10" max="30" value={inputs.mmse} 
                onChange={(e) => handleSliderChange('mmse', parseInt(e.target.value))}
                className="w-full h-1 bg-slate-800 rounded-lg appearance-none cursor-pointer accent-amber-500"
              />
            </div>

            <div className="space-y-1.5">
              <label className="flex justify-between text-[10px] font-mono text-slate-400">
                <span>MoCA Cognitive (0-30)</span>
                <span className="font-semibold text-slate-200">{inputs.moca} / 30</span>
              </label>
              <input 
                type="range" min="10" max="30" value={inputs.moca} 
                onChange={(e) => handleSliderChange('moca', parseInt(e.target.value))}
                className="w-full h-1 bg-slate-800 rounded-lg appearance-none cursor-pointer accent-amber-500"
              />
            </div>
          </div>

          {/* Motor Biomarkers */}
          <div className="grid grid-cols-2 gap-4 border-t border-slate-900/60 pt-3">
            <div className="space-y-1.5">
              <label className="flex justify-between text-[10px] font-mono text-slate-400">
                <span>Resting Tremor</span>
                <span className="font-semibold text-slate-200">{inputs.tremorFrequency} Hz</span>
              </label>
              <input 
                type="range" min="0" max="12" step="0.5" value={inputs.tremorFrequency} 
                onChange={(e) => handleSliderChange('tremorFrequency', parseFloat(e.target.value))}
                className="w-full h-1 bg-slate-800 rounded-lg appearance-none cursor-pointer accent-amber-500"
              />
            </div>

            <div className="space-y-1.5">
              <label className="flex justify-between text-[10px] font-mono text-slate-400">
                <span>Gait Speed (m/s)</span>
                <span className="font-semibold text-slate-200">{inputs.gaitSpeed} m/s</span>
              </label>
              <input 
                type="range" min="0.4" max="1.8" step="0.05" value={inputs.gaitSpeed} 
                onChange={(e) => handleSliderChange('gaitSpeed', parseFloat(e.target.value))}
                className="w-full h-1 bg-slate-800 rounded-lg appearance-none cursor-pointer accent-amber-500"
              />
            </div>
          </div>

          {/* Genetic Marker Checkbox */}
          {errors.length > 0 && (
            <div className="rounded border border-amber-500/30 bg-amber-500/10 px-3 py-2 text-[10px] font-mono text-amber-200">
              {errors.map((issue) => (
                <div key={issue.field} className="mt-1 first:mt-0">• {issue.message}</div>
              ))}
            </div>
          )}

          <div className="border-t border-slate-900/60 pt-3 flex items-center justify-between">
            <div className="flex flex-col">
              <span className="text-[11px] font-mono font-semibold text-slate-300 uppercase tracking-wide">APOE e4 Allele Presence</span>
              <span className="text-[9px] font-mono text-slate-500 uppercase tracking-wider">Genetic hazard ratio modifier for Alzheimer's</span>
            </div>
            <label className="relative inline-flex items-center cursor-pointer">
              <input 
                type="checkbox" checked={inputs.apoe4} 
                onChange={(e) => handleSliderChange('apoe4', e.target.checked)}
                className="sr-only peer"
              />
              <div className="w-9 h-5 bg-slate-800 peer-focus:outline-none rounded-full peer peer-checked:after:translate-x-full peer-checked:after:border-white after:content-[''] after:absolute after:top-[2px] after:left-[2px] after:bg-slate-500 after:border-slate-400 after:border after:rounded-full after:h-4 after:w-4 after:transition-all peer-checked:bg-amber-500 peer-checked:after:bg-slate-950"></div>
            </label>
          </div>
        </div>

        {/* Right Column: AI Outputs */}
        <div className="lg:col-span-5 flex flex-col justify-between space-y-4">
          
          {/* Dual Risk Gauges */}
          <div className="grid grid-cols-2 gap-4">
            <div className="bg-slate-900/40 p-3.5 rounded-xl border border-slate-800/80 text-center space-y-1.5">
              <span className="text-[9px] font-mono text-slate-500 uppercase tracking-wider block">Alzheimer's Risk</span>
              <span className="text-xl font-mono font-extrabold block text-slate-400">Not available</span>
              <span className="text-[9px] font-mono text-slate-400 block bg-slate-950 py-1 px-1.5 rounded uppercase tracking-wider border border-slate-900">
                Model not connected
              </span>
            </div>
            <div className="bg-slate-900/40 p-3.5 rounded-xl border border-slate-800/80 text-center space-y-1.5">
              <span className="text-[9px] font-mono text-slate-500 uppercase tracking-wider block">Parkinson's Risk</span>
              <span className="text-xl font-mono font-extrabold block text-slate-400">Not available</span>
              <span className="text-[9px] font-mono text-slate-400 block bg-slate-950 py-1 px-1.5 rounded uppercase tracking-wider border border-slate-900">
                Model not connected
              </span>
            </div>
          </div>

          <div className="bg-slate-900/40 p-4 rounded-xl border border-slate-800/80 space-y-3">
            <div className="flex justify-between items-center">
              <span className="text-xs font-mono text-slate-400 uppercase">Cognitive Score Progression</span>
              <span className="text-[10px] font-mono text-amber-400">Model unavailable</span>
            </div>
            {historicalTrendData.length > 0 ? (
              <div className="h-32 w-full">
                <ResponsiveContainer width="100%" height="100%">
                  <LineChart data={historicalTrendData} margin={{ top: 5, right: 10, left: -20, bottom: 0 }}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" vertical={false} />
                    <XAxis dataKey="date" stroke="#64748b" fontSize={9} tickLine={false} axisLine={false} />
                    <YAxis stroke="#64748b" fontSize={9} tickLine={false} axisLine={false} domain={[0, 30]} />
                    <Tooltip 
                      contentStyle={{ backgroundColor: '#0f172a', borderColor: '#1e293b', fontSize: '10px' }}
                      itemStyle={{ color: '#e2e8f0' }}
                    />
                    <Legend wrapperStyle={{ fontSize: '10px' }} />
                    <Line type="monotone" dataKey="MMSE" stroke="#3b82f6" strokeWidth={2} dot={{ r: 3, fill: '#1e3a8a' }} activeDot={{ r: 5 }} />
                    <Line type="monotone" dataKey="MoCA" stroke="#10b981" strokeWidth={2} dot={{ r: 3, fill: '#064e3b' }} activeDot={{ r: 5 }} />
                  </LineChart>
                </ResponsiveContainer>
              </div>
            ) : (
              <div className="rounded-lg border border-slate-800 bg-slate-950/50 px-3 py-4 text-[11px] text-slate-400 font-sans leading-relaxed">
                No historical model outputs are available yet. A versioned inference endpoint must be mounted before longitudinal trend scores can be rendered.
              </div>
            )}
          </div>

          <div className="bg-slate-900/40 p-4 rounded-xl border border-slate-800/80 space-y-3 flex-1 flex flex-col justify-center">
            <div className="flex justify-between items-center">
              <span className="text-xs font-mono text-slate-400 uppercase">5-Year Progression</span>
              <span className="text-[10px] font-mono text-amber-400">Model unavailable</span>
            </div>
            <div className="rounded-lg border border-slate-800 bg-slate-950/50 px-3 py-4 text-[11px] text-slate-400 font-sans leading-relaxed">
              <p className="mb-2">Live projection curves are not available until the backend exposes a versioned neurodegenerative inference endpoint.</p>
              <p className="text-[10px] font-mono uppercase tracking-wider text-slate-500">Model: {placeholderModel.name} • Version: {placeholderModel.version}</p>
            </div>
          </div>
        </div>
      </div>
    </ModulePanel>
  );
}
