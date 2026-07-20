import React, { useEffect, useMemo, useRef, useState } from 'react';
import { Brain, Sparkles, AlertTriangle, ShieldCheck, HelpCircle, Box, Upload, Search, SlidersHorizontal, PenSquare, Layers, FileText, EyeOff, Eye, ChevronLeft, ChevronRight } from 'lucide-react';
import { BrainTumorPresetId, BrainTumorPreset, PatientProfile } from '../types';
import { pythonApi } from '../api';
import type { MriAdPipelineResponse } from '../api/types';
import { getErrorMessage } from '../api/types';
import { validateClinicalFile } from '../lib/clinicalValidation';
import BrainModel3D from './BrainModel3D';
import ModulePanel from './ui/ModulePanel';
import ModuleHeader from './ui/ModuleHeader';
import ClinicalSafetyBanner from './ui/ClinicalSafetyBanner';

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

interface ImageStudyRecord {
  id: string;
  name: string;
  source: string;
  uploadedAt: string;
  uploader: string;
  pipelineVersion: string;
  status: string;
  sliceCount: number;
}

interface ViewerAnnotation {
  id: string;
  x: number;
  y: number;
  label: string;
  color: string;
}

export default function BrainTumorModule({ activePresetId, onChangePreset, patient, onChangePatient }: BrainTumorModuleProps) {
  const [showSaliency, setShowSaliency] = useState(false);
  const [viewMode, setViewMode] = useState<'2d' | '3d'>('2d');
  const [isAnnotating, setIsAnnotating] = useState<{x: number, y: number} | null>(null);
  const [annotationText, setAnnotationText] = useState('');
  const [studies, setStudies] = useState<ImageStudyRecord[]>([]);
  const [selectedStudy, setSelectedStudy] = useState<ImageStudyRecord | null>(null);
  const [selectedSlice, setSelectedSlice] = useState(0);
  const [windowWidth, setWindowWidth] = useState(400);
  const [windowLevel, setWindowLevel] = useState(40);
  const [overlayMode, setOverlayMode] = useState<'none' | 'segmentation'>('none');
  const [uploading, setUploading] = useState(false);
  const [uploadMessage, setUploadMessage] = useState('Upload a DICOM or NIfTI study to populate the viewer.');
  const [annotations, setAnnotations] = useState<ViewerAnnotation[]>([]);
  const [acknowledged, setAcknowledged] = useState(false);
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [pipelineResult, setPipelineResult] = useState<MriAdPipelineResponse | null>(null);
  const [pipelineLoading, setPipelineLoading] = useState(false);
  const [pipelineError, setPipelineError] = useState<string | null>(null);
  const fileInputRef = useRef<HTMLInputElement | null>(null);
  
  const activePreset = TUMOR_PRESETS[activePresetId];

  useEffect(() => {
    const loadStudies = async () => {
      try {
        const results = await pythonApi.listStorageObjects({ modality: 'mri' });
        const mapped = (results.items || []).slice(0, 4).map((item) => ({
          id: item.id,
          name: item.storage_path.split('/').pop() || item.id,
          source: item.storage_path || 'uploaded via storage API',
          uploadedAt: item.created_at || new Date().toISOString(),
          uploader: 'dashboard',
          pipelineVersion: 'v0.1-stub',
          status: item.validation_status || 'uploaded',
          sliceCount: 64,
        }));
        setStudies(mapped);
        if (!selectedStudy && mapped[0]) setSelectedStudy(mapped[0]);
      } catch (error) {
        console.error('Failed to load MRI studies', error);
      }
    };
    void loadStudies();
  }, []);

  const runMriAdPipeline = async (file: File) => {
    setPipelineLoading(true);
    setPipelineError(null);
    setPipelineResult(null);
    try {
      const subjectId = patient.id || file.name;
      const sessionId = selectedStudy?.id ?? `session-${Date.now()}`;
      const result = await pythonApi.runMriAdPipeline(file, subjectId, sessionId);
      setPipelineResult(result);
    } catch (error) {
      console.error('MRI AD pipeline failed', error);
      setPipelineError(getErrorMessage(error));
    } finally {
      setPipelineLoading(false);
    }
  };

  const handleUpload = async (event: React.ChangeEvent<HTMLInputElement>) => {
    const file = event.target.files?.[0];
    if (!file) return;
    const fileIssues = validateClinicalFile(file);
    if (fileIssues.length > 0) {
      setUploadMessage(fileIssues.map((issue) => issue.message).join(' '));
      return;
    }

    setSelectedFile(file);
    setUploading(true);
    setUploadMessage(`Uploading ${file.name} to the storage service…`);
    try {
      const upload = await pythonApi.uploadStorage({
        file,
        dataset_id: '00000000-0000-0000-0000-000000000000',
        version_id: '00000000-0000-0000-0000-000000000000',
        modality: 'mri',
        layer: 'raw',
        file_type: file.name.toLowerCase().endsWith('.nii') || file.name.toLowerCase().endsWith('.nii.gz') ? 'nifti' : 'dicom',
        source: 'dashboard-upload',
        license: 'research-only',
      });
      const newStudy: ImageStudyRecord = {
        id: upload.id,
        name: file.name,
        source: upload.storage_path || file.name,
        uploadedAt: new Date().toISOString(),
        uploader: 'dashboard',
        pipelineVersion: 'v0.1-stub',
        status: upload.validation_status || 'uploaded',
        sliceCount: 64,
      };
      setStudies((prev) => [newStudy, ...prev]);
      setSelectedStudy(newStudy);
      setUploadMessage(`Uploaded ${file.name} and linked it to the viewer metadata.`);
      await runMriAdPipeline(file);
    } catch (error) {
      console.error('Failed to upload imaging study', error);
      setUploadMessage(`Upload failed. ${getErrorMessage(error)}`);
    } finally {
      setUploading(false);
      event.target.value = '';
    }
  };

  const handleViewerClick = (event: React.MouseEvent<HTMLDivElement>) => {
    const rect = event.currentTarget.getBoundingClientRect();
    const x = ((event.clientX - rect.left) / rect.width) * 100;
    const y = ((event.clientY - rect.top) / rect.height) * 100;
    setIsAnnotating({ x, y });
    setAnnotationText('');
  };

  const handleSaveAnnotation = () => {
    if (!isAnnotating || !annotationText.trim()) return;
    const next = {
      id: `${Date.now()}`,
      x: isAnnotating.x,
      y: isAnnotating.y,
      label: annotationText.trim(),
      color: '#38bdf8',
    };
    setAnnotations((prev) => [...prev, next]);
    setIsAnnotating(null);
    setAnnotationText('');
  };

  const modelStatus = useMemo(() => ({
    name: 'MRI segmentation model',
    version: 'not connected',
    detail: activePresetId === 'none' ? 'No model endpoint connected' : 'Model endpoint not yet connected'
  }), [activePresetId]);

  const sliceLabel = selectedStudy ? `${selectedStudy.name} • slice ${selectedSlice + 1}/${Math.max(selectedStudy.sliceCount, 1)}` : 'No study loaded';

  return (
    <ModulePanel id="brain-tumor-detection-module">
      <ModuleHeader
        icon={<Brain className="w-6 h-6" />}
        iconAccent="rose"
        title="NeuroVision MRI Analysis"
        subtitle="MODULE 01: SEGMENTATION & MASS BOUNDING INDEX"
        statusLabel="RESNET3D_BACKBONE"
      />

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 flex-1">
        <div className="lg:col-span-12">
          <ClinicalSafetyBanner
            modelName={modelStatus.name}
            modelVersion={modelStatus.version}
            status={modelStatus.detail}
            uncertainty="Segmentation confidence is not presented as clinical output."
            abstention="No lesion classification or confidence score is surfaced as actionable clinical evidence."
            showAcknowledgement
            acknowledged={acknowledged}
            onAcknowledgementChange={setAcknowledged}
          />
        </div>
        {/* Left Column - MRI Canvas Viewer */}
        <div className="lg:col-span-7 flex flex-col justify-between bg-slate-950/50 rounded-xl p-4 border border-slate-800/60">
          <div className="flex items-center justify-between mb-3 text-[10px] text-slate-400 font-mono tracking-wider">
            <span>{viewMode === '2d' ? 'AXIAL SCAN VIEW T2-FLAIR' : '3D VOLUMETRIC VIEW'}</span>
            <span className="text-rose-400 font-bold uppercase">{activePreset.name}</span>
          </div>

          {/* MRI Viewer */}
          <div className="relative aspect-square max-w-[340px] mx-auto w-full bg-slate-900 rounded-lg border border-slate-800 overflow-hidden">
            {viewMode === '2d' ? (
              <>
                <div
                  className="absolute inset-0 cursor-crosshair"
                  onClick={handleViewerClick}
                  style={{
                    background: `linear-gradient(135deg, rgba(15,23,42,1), rgba(51,65,85,0.95))`,
                  }}
                >
                  <div className="absolute inset-0 flex items-center justify-center text-center px-6">
                    <div className="rounded-xl border border-slate-700 bg-slate-950/70 px-4 py-5 shadow-lg max-w-sm">
                      <div className="flex items-center justify-center gap-2 text-slate-200 mb-2">
                        <FileText className="w-4 h-4 text-amber-400" />
                        <span className="text-[11px] font-semibold uppercase tracking-wider">Research imaging viewer</span>
                      </div>
                      <p className="text-[11px] leading-relaxed text-slate-400">
                        Upload a DICOM or NIfTI study to enable slice browsing, window/level, overlay toggles, and annotations. This screen is marked Research Use Only until clinical safety controls are added.
                      </p>
                      <p className="mt-2 text-[10px] text-amber-300 font-mono">{uploadMessage}</p>
                    </div>
                  </div>
                  {selectedStudy && (
                    <div className="absolute inset-0 flex items-center justify-center">
                      <div className="w-full h-full border border-slate-800/80 rounded-lg" style={{
                        backgroundImage: 'linear-gradient(45deg, rgba(30,41,59,0.95) 25%, transparent 25%), linear-gradient(-45deg, rgba(30,41,59,0.95) 25%, transparent 25%), linear-gradient(45deg, transparent 75%, rgba(30,41,59,0.95) 75%), linear-gradient(-45deg, transparent 75%, rgba(30,41,59,0.95) 75%)',
                        backgroundSize: '24px 24px',
                        backgroundPosition: '0 0, 0 12px, 12px -12px, -12px 0px',
                      }} />
                    </div>
                  )}
                  {showSaliency && overlayMode === 'segmentation' && activePresetId !== 'none' && (
                    <div className="absolute inset-0 flex items-center justify-center pointer-events-none">
                      <div className="w-2/3 h-2/3 rounded-full border-4 border-rose-400/70 shadow-[0_0_40px_rgba(248,113,113,0.35)]" />
                    </div>
                  )}
                  {isAnnotating && (
                    <div className="absolute rounded-full border border-sky-400/70 w-4 h-4" style={{ left: `${isAnnotating.x}%`, top: `${isAnnotating.y}%`, transform: 'translate(-50%, -50%)' }} />
                  )}
                  {annotations.map((ann) => (
                    <div key={ann.id} className="absolute text-[10px] text-slate-100 px-2 py-1 rounded border" style={{ left: `${ann.x}%`, top: `${ann.y}%`, transform: 'translate(-50%, -50%)', backgroundColor: `${ann.color}22`, borderColor: ann.color }}>
                      {ann.label}
                    </div>
                  ))}
                </div>
                {isAnnotating && (
                  <div className="absolute left-3 top-3 z-20 w-48 rounded-lg border border-slate-700 bg-slate-950/90 p-2 shadow-xl">
                    <input
                      autoFocus
                      type="text"
                      value={annotationText}
                      onChange={(event) => setAnnotationText(event.target.value)}
                      onKeyDown={(event) => {
                        if (event.key === 'Enter') handleSaveAnnotation();
                        if (event.key === 'Escape') {
                          setIsAnnotating(null);
                          setAnnotationText('');
                        }
                      }}
                      placeholder="Annotation"
                      className="w-full rounded border border-slate-700 bg-slate-900 px-2 py-1 text-[10px] text-slate-100 focus:border-sky-500"
                    />
                    <div className="mt-2 flex gap-2">
                      <button onClick={() => setIsAnnotating(null)} className="flex-1 rounded bg-slate-800 px-2 py-1 text-[10px] text-slate-300">Cancel</button>
                      <button onClick={handleSaveAnnotation} className="flex-1 rounded bg-sky-600 px-2 py-1 text-[10px] text-white">Save</button>
                    </div>
                  </div>
                )}
              </>
            ) : (
              <BrainModel3D tumorPreset={activePresetId} tumorCoords={activePreset.coordinates} />
            )}
          </div>

          {/* Image controls */}
          <div className="mt-3 space-y-3">
            <div className="flex items-center justify-between gap-2">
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
                onClick={() => fileInputRef.current?.click()}
                className="flex-1 text-center py-1.5 px-3 rounded text-xs font-mono transition-colors border bg-slate-900 border-slate-800 text-slate-300 hover:bg-slate-800"
              >
                <Upload className="w-3.5 h-3.5 inline mr-1.5" />
                {uploading ? 'Uploading…' : 'Upload Study'}
              </button>
              <input ref={fileInputRef} type="file" accept=".dcm,.dicom,.nii,.nii.gz,.nrrd,.mha,.mhd" className="hidden" onChange={handleUpload} />
            </div>
            <div className="flex items-center gap-2">
              <button onClick={() => setSelectedSlice((prev) => Math.max(0, prev - 1))} className="rounded border border-slate-700 bg-slate-900 px-2 py-1 text-slate-300"><ChevronLeft className="w-3.5 h-3.5" /></button>
              <div className="flex-1 rounded border border-slate-800 bg-slate-950 px-3 py-2 text-[10px] font-mono text-slate-400">
                {sliceLabel}
              </div>
              <button onClick={() => setSelectedSlice((prev) => prev + 1)} className="rounded border border-slate-700 bg-slate-900 px-2 py-1 text-slate-300"><ChevronRight className="w-3.5 h-3.5" /></button>
            </div>
            <div className="grid grid-cols-2 gap-2 text-[10px] font-mono text-slate-400">
              <label className="rounded border border-slate-800 bg-slate-950 p-2">
                <div className="mb-1 flex items-center gap-1"><SlidersHorizontal className="w-3 h-3" /> Window/Level</div>
                <input type="range" min="50" max="800" value={windowWidth} onChange={(event) => setWindowWidth(Number(event.target.value))} className="w-full accent-sky-500" />
                <div className="mt-1 text-[9px]">W {windowWidth}</div>
                <input type="range" min="-100" max="200" value={windowLevel} onChange={(event) => setWindowLevel(Number(event.target.value))} className="w-full accent-sky-500" />
                <div className="mt-1 text-[9px]">L {windowLevel}</div>
              </label>
              <label className="rounded border border-slate-800 bg-slate-950 p-2">
                <div className="mb-1 flex items-center gap-1"><Layers className="w-3 h-3" /> Overlay</div>
                <select value={overlayMode} onChange={(event) => setOverlayMode(event.target.value as 'none' | 'segmentation')} className="w-full rounded border border-slate-700 bg-slate-900 px-2 py-1 text-slate-100">
                  <option value="none">None</option>
                  <option value="segmentation">Segmentation (stub)</option>
                </select>
              </label>
            </div>
            <div className="flex items-center justify-between gap-2">
              <button onClick={() => setShowSaliency((prev) => !prev)} className={`flex-1 rounded border px-3 py-2 text-[10px] font-semibold ${showSaliency ? 'border-amber-500/30 bg-amber-500/10 text-amber-300' : 'border-slate-700 bg-slate-900 text-slate-300'}`}>
                <Sparkles className="mr-1 inline w-3.5 h-3.5" />{showSaliency ? 'Hide overlay' : 'Show overlay'}
              </button>
              <button onClick={() => setIsAnnotating({ x: 50, y: 50 })} className="flex-1 rounded border border-slate-700 bg-slate-900 px-3 py-2 text-[10px] font-semibold text-slate-300">
                <PenSquare className="mr-1 inline w-3.5 h-3.5" />Annotate
              </button>
            </div>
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
                <span className="text-[9px] font-mono text-slate-500 uppercase tracking-wider">Model</span>
                <div className={`text-xs font-mono font-bold mt-0.5 ${activePresetId === 'none' ? 'text-emerald-400' : 'text-amber-400'}`}>
                  {modelStatus.name}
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

            <div className="rounded border border-slate-800/80 bg-slate-950/60 p-3 text-[10px] font-mono text-slate-400 uppercase tracking-wider">
              <div className="mb-1 text-slate-500">MODEL VERSION</div>
              <div className="text-slate-200">{modelStatus.version}</div>
              <div className="mt-2 text-[9px] normal-case tracking-normal text-slate-400">{modelStatus.detail}</div>
            </div>

            {/* Explanation box */}
            <div className="bg-slate-950/60 p-3 rounded border border-slate-800/80 text-[11px] text-slate-300 leading-relaxed font-sans">
              <p>{activePreset.description}</p>
            </div>
          </div>

          {/* MRI AD Pipeline Result */}
          <div className="rounded-xl border border-slate-800 bg-slate-950/80 p-4 space-y-3">
            <div className="flex items-center justify-between gap-2">
              <div>
                <div className="text-[10px] font-mono uppercase tracking-wide text-slate-500">MRI AD Pipeline</div>
                <div className="text-sm font-semibold text-slate-100">Segmentation + Explainability</div>
              </div>
              <div className="text-[10px] font-mono text-slate-400">{pipelineLoading ? 'Running...' : pipelineResult ? 'Ready' : 'Awaiting scan'}</div>
            </div>
            {pipelineError ? (
              <div className="rounded-xl border border-rose-500/30 bg-rose-500/5 p-3 text-[11px] text-rose-200">{pipelineError}</div>
            ) : pipelineResult ? (
              <div className="space-y-3">
                <div className="rounded-lg border border-slate-800 bg-slate-900 p-3">
                  <div className="mb-2 text-[10px] font-mono uppercase tracking-wide text-slate-500">Overlay Preview</div>
                  <img src={pipelineResult.overlay_image_data} alt="MRI segmentation overlay" className="w-full rounded-md border border-slate-800" />
                </div>
                <div className="grid gap-2 text-[10px] text-slate-300">
                  <div className="rounded-lg bg-slate-900/80 p-3 border border-slate-800">
                    <div className="font-semibold text-slate-100">Model confidence</div>
                    <div className="mt-1 text-sm text-emerald-300">{(pipelineResult.confidence * 100).toFixed(1)}%</div>
                  </div>
                  <div className="rounded-lg bg-slate-900/80 p-3 border border-slate-800">
                    <div className="font-semibold text-slate-100">Key explainability features</div>
                    <ul className="mt-2 space-y-1 text-slate-400">
                      {pipelineResult.feature_importance.slice(0, 3).map((item) => (
                        <li key={item.feature} className="flex items-center justify-between gap-2 text-[11px]">
                          <span>{item.feature}</span>
                          <span className="text-slate-200">{item.importance.toFixed(3)}</span>
                        </li>
                      ))}
                    </ul>
                  </div>
                </div>
                <div className="rounded-lg border border-slate-800 bg-slate-900/70 p-3 text-[10px] text-slate-400">
                  <div className="font-semibold text-slate-100">Disclaimer</div>
                  <p className="mt-2 leading-relaxed">{pipelineResult.disclaimer}</p>
                </div>
              </div>
            ) : (
              <div className="rounded-xl border border-dashed border-slate-800 p-3 text-[11px] text-slate-500">
                Upload a NIfTI or DICOM scan and the dashboard will run the Phase 6 MRI AD pipeline to generate a segmentation overlay and explainability summary.
              </div>
            )}
          </div>

          {/* Safety disclaimer banner */}
          <div className="flex items-start p-3 bg-rose-500/5 border border-rose-500/10 rounded-lg text-[10px] font-mono text-rose-300/80 leading-relaxed uppercase">
            <AlertTriangle className="w-3.5 h-3.5 mr-2 text-rose-400 flex-shrink-0 mt-0.5" />
            <span>
              <strong>Research Use Only:</strong> No model endpoint is connected. Segmentation overlays are non-diagnostic placeholders until a versioned MRI inference endpoint is mounted.
            </span>
          </div>
          <div className="rounded-xl border border-slate-800 bg-slate-900/40 p-3 text-[10px] text-slate-400 font-mono">
            <div className="mb-2 flex items-center gap-2 text-slate-300"><ShieldCheck className="w-3.5 h-3.5" /> Provenance</div>
            <div className="space-y-1">
              <div>Study: {selectedStudy?.name || 'No study loaded'}</div>
              <div>Source: {selectedStudy?.source || 'No source recorded'}</div>
              <div>Uploaded: {selectedStudy ? new Date(selectedStudy.uploadedAt).toLocaleString() : '—'}</div>
              <div>Uploader: {selectedStudy?.uploader || '—'}</div>
              <div>Pipeline: {selectedStudy?.pipelineVersion || '—'}</div>
            </div>
          </div>
        </div>
      </div>
    </ModulePanel>
  );
}
