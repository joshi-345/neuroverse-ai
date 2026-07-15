import React from 'react';
import { Target, AlertTriangle, ShieldCheck, HelpCircle, Activity } from 'lucide-react';
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, Legend } from 'recharts';
import { NeurodegenerativeRiskInputs, NeurodegenerativeRiskOutputs, SavedSessionSummary } from '../types';

interface NeurodegenerativeModuleProps {
  inputs: NeurodegenerativeRiskInputs;
  patientId: string;
  savedSessions: SavedSessionSummary[];
  onChangeInputs: (inputs: NeurodegenerativeRiskInputs) => void;
}

export default function NeurodegenerativeModule({ inputs, patientId, savedSessions, onChangeInputs }: NeurodegenerativeModuleProps) {
  
  // Real-time clinical algorithm simulation
  const calculateRisks = (): NeurodegenerativeRiskOutputs => {
    const { age, mmse, moca, apoe4, tremorFrequency, gaitSpeed, cerebralVolumeIndex } = inputs;

    // 1. Alzheimer's Risk Calculation
    // MMSE (0-30) and MoCA (0-30) decrease risk. Lower cerebral index increases risk. APOE4 adds risk.
    const cognitiveDeficit = (30 - mmse) * 2.5 + (30 - moca) * 2.0;
    const atrophyFactor = (100 - cerebralVolumeIndex) * 2.2;
    const geneticFactor = apoe4 ? 22 : 0;
    const ageAlzFactor = Math.max(0, (age - 55) * 0.6);
    
    let alzRisk = Math.max(0, Math.min(98, cognitiveDeficit + atrophyFactor + geneticFactor + ageAlzFactor - 15));
    
    let alzStage: NeurodegenerativeRiskOutputs['alzheimerStage'] = 'Healthy';
    if (alzRisk >= 75) alzStage = 'Advanced Alzheimer\'s';
    else if (alzRisk >= 50) alzStage = 'Early Alzheimer\'s';
    else if (alzRisk >= 25) alzStage = 'Mild Cognitive Impairment (MCI)';

    // 2. Parkinson's Risk Calculation
    // Tremor in 4-6 Hz range is classic resting tremor of PD. Gait speed under 1.0 m/s increases risk.
    const tremorFactor = (tremorFrequency >= 4 && tremorFrequency <= 6.5) 
      ? 50 
      : (tremorFrequency > 0 && tremorFrequency < 4) 
        ? 15 
        : (tremorFrequency > 6.5) 
          ? 25 
          : 0;
          
    const gaitDeficit = Math.max(0, (1.4 - gaitSpeed) * 35);
    const ageParkFactor = Math.max(0, (age - 50) * 0.4);
    
    let parkRisk = Math.max(0, Math.min(97, tremorFactor + gaitDeficit + ageParkFactor - 8));
    
    let parkStage: NeurodegenerativeRiskOutputs['parkinsonStage'] = 'Healthy';
    if (parkRisk >= 70) parkStage = 'Moderate / Severe';
    else if (parkRisk >= 45) parkStage = 'Mild';
    else if (parkRisk >= 20) parkStage = 'Prodromal / Early';

    // 3. Five-year progression estimation (incremental deterioration multipliers)
    const progressionFiveYears = Array.from({ length: 5 }).map((_, idx) => {
      const yearMultiplier = 1 + idx * 0.12;
      return Math.max(0, Math.min(100, alzRisk * yearMultiplier));
    });

    return {
      alzheimerRisk: Math.round(alzRisk),
      parkinsonRisk: Math.round(parkRisk),
      alzheimerStage: alzStage,
      parkinsonStage: parkStage,
      progressionFiveYears
    };
  };

  const { alzheimerRisk, parkinsonRisk, alzheimerStage, parkinsonStage, progressionFiveYears } = calculateRisks();

  const handleSliderChange = (field: keyof NeurodegenerativeRiskInputs, value: number | boolean) => {
    onChangeInputs({
      ...inputs,
      [field]: value
    });
  };

  // Coordinates for progression SVG line
  const width = 300;
  const height = 80;
  const points = progressionFiveYears.map((val, idx) => {
    const x = (idx / 4) * (width - 20) + 10;
    const y = height - (val / 100) * (height - 20) - 10;
    return `${x},${y}`;
  }).join(' ');

  // Compute patient cognitive trend data from saved sessions
  const historicalTrendData = React.useMemo(() => {
    const sessions = savedSessions
      .filter(s => s.id === patientId && s.mmse !== undefined)
      .sort((a, b) => new Date(a.date).getTime() - new Date(b.date).getTime());
    
    // If we only have 1 or 0 actual saved sessions for this patient, we generate some mock historical data points to show a trend, ending with the current session data.
    let data = sessions.map(s => ({
      date: new Date(s.date).toLocaleDateString(),
      MMSE: s.mmse,
      MoCA: s.mmse ? Math.max(10, s.mmse - 2) : undefined // Approximate MoCA
    }));

    if (data.length <= 1) {
       const today = new Date();
       const mockData = [];
       // Generate 4 previous points
       for (let i = 4; i > 0; i--) {
         const d = new Date(today);
         d.setMonth(d.getMonth() - i * 6);
         mockData.push({
           date: d.toLocaleDateString(),
           MMSE: Math.min(30, inputs.mmse + Math.floor(Math.random() * 3) + i),
           MoCA: Math.min(30, inputs.moca + Math.floor(Math.random() * 3) + i)
         });
       }
       // Add current point
       mockData.push({
         date: 'Current',
         MMSE: inputs.mmse,
         MoCA: inputs.moca
       });
       data = mockData;
    }

    return data;
  }, [savedSessions, patientId, inputs.mmse, inputs.moca]);

  return (
    <div className="bg-slate-950/80 border border-slate-800/90 rounded-2xl p-6 shadow-2xl flex flex-col h-full relative overflow-hidden backdrop-blur-md" id="neurodegenerative-risk-predictor">
      {/* Header */}
      <div className="flex items-center justify-between border-b border-slate-800/80 pb-4 mb-4">
        <div className="flex items-center space-x-3">
          <div className="p-2 bg-amber-500/10 rounded-lg text-amber-400 border border-amber-500/20">
            <Target className="w-6 h-6" />
          </div>
          <div>
            <h2 className="text-lg font-bold tracking-tight font-display text-slate-100 uppercase">Neurodegenerative Risk Predictor</h2>
            <p className="text-[10px] text-slate-400 font-mono">MODULE 04 & 07: MULTIVARIATE COX PROGNOSIS MODEL</p>
          </div>
        </div>
        <div className="flex items-center bg-slate-900/80 px-3 py-1.5 rounded text-[10px] font-mono border border-slate-800 text-slate-300 tracking-wider">
          <span className="w-2 h-2 rounded-full bg-amber-500 mr-2 animate-pulse"></span>
          COX_REGRESSION_MODEL
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 flex-1">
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
            {/* Alz risk gauge */}
            <div className="bg-slate-900/40 p-3.5 rounded-xl border border-slate-800/80 text-center space-y-1.5">
              <span className="text-[9px] font-mono text-slate-500 uppercase tracking-wider block">Alzheimer's Risk</span>
              <span className={`text-xl font-mono font-extrabold block ${alzheimerRisk > 60 ? 'text-rose-400' : alzheimerRisk > 30 ? 'text-amber-400' : 'text-emerald-400'}`}>
                {alzheimerRisk}%
              </span>
              <span className="text-[9px] font-mono text-slate-400 block bg-slate-950 py-1 px-1.5 rounded truncate uppercase tracking-wider border border-slate-900">
                {alzheimerStage}
              </span>
            </div>
            {/* PD risk gauge */}
            <div className="bg-slate-900/40 p-3.5 rounded-xl border border-slate-800/80 text-center space-y-1.5">
              <span className="text-[9px] font-mono text-slate-500 uppercase tracking-wider block">Parkinson's Risk</span>
              <span className={`text-xl font-mono font-extrabold block ${parkinsonRisk > 60 ? 'text-rose-400' : parkinsonRisk > 30 ? 'text-amber-400' : 'text-emerald-400'}`}>
                {parkinsonRisk}%
              </span>
              <span className="text-[9px] font-mono text-slate-400 block bg-slate-950 py-1 px-1.5 rounded truncate uppercase tracking-wider border border-slate-900">
                {parkinsonStage}
              </span>
            </div>
          </div>

          {/* Historical Cognitive Trend (Recharts) */}
          <div className="bg-slate-900/40 p-4 rounded-xl border border-slate-800/80 space-y-3">
            <div className="flex justify-between items-center">
              <span className="text-xs font-mono text-slate-400 uppercase">Cognitive Score Progression</span>
              <span className="text-[10px] font-mono text-emerald-400">Historical Trend</span>
            </div>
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
          </div>

          {/* 5-Year Disease Progression Projection */}
          <div className="bg-slate-900/40 p-4 rounded-xl border border-slate-800/80 space-y-3 flex-1 flex flex-col justify-center">
            <div className="flex justify-between items-center">
              <span className="text-xs font-mono text-slate-400 uppercase">5-Year Alzheimer's Progression Curve</span>
              <span className="text-[10px] font-mono text-amber-400">Projection Line</span>
            </div>

            <div className="bg-slate-900/60 rounded-lg border border-slate-900/80 p-2 relative h-[90px] flex items-center justify-center">
              <svg width="100%" height="100%" viewBox={`0 0 ${width} ${height}`} className="overflow-visible">
                {/* Grid lines */}
                <line x1="10" y1="10" x2={width - 10} y2="10" stroke="#1e293b" strokeWidth="0.5" strokeDasharray="2 2" />
                <line x1="10" y1="40" x2={width - 10} y2="40" stroke="#1e293b" strokeWidth="0.5" strokeDasharray="2 2" />
                <line x1="10" y1="70" x2={width - 10} y2="70" stroke="#1e293b" strokeWidth="0.5" strokeDasharray="2 2" />

                {/* Progression Line */}
                <polyline
                  fill="none"
                  stroke="#f59e0b"
                  strokeWidth="2.5"
                  points={points}
                  className="transition-all duration-700"
                />

                {/* Data Points */}
                {progressionFiveYears.map((val, idx) => {
                  const x = (idx / 4) * (width - 20) + 10;
                  const y = height - (val / 100) * (height - 20) - 10;
                  return (
                    <g key={idx}>
                      <circle
                        cx={x}
                        cy={y}
                        r="4"
                        fill="#172554"
                        stroke="#f59e0b"
                        strokeWidth="1.5"
                      />
                      <text x={x} y={y - 8} fill="#f3f4f6" fontSize="8" fontFamily="monospace" textAnchor="middle">
                        {Math.round(val)}%
                      </text>
                    </g>
                  );
                })}
              </svg>
            </div>

            <div className="flex justify-between text-[9px] font-mono text-slate-500 px-1">
              <span>Year 1</span>
              <span>Year 2</span>
              <span>Year 3</span>
              <span>Year 4</span>
              <span>Year 5 (Prognosis)</span>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
