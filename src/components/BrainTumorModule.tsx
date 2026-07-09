import React, { useState } from 'react';
import { Brain, Sparkles, AlertTriangle, ShieldCheck, HelpCircle, Box } from 'lucide-react';
import { BrainTumorPresetId, BrainTumorPreset, PatientProfile } from '../types';
import BrainModel3D from './BrainModel3D';

export const TUMOR_PRESETS: Record<BrainTumorPresetId, BrainTumorPreset> = {
  none: {
    id: 'none',
    name: 'Normal Brain Scan',
    type: 'No Tumor Detected',
    confidence: 99.8,
    location: 'N/A',
    volumeCm3: 0,
    coordinates: { x: 0, y: 0, radius: 0 },
    description: 'No abnormal tissue mass or surrounding edema observed in the cerebral cortex, subcortical nuclei, or cerebellar structures. Ventricles and sulci are within normal physiological limits.'
  },
  glioma: {
    id: 'glioma',
    name: 'Malignant Glioma',
    type: 'High-Grade Glioma (Astrocytoma)',
    confidence: 94.6,
    location: 'Right Frontal Lobe',
    volumeCm3: 34.2,
    coordinates: { x: 180, y: 110, radius: 28 },
    description: 'Infiltrative mass lesion in the right frontal lobe with extensive surrounding vasogenic edema. Exhibits heterogeneous enhancement with central necrotic zones, highly indicative of high-grade glial neoplasm.'
  },
  meningioma: {
    id: 'meningioma',
    name: 'Benign Meningioma',
    type: 'Meningioma (Grade I)',
    confidence: 97.2,
    location: 'Left Parietal Extra-axial',
    volumeCm3: 18.5,
    coordinates: { x: 100, y: 160, radius: 18 },
    description: 'Well-circumscribed, extra-axial, dural-based mass in the left parietal convexity. Shows intense, uniform contrast enhancement with a classic "dural tail" sign. Moderate compression on the adjacent parietal cortex.'
  },
  pituitary: {
    id: 'pituitary',
    name: 'Pituitary Macroadenoma',
    type: 'Pituitary Adenoma',
    confidence: 95.8,
    location: 'Sella Turcica / Suprasellar',
    volumeCm3: 12.1,
    coordinates: { x: 140, y: 195, radius: 14 },
    description: 'Enlargement of the pituitary gland with an intrasellar lesion extending into the suprasellar cistern. Leads to characteristic "snowman" configuration, with mild compression of the optic chiasm.'
  }
};

interface BrainTumorModuleProps {
  activePresetId: BrainTumorPresetId;
  onChangePreset: (presetId: BrainTumorPresetId) => void;
  patient: PatientProfile;
  onChangePatient: (patient: PatientProfile) => void;
}

export default function BrainTumorModule({ activePresetId, onChangePreset, patient, onChangePatient }: BrainTumorModuleProps) {
  const [showSaliency, setShowSaliency] = useState(true);
  const [viewMode, setViewMode] = useState<'2d' | '3d'>('2d');
  const [isAnnotating, setIsAnnotating] = useState<{x: number, y: number} | null>(null);
  const [annotationText, setAnnotationText] = useState('');
  
  const activePreset = TUMOR_PRESETS[activePresetId];

  const handleSvgClick = (e: React.MouseEvent<SVGSVGElement>) => {
    const rect = e.currentTarget.getBoundingClientRect();
    const x = ((e.clientX - rect.left) / rect.width) * 280;
    const y = ((e.clientY - rect.top) / rect.height) * 280;
    setIsAnnotating({ x, y });
    setAnnotationText('');
  };

  // Helper to draw the simulated MRI brain scan + tumor overlay
  return (
    <div className="bg-slate-950/80 border border-slate-800/90 rounded-2xl p-6 shadow-2xl flex flex-col h-full relative overflow-hidden backdrop-blur-md" id="brain-tumor-detection-module">
      {/* Header */}
      <div className="flex items-center justify-between border-b border-slate-800/80 pb-4 mb-4">
        <div className="flex items-center space-x-3">
          <div className="p-2 bg-rose-500/10 rounded-lg text-rose-400 border border-rose-500/20">
            <Brain className="w-6 h-6" />
          </div>
          <div>
            <h2 className="text-lg font-bold tracking-tight font-display text-slate-100 uppercase">NeuroVision MRI Analysis</h2>
            <p className="text-[10px] text-slate-400 font-mono">MODULE 01: SEGMENTATION & MASS BOUNDING INDEX</p>
          </div>
        </div>
        <div className="flex items-center bg-slate-900/80 px-3 py-1.5 rounded text-[10px] font-mono border border-slate-800 text-slate-300 tracking-wider">
          <span className="w-2 h-2 rounded-full bg-emerald-500 mr-2 animate-pulse"></span>
          RESNET3D_BACKBONE
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 flex-1">
        {/* Left Column - MRI Canvas Viewer */}
        <div className="lg:col-span-7 flex flex-col justify-between bg-slate-950/50 rounded-xl p-4 border border-slate-800/60">
          <div className="flex items-center justify-between mb-3 text-[10px] text-slate-400 font-mono tracking-wider">
            <span>{viewMode === '2d' ? 'AXIAL SCAN VIEW T2-FLAIR' : '3D VOLUMETRIC VIEW'}</span>
            <span className="text-rose-400 font-bold uppercase">{activePreset.name}</span>
          </div>

          {/* MRI Interactive Canvas */}
          <div className="relative aspect-square max-w-[340px] mx-auto w-full bg-slate-900 rounded-lg border border-slate-800 flex items-center justify-center overflow-hidden">
            {viewMode === '2d' ? (
              <>
                {/* Base Simulated Brain SVG */}
                <svg viewBox="0 0 280 280" className="w-full h-full select-none cursor-crosshair" onClick={handleSvgClick}>
              <defs>
                {/* Saliency Gradient */}
                <radialGradient id="saliencyGrad" cx="50%" cy="50%" r="50%">
                  <stop offset="0%" stopColor="#f43f5e" stopOpacity="0.8" />
                  <stop offset="40%" stopColor="#ef4444" stopOpacity="0.5" />
                  <stop offset="70%" stopColor="#eab308" stopOpacity="0.25" />
                  <stop offset="100%" stopColor="#10b981" stopOpacity="0" />
                </radialGradient>
                {/* Tumor Heatmap Gradient */}
                <radialGradient id="tumorGrad" cx="50%" cy="50%" r="50%">
                  <stop offset="0%" stopColor="#e11d48" stopOpacity="0.9" />
                  <stop offset="50%" stopColor="#f43f5e" stopOpacity="0.6" />
                  <stop offset="85%" stopColor="#fda4af" stopOpacity="0.2" />
                  <stop offset="100%" stopColor="#fda4af" stopOpacity="0" />
                </radialGradient>
                {/* Brain tissue pattern */}
                <radialGradient id="brainTissue" cx="50%" cy="50%" r="50%">
                  <stop offset="0%" stopColor="#334155" stopOpacity="0.5" />
                  <stop offset="65%" stopColor="#1e293b" stopOpacity="0.8" />
                  <stop offset="90%" stopColor="#0f172a" stopOpacity="0.95" />
                  <stop offset="100%" stopColor="#020617" stopOpacity="1" />
                </radialGradient>
              </defs>

              {/* Grid background */}
              <g stroke="#1e293b" strokeWidth="0.5" opacity="0.3">
                {Array.from({ length: 14 }).map((_, i) => (
                  <line key={`v-${i}`} x1={i * 20} y1="0" x2={i * 20} y2="280" />
                ))}
                {Array.from({ length: 14 }).map((_, i) => (
                  <line key={`h-${i}`} x1="0" y1={i * 20} x2="280" y2={i * 20} />
                ))}
              </g>

              {/* Main Outer Skull */}
              <ellipse cx="140" cy="140" rx="100" ry="115" fill="url(#brainTissue)" stroke="#475569" strokeWidth="3" />

              {/* Inner Brain Cortex Structures (Simulated Gyri / Sulci patterns) */}
              <path d="M 140 25 C 100 25, 60 50, 60 140 C 60 210, 90 245, 140 245 C 190 245, 220 210, 220 140 C 220 50, 180 25, 140 25 Z" 
                    fill="none" stroke="#334155" strokeWidth="2" strokeDasharray="3 3" />

              {/* Internal brain structures (ventricles) */}
              <path d="M 125 110 Q 110 130 125 160 Q 135 140 125 110 Z" fill="#020617" stroke="#475569" strokeWidth="1" />
              <path d="M 155 110 Q 170 130 155 160 Q 145 140 155 110 Z" fill="#020617" stroke="#475569" strokeWidth="1" />

              {/* Corpus Callosum */}
              <path d="M 115 135 Q 140 120 165 135 Q 140 145 115 135 Z" fill="none" stroke="#64748b" strokeWidth="2" />

              {/* Active Tumor Segment Overlay */}
              {activePresetId !== 'none' && (
                <g>
                  {/* Tumor glow */}
                  <circle 
                    cx={activePreset.coordinates.x} 
                    cy={activePreset.coordinates.y} 
                    r={activePreset.coordinates.radius * 1.4} 
                    fill="url(#tumorGrad)" 
                    className="animate-pulse"
                  />
                  {/* Tumor Core Contour */}
                  <circle 
                    cx={activePreset.coordinates.x} 
                    cy={activePreset.coordinates.y} 
                    r={activePreset.coordinates.radius} 
                    fill="#be123c" 
                    fillOpacity="0.4"
                    stroke="#f43f5e" 
                    strokeWidth="2" 
                  />
                  {/* Crosshairs targeting */}
                  <g stroke="#f43f5e" strokeWidth="0.75" opacity="0.8">
                    <line x1={activePreset.coordinates.x - activePreset.coordinates.radius - 15} y1={activePreset.coordinates.y} x2={activePreset.coordinates.x + activePreset.coordinates.radius + 15} y2={activePreset.coordinates.y} />
                    <line x1={activePreset.coordinates.x} y1={activePreset.coordinates.y - activePreset.coordinates.radius - 15} x2={activePreset.coordinates.x} y2={activePreset.coordinates.y + activePreset.coordinates.radius + 15} />
                    {/* Bounding Box corners */}
                    <path d={`M ${activePreset.coordinates.x - activePreset.coordinates.radius - 5} ${activePreset.coordinates.y - activePreset.coordinates.radius - 5} L ${activePreset.coordinates.x - activePreset.coordinates.radius + 5} ${activePreset.coordinates.y - activePreset.coordinates.radius - 5} L ${activePreset.coordinates.x - activePreset.coordinates.radius - 5} ${activePreset.coordinates.y - activePreset.coordinates.radius + 5}`} fill="none" strokeWidth="1.5" />
                    <path d={`M ${activePreset.coordinates.x + activePreset.coordinates.radius + 5} ${activePreset.coordinates.y - activePreset.coordinates.radius - 5} L ${activePreset.coordinates.x + activePreset.coordinates.radius - 5} ${activePreset.coordinates.y - activePreset.coordinates.radius - 5} L ${activePreset.coordinates.x + activePreset.coordinates.radius + 5} ${activePreset.coordinates.y - activePreset.coordinates.radius + 5}`} fill="none" strokeWidth="1.5" />
                    <path d={`M ${activePreset.coordinates.x - activePreset.coordinates.radius - 5} ${activePreset.coordinates.y + activePreset.coordinates.radius + 5} L ${activePreset.coordinates.x - activePreset.coordinates.radius + 5} ${activePreset.coordinates.y + activePreset.coordinates.radius + 5} L ${activePreset.coordinates.x - activePreset.coordinates.radius - 5} ${activePreset.coordinates.y + activePreset.coordinates.radius - 5}`} fill="none" strokeWidth="1.5" />
                    <path d={`M ${activePreset.coordinates.x + activePreset.coordinates.radius + 5} ${activePreset.coordinates.y + activePreset.coordinates.radius + 5} L ${activePreset.coordinates.x + activePreset.coordinates.radius - 5} ${activePreset.coordinates.y + activePreset.coordinates.radius + 5} L ${activePreset.coordinates.x + activePreset.coordinates.radius + 5} ${activePreset.coordinates.y + activePreset.coordinates.radius - 5}`} fill="none" strokeWidth="1.5" />
                  </g>
                </g>
              )}

              {/* Explainable AI Saliency Map Overlay (Grad-CAM Simulation) */}
              {showSaliency && activePresetId !== 'none' && (
                <g opacity="0.45">
                  <circle cx={activePreset.coordinates.x} cy={activePreset.coordinates.y} r={activePreset.coordinates.radius * 2.2} fill="url(#saliencyGrad)" />
                </g>
              )}

              {/* Saved Annotations */}
              {patient.mriAnnotations?.map(ann => (
                <g key={ann.id} transform={`translate(${ann.x}, ${ann.y})`}>
                  <circle r="4" fill={ann.color} />
                  <rect x="8" y="-7" width={ann.text.length * 5.5 + 4} height="14" fill="#0f172a" rx="2" fillOpacity="0.8" />
                  <text x="10" y="3" fontSize="9" fill="white" fontFamily="monospace">{ann.text}</text>
                </g>
              ))}
              
              {/* Active Annotation Draft */}
              {isAnnotating && (
                <g transform={`translate(${isAnnotating.x}, ${isAnnotating.y})`}>
                  <circle r="4" fill="#3b82f6" className="animate-ping" />
                  <circle r="4" fill="#3b82f6" />
                </g>
              )}
            </svg>

            {/* Annotation Input Overlay */}
            {isAnnotating && (
              <div 
                className="absolute bg-slate-900 border border-slate-700 p-2 rounded shadow-xl z-20 w-40"
                style={{
                  left: `${(isAnnotating.x / 280) * 100}%`,
                  top: `${(isAnnotating.y / 280) * 100}%`,
                  transform: 'translate(10px, 10px)'
                }}
                onClick={(e) => e.stopPropagation()}
              >
                <input 
                  type="text" 
                  autoFocus
                  placeholder="Note..."
                  className="w-full bg-slate-950 border border-slate-800 rounded p-1 text-[10px] text-white mb-1.5 focus:outline-none focus:border-blue-500"
                  value={annotationText}
                  onChange={e => setAnnotationText(e.target.value)}
                  onKeyDown={e => {
                    if (e.key === 'Enter' && annotationText.trim()) {
                      const newAnn = {
                        id: Date.now().toString(),
                        x: isAnnotating.x,
                        y: isAnnotating.y,
                        text: annotationText.trim(),
                        color: '#3b82f6'
                      };
                      onChangePatient({
                        ...patient,
                        mriAnnotations: [...(patient.mriAnnotations || []), newAnn]
                      });
                      setIsAnnotating(null);
                    }
                    if (e.key === 'Escape') {
                      setIsAnnotating(null);
                    }
                  }}
                />
                <div className="flex gap-1">
                  <button onClick={() => setIsAnnotating(null)} className="flex-1 text-[9px] bg-slate-800 text-slate-300 rounded py-0.5 hover:bg-slate-700">Cancel</button>
                  <button onClick={() => {
                    if (!annotationText.trim()) return;
                    const newAnn = {
                      id: Date.now().toString(),
                      x: isAnnotating.x,
                      y: isAnnotating.y,
                      text: annotationText.trim(),
                      color: '#3b82f6'
                    };
                    onChangePatient({
                      ...patient,
                      mriAnnotations: [...(patient.mriAnnotations || []), newAnn]
                    });
                    setIsAnnotating(null);
                  }} className="flex-1 text-[9px] bg-blue-600 text-white rounded py-0.5 hover:bg-blue-500">Save</button>
                </div>
              </div>
            )}

            {/* Scale Bar */}
            <div className="absolute bottom-2 left-2 flex flex-col text-[10px] font-mono text-slate-400 bg-slate-950/80 px-2 py-1 rounded">
              <div className="w-10 border-b border-slate-300 mb-0.5"></div>
              <span>20 mm</span>
            </div>
              </>
            ) : (
              <BrainModel3D tumorPreset={activePresetId} tumorCoords={activePreset.coordinates} />
            )}
          </div>

          {/* Saliency & MRI Display Controls */}
          <div className="flex items-center justify-between mt-3 gap-2">
            <button 
              onClick={() => setViewMode(viewMode === '2d' ? '3d' : '2d')}
              className={`flex-1 text-center py-1.5 px-3 rounded text-xs font-mono transition-colors border ${
                viewMode === '3d' 
                  ? 'bg-blue-500/10 border-blue-500/30 text-blue-300 hover:bg-blue-500/20' 
                  : 'bg-slate-900 border-slate-800 text-slate-400 hover:text-slate-300 hover:bg-slate-800'
              }`}
            >
              <Box className="w-3.5 h-3.5 inline mr-1.5" />
              {viewMode === '3d' ? 'Switch to 2D Slice' : 'Switch to 3D Model'}
            </button>
            <button 
              onClick={() => setShowSaliency(!showSaliency)}
              disabled={viewMode === '3d'}
              className={`flex-1 text-center py-1.5 px-3 rounded text-xs font-mono transition-colors border ${
                viewMode === '3d' ? 'opacity-50 cursor-not-allowed bg-slate-900 border-slate-800 text-slate-600' :
                showSaliency 
                  ? 'bg-amber-500/10 border-amber-500/30 text-amber-300 hover:bg-amber-500/20' 
                  : 'bg-slate-900 border-slate-800 text-slate-400 hover:text-slate-300 hover:bg-slate-800'
              }`}
            >
              <Sparkles className="w-3.5 h-3.5 inline mr-1.5" />
              {showSaliency ? 'Hide Saliency Map' : 'Show Saliency Map (XAI)'}
            </button>
          </div>
        </div>

        {/* Right Column - Controls & Diagnostic Dashboard */}
        <div className="lg:col-span-5 flex flex-col justify-between space-y-4">
          {/* Preset Selector */}
          <div className="space-y-2">
            <span className="text-[10px] font-mono text-slate-400 block uppercase tracking-wider">Select Patient MRI Case</span>
            <div className="grid grid-cols-2 gap-2">
              {(Object.keys(TUMOR_PRESETS) as BrainTumorPresetId[]).map((id) => (
                <button
                  key={id}
                  onClick={() => onChangePreset(id)}
                  className={`text-left p-2.5 rounded-lg border transition-all text-xs cursor-pointer ${
                    activePresetId === id
                      ? 'bg-rose-500/15 border-rose-500/60 text-white shadow-lg font-bold'
                      : 'bg-slate-900/60 border-slate-800 hover:border-slate-700 text-slate-300'
                  }`}
                >
                  <div className="font-semibold text-[11px] font-mono uppercase tracking-wider">{TUMOR_PRESETS[id].name}</div>
                  <div className="text-[9px] text-slate-500 truncate mt-0.5 uppercase">{TUMOR_PRESETS[id].type}</div>
                </button>
              ))}
            </div>
          </div>

          {/* Classification & Metrics Display */}
          <div className="bg-slate-900/40 p-4 rounded-xl border border-slate-800/80 space-y-3.5 flex-1 justify-center flex flex-col">
            <div className="flex items-start justify-between border-b border-slate-800 pb-2.5">
              <div>
                <span className="text-[9px] font-mono text-slate-500 uppercase tracking-wider">Detection Result</span>
                <div className="text-xs font-bold text-slate-100 uppercase tracking-wide mt-0.5">{activePreset.type}</div>
              </div>
              <div className="text-right">
                <span className="text-[9px] font-mono text-slate-500 uppercase tracking-wider">Confidence</span>
                <div className={`text-xs font-mono font-bold mt-0.5 ${activePresetId === 'none' ? 'text-emerald-400' : 'text-rose-400'}`}>
                  {activePreset.confidence}%
                </div>
              </div>
            </div>

            {/* Key Metrics Grid */}
            <div className="grid grid-cols-2 gap-3 text-xs font-mono">
              <div className="bg-slate-950 p-2.5 rounded border border-slate-800/60">
                <span className="text-slate-500 text-[9px] tracking-wider block">TUMOR VOLUME</span>
                <span className="font-bold text-slate-200 text-xs">{activePreset.volumeCm3 > 0 ? `${activePreset.volumeCm3} cm³` : 'N/A'}</span>
              </div>
              <div className="bg-slate-950 p-2.5 rounded border border-slate-800/60">
                <span className="text-slate-500 text-[9px] tracking-wider block">SURGICAL LOCATION</span>
                <span className="font-bold text-slate-200 text-[10px] truncate block mt-0.5">{activePreset.location}</span>
              </div>
            </div>

            {/* Explanation box */}
            <div className="bg-slate-950/60 p-3 rounded border border-slate-800/80 text-[11px] text-slate-300 leading-relaxed font-sans">
              <p>{activePreset.description}</p>
            </div>
          </div>

          {/* Safety disclaimer banner */}
          <div className="flex items-start p-3 bg-rose-500/5 border border-rose-500/10 rounded-lg text-[10px] font-mono text-rose-300/80 leading-relaxed uppercase">
            <AlertTriangle className="w-3.5 h-3.5 mr-2 text-rose-400 flex-shrink-0 mt-0.5" />
            <span>
              <strong>Clinical Support Note:</strong> Neural segmentation output. Confirm findings with fMRI/PET sequences & neuro-radiologist report.
            </span>
          </div>
        </div>
      </div>
    </div>
  );
}
