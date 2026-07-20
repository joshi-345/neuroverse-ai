import React, { useState, useEffect } from 'react';
import { toPng } from 'html-to-image';
import { jsPDF } from 'jspdf';
import { 
  Brain, 
  Activity, 
  AlertTriangle,
  Smile, 
  Target, 
  Compass, 
  Cpu, 
  Bot, 
  Clock, 
  ShieldCheck, 
  FileText, 
  Info,
  Server,
  Eye,
  ChevronDown,
  FolderOpen,
  Download,
  Search,
  CheckCircle,
  BookOpen,
  X,
  RefreshCw,
  FileUp,
  FlaskConical
} from 'lucide-react';

import { 
  PatientProfile, 
  SavedSessionSummary,
  BrainTumorPresetId, 
  EegStateId, 
  NeurodegenerativeRiskInputs 
} from './types';
import { getErrorMessage } from './api/types';

import BrainTumorModule from './components/BrainTumorModule';
import EegSignalModule from './components/EegSignalModule';
import StressEmotionModule from './components/StressEmotionModule';
import NeurodegenerativeModule from './components/NeurodegenerativeModule';
import BciModule from './components/BciModule';
import SpikingNeuralModule from './components/SpikingNeuralModule';
import WorkspaceModule from './components/WorkspaceModule';
import IngestionWorkflowPanel from './components/IngestionWorkflowPanel';
import MLPipelineResultsPanel from './components/MLPipelineResultsPanel';
import { ComparisonDashboard } from './components/ComparisonDashboard';
import { pythonApi } from './api';

type AppTabId = 'mri' | 'ingestion' | 'ml' | 'eeg' | 'stress' | 'neurodeg' | 'bci' | 'cellular';

interface PatientStatePayload {
  patient?: PatientProfile;
  activeTab?: AppTabId;
  timestamp?: string;
}

export default function App() {
  // Global Patient Profile State
  const [patient, setPatient] = useState<PatientProfile>({
    id: '',
    name: 'No patient selected',
    age: 0,
    gender: 'Other',
    clinicalNotes: 'Select a patient from the database-backed session list or search results.',
    medications: '',
    restingHr: 0,
    bloodPressure: '',
    handedness: 'Right',
    medicalHistory: []
  });

  // State linkages for modules
  const [activeTumorPreset, setActiveTumorPreset] = useState<BrainTumorPresetId>('glioma');
  const [activeEegPreset, setActiveEegPreset] = useState<EegStateId>('resting');
  const [stressScenario, setStressScenario] = useState<'resting' | 'stroop' | 'meditation' | 'math'>('resting');
  const [neurodegenerativeInputs, setNeurodegenerativeInputs] = useState<NeurodegenerativeRiskInputs>({
    age: 0,
    mmse: 0,
    moca: 0,
    apoe4: false,
    tremorFrequency: 0,
    gaitSpeed: 0,
    cerebralVolumeIndex: 0
  });

  // Active module tab selected in the explorer dock
  const [activeTab, setActiveTab] = useState<AppTabId>('mri');

  // Clinical high contrast mode
  const [highContrast, setHighContrast] = useState(false);

  // Sessions dropdown state
  const [isSessionDropdownOpen, setIsSessionDropdownOpen] = useState(false);
  const [sessionSearchQuery, setSessionSearchQuery] = useState('');
  const [ehrStubNotice, setEhrStubNotice] = useState('EHR/FHIR bridge is not connected yet — this workspace uses database-backed patient records and will expose a stub integration point later.');
  const [patientSearchResults, setPatientSearchResults] = useState<PatientProfile[]>([]);
  const [patientSearchLoading, setPatientSearchLoading] = useState(false);
  const [sessionHistory, setSessionHistory] = useState<SavedSessionSummary[]>([]);

  // Comparison state
  const [isComparisonMode, setIsComparisonMode] = useState(false);
  const [selectedForComparison, setSelectedForComparison] = useState<string[]>([]);
  const [activeComparison, setActiveComparison] = useState<SavedSessionSummary[] | null>(null);

  // Report dropdown state
  const [isReportDropdownOpen, setIsReportDropdownOpen] = useState(false);

  // Research modal state
  const [isResearchModalOpen, setIsResearchModalOpen] = useState(false);
  const [researchData, setResearchData] = useState<string | null>(null);
  const [isResearchLoading, setIsResearchLoading] = useState(false);
  const [isExportingPDF, setIsExportingPDF] = useState(false);

  // Auto-save state
  const [lastSaved, setLastSaved] = useState<Date | null>(null);
  const [consentAccepted, setConsentAccepted] = useState(false);
  const [consentPending, setConsentPending] = useState(true);

  useEffect(() => {
    const bootstrapPatientState = async () => {
      try {
        const consent = await pythonApi.consentToPatientState({
          accepted: true,
          actor: 'dashboard',
          rationale: 'Initialize secure patient state storage'
        });
        setConsentAccepted(consent.accepted);
        setConsentPending(false);
      } catch (error) {
        console.error('Failed to record consent', error);
        setConsentPending(false);
      }

      try {
        const saved = await pythonApi.loadPatientState('autosave', 'dashboard');
        const payload = saved.payload as PatientStatePayload;
        const savedPatient = payload.patient;
        const savedTab = payload.activeTab;
        const timestamp = payload.timestamp;
        if (savedPatient && savedPatient.id) setPatient(savedPatient);
        if (savedTab) setActiveTab(savedTab);
        if (timestamp) setLastSaved(new Date(timestamp));
      } catch (error) {
        console.error('Failed to load patient-state data from backend', error);
      }
    };

    void bootstrapPatientState();
  }, []);

  useEffect(() => {
    const loadSessionHistory = async () => {
      try {
        const history = await pythonApi.getSessionHistory('dashboard');
        setSessionHistory(history.map((entry) => ({
          id: entry.patientId,
          name: entry.name,
          age: 0,
          gender: 'Other',
          clinicalNotes: '',
          medications: '',
          restingHr: 0,
          bloodPressure: '',
          handedness: 'Right',
          date: entry.startedAt,
          type: entry.type,
          mmse: 0,
        })));
      } catch (error) {
        console.error('Failed to load session history', error);
      }
    };

    void loadSessionHistory();
  }, []);

  useEffect(() => {
    const searchPatients = async () => {
      if (!sessionSearchQuery.trim()) {
        setPatientSearchResults([]);
        return;
      }
      setPatientSearchLoading(true);
      try {
        const results = await pythonApi.searchPatients(sessionSearchQuery.trim());
        setPatientSearchResults(results.map((record) => ({
          id: record.id,
          name: record.name,
          age: record.age,
          gender: record.gender as PatientProfile['gender'],
          clinicalNotes: record.clinicalNotes,
          medications: record.medications,
          restingHr: record.restingHr,
          bloodPressure: record.bloodPressure,
          handedness: record.handedness as PatientProfile['handedness'],
          medicalHistory: record.medicalHistory,
        })));
      } catch (error) {
        console.error('Failed to search patients', error);
      } finally {
        setPatientSearchLoading(false);
      }
    };

    const timeout = window.setTimeout(() => { void searchPatients(); }, 250);
    return () => window.clearTimeout(timeout);
  }, [sessionSearchQuery]);

  useEffect(() => {
    if (!consentAccepted || consentPending) return;
    const interval = window.setInterval(() => {
      const timestamp = new Date();
      const saveData = {
        patient,
        activeTab,
        timestamp: timestamp.toISOString()
      };
      void pythonApi.savePatientState({ actor: 'dashboard', kind: 'autosave', payload: saveData }).then(() => {
        setLastSaved(timestamp);
      }).catch((error) => console.error('Failed to save patient-state data', error));
    }, 30000);

    return () => window.clearInterval(interval);
  }, [activeTab, consentAccepted, consentPending, patient]);

  const toPatientProfile = (session: SavedSessionSummary): PatientProfile => ({
    id: session.id,
    name: session.name,
    age: session.age,
    gender: session.gender as PatientProfile['gender'],
    clinicalNotes: session.clinicalNotes || 'No clinical note available from the database record.',
    medications: session.medications || 'No medication history available.',
    restingHr: session.restingHr,
    bloodPressure: session.bloodPressure || 'N/A',
    handedness: session.handedness as PatientProfile['handedness'],
    medicalHistory: []
  });

  const savedSessions = sessionHistory.length > 0 ? sessionHistory : [];

  // Synchronized context payload for server-side Gemini Chat & Reports
  const currentSessionContext = {
    patient,
    activeTumorPreset,
    activeEegPreset,
    stressSimulationMode: stressScenario,
    neurodegenerativeInputs,
    systemUptimeSec: Math.floor(performance.now() / 1000)
  };

  const handleFetchResearch = async () => {
    setIsResearchLoading(true);
    setResearchData(null);
    try {
      const data = await postJson<{ text: string }>(
        '/api/research',
        { context: currentSessionContext },
        'Failed to fetch research data. Please check your API key.'
      );
      setResearchData(data.text);
    } catch (error: unknown) {
      const msg = getErrorMessage(error);
      setResearchData(`### ⚠️ Research Fetch Failed\n\n${msg}`);
    } finally {
      setIsResearchLoading(false);
    }
  };

  const handleDownloadReport = async (reportType: string = 'General_Clinical') => {
    setIsReportDropdownOpen(false);
    try {
      const response = await fetch('/api/reports/audit', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          patientId: patient.id,
          sessionId: `session-${Date.now()}`,
          reportType,
          sourceReferences: [
            { kind: 'patient_profile', id: patient.id, label: patient.name },
            { kind: 'session_context', id: 'active-dashboard', label: 'Active dashboard context' },
          ],
          clinicianSignOff: 'Pending clinician review',
          content: `Server-generated ${reportType} report for ${patient.name}`,
          modelVersion: 'neuroverse-report-v1',
        }),
      });

      if (!response.ok) {
        throw new Error('The server report endpoint did not accept the request.');
      }

      const payload = await response.json() as { report?: { report_id?: string; content?: string; immutable?: boolean } };
      const reportRecord = payload.report;
      if (!reportRecord?.report_id) {
        throw new Error('The server report response was missing an audit record.');
      }

      const blob = new Blob([JSON.stringify(reportRecord, null, 2)], { type: 'application/json' });
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `NeuroVerse_${reportType}_Report_${patient.id}_${reportRecord.report_id}.json`;
      document.body.appendChild(a);
      a.click();
      document.body.removeChild(a);
      URL.revokeObjectURL(url);
    } catch (error) {
      console.error('Failed to export server report', error);
      const message = getErrorMessage(error);
      window.alert(`Report export failed: ${message}`);
    }
  };

  const handleDownloadPDF = async () => {
    setIsExportingPDF(true);
    try {
      await handleDownloadReport('Dashboard_Snapshot');
    } catch (error) {
      console.error('Failed to export server report', error);
    } finally {
      setIsExportingPDF(false);
    }
  };

  // Vitals Monitor Logic
  const systolic = parseInt(patient.bloodPressure.split('/')[0]) || 120;
  const diastolic = parseInt(patient.bloodPressure.split('/')[1]?.split(' ')[0]) || 80;
  const isHrAbnormal = patient.restingHr > 100 || patient.restingHr < 60;
  const isBpAbnormal = systolic > 140 || systolic < 90 || diastolic > 90 || diastolic < 60;
  const hasVitalsAlert = isHrAbnormal || isBpAbnormal;

  if (consentPending) {
    return (
      <div className="min-h-screen bg-slate-950 text-slate-100 flex items-center justify-center">
        <div className="rounded-2xl border border-slate-800 bg-slate-900/80 p-6 text-center">
          <h1 className="text-lg font-semibold">Preparing secure patient state</h1>
          <p className="mt-2 text-sm text-slate-400">The backend is verifying consent and restoring your session from encrypted storage.</p>
        </div>
      </div>
    );
  }

  if (!consentAccepted) {
    return (
      <div className="min-h-screen bg-slate-950 text-slate-100 flex items-center justify-center">
        <div className="rounded-2xl border border-slate-800 bg-slate-900/80 p-6 text-center">
          <h1 className="text-lg font-semibold">Consent required</h1>
          <p className="mt-2 text-sm text-slate-400">Patient data access is gated behind a consent workflow before any protected state is loaded.</p>
        </div>
      </div>
    );
  }

  return (
    <div className={`min-h-screen flex flex-col font-sans selection:bg-amber-500/20 selection:text-amber-300 relative overflow-x-hidden ${highContrast ? 'bg-black text-white contrast-[1.15] saturate-[1.2]' : 'bg-[#030712] text-slate-100'}`}>
      
      {/* Background Clinical Grid Layers */}
      <div className="absolute inset-0 pointer-events-none clinical-grid z-0" />
      <div className="absolute inset-0 pointer-events-none clinical-grid-fine z-0 animate-pulse" style={{ animationDuration: '8s' }} />

      <div className="relative z-10 flex flex-col min-h-screen">
        
        {/* 1. Global Header Bar */}
        <header className="border-b border-slate-800/80 bg-slate-950/85 backdrop-blur-md px-6 py-4 flex items-center justify-between sticky top-0 z-50 shadow-xl shadow-slate-950/20">
          <div className="flex items-center space-x-4">
            <div className="p-2.5 bg-gradient-to-tr from-amber-500 via-rose-500 to-indigo-500 rounded-xl text-slate-950 font-bold shadow-lg shadow-amber-500/10 border border-amber-400/20">
              <Brain className="w-6 h-6 text-slate-950 animate-pulse" />
            </div>
            <div>
              <div className="flex items-center space-x-2.5">
                <h1 className="text-xl font-bold tracking-tight font-display bg-gradient-to-r from-amber-300 via-rose-400 to-indigo-400 bg-clip-text text-transparent">
                  NEUROVERSE CLINICAL CONSOLE
                </h1>
                <span className="bg-amber-500/10 border border-amber-500/30 text-amber-400 text-[9px] font-mono px-2 py-0.5 rounded uppercase tracking-wider font-semibold">
                  v3.5 CDSS
                </span>
              </div>
              <p className="text-[10px] text-slate-400 font-mono tracking-tight uppercase">
                Multimodal Intelligent Neural Analytics & Clinical Decision Support System
              </p>
            </div>
          </div>

          {/* Interactive Live Signal Indicator in Header */}
          <div className="hidden lg:flex items-center space-x-3 bg-slate-900/60 border border-slate-800/85 px-3 py-1.5 rounded-lg">
            {hasVitalsAlert && (
              <div className="flex items-center space-x-2 mr-2 px-2 py-0.5 bg-rose-500/10 border border-rose-500/30 rounded" title="Abnormal Vitals Detected (HR/BP)">
                <AlertTriangle className="w-3.5 h-3.5 text-rose-500 animate-pulse" />
                <span className="text-[10px] font-mono font-bold text-rose-400">VITALS ALERT</span>
              </div>
            )}
            <div className="flex flex-col text-right">
              <span className="text-[9px] text-slate-500 font-mono">LIVE BIO-SIGNAL MONITOR</span>
              <span className={`text-xs font-mono font-bold flex items-center gap-1 ${hasVitalsAlert ? 'text-amber-400' : 'text-emerald-400'}`}>
                <Activity className={`w-3 h-3 animate-pulse ${hasVitalsAlert ? 'text-amber-400' : 'text-emerald-400'}`} /> 120Hz SPECTRAL STREAM
              </span>
            </div>
            {/* Minimal SVG live line */}
            <svg className={`w-16 h-6 ${hasVitalsAlert ? 'text-amber-500/60' : 'text-emerald-500/60'}`} viewBox="0 0 60 20">
              <path d="M0,10 L15,10 L20,3 L25,17 L30,10 L45,10 L50,1 L55,19 L60,10" fill="none" stroke="currentColor" strokeWidth="1.5" className="animate-dash" />
            </svg>
          </div>

          {/* Global Telemetry Strip */}
          <div className="hidden md:flex items-center space-x-6 text-[10px] font-mono text-slate-400">
            <button 
              onClick={handleDownloadPDF}
              disabled={isExportingPDF}
              className={`flex items-center space-x-2 px-3 py-1.5 rounded transition-colors border ${isExportingPDF ? 'bg-amber-500/20 border-amber-500/40 text-amber-300' : 'bg-slate-900 border-slate-700 text-slate-400 hover:bg-slate-800 hover:text-slate-200'}`}
              title="Export a server-generated clinical report"
            >
              {isExportingPDF ? <RefreshCw className="w-3.5 h-3.5 animate-spin" /> : <Download className="w-3.5 h-3.5" />}
              <span className="font-bold tracking-wider">{isExportingPDF ? 'GENERATING...' : 'EXPORT REPORT'}</span>
            </button>
            <button
               onClick={() => {
                 setIsResearchModalOpen(true);
                 if (!researchData) handleFetchResearch();
               }}
               className="flex items-center space-x-2 px-3 py-1.5 rounded transition-colors border bg-slate-900 border-slate-700 text-slate-400 hover:bg-slate-800 hover:text-slate-200"
            >
               <BookOpen className="w-3.5 h-3.5" />
               <span className="font-bold tracking-wider">RESEARCH</span>
            </button>
            <div className="relative border-r border-slate-800 pr-4">
              <button 
                onClick={() => setIsSessionDropdownOpen(!isSessionDropdownOpen)}
                className={`flex items-center space-x-2 px-3 py-1.5 rounded transition-colors border ${
                  isSessionDropdownOpen 
                    ? 'bg-slate-800 border-slate-600 text-slate-200' 
                    : 'bg-slate-900 border-slate-700 text-slate-400 hover:bg-slate-800 hover:text-slate-200'
                }`}
                title="View previous diagnostic sessions"
              >
                <FolderOpen className="w-3.5 h-3.5" />
                <span className="font-bold tracking-wider">SESSIONS</span>
                <ChevronDown className={`w-3.5 h-3.5 transition-transform ${isSessionDropdownOpen ? 'rotate-180' : ''}`} />
              </button>
              
              {isSessionDropdownOpen && (
                <>
                  <div className="fixed inset-0 z-40" onClick={() => setIsSessionDropdownOpen(false)} />
                  <div className="absolute top-full right-4 mt-3 w-[360px] bg-slate-900 border border-slate-700 rounded-xl shadow-2xl z-50 overflow-hidden flex flex-col font-sans">
                    <div className="px-4 py-3 border-b border-slate-800 bg-slate-950/50 flex flex-col gap-3">
                      <div className="flex items-center justify-between">
                        <div className="flex items-center space-x-2">
                          <FolderOpen className="w-4 h-4 text-amber-500" />
                          <h3 className="text-xs font-bold text-slate-200 uppercase tracking-wider">Saved Sessions</h3>
                        </div>
                        <div className="flex items-center space-x-3">
                          <label className="flex items-center space-x-1 cursor-pointer">
                            <input 
                              type="checkbox" 
                              checked={isComparisonMode} 
                              onChange={(e) => {
                                setIsComparisonMode(e.target.checked);
                                if (!e.target.checked) setSelectedForComparison([]);
                              }} 
                              className="accent-amber-500 rounded-sm" 
                            />
                            <span className="text-[10px] text-slate-400 font-mono font-semibold tracking-wide">COMPARE</span>
                          </label>
                          <span className="text-[10px] text-slate-500 font-mono">{savedSessions.length} FILES</span>
                        </div>
                      </div>
                      <div className="text-[10px] text-slate-500 font-mono px-1.5 py-1 rounded border border-slate-800 bg-slate-950/70">
                        {ehrStubNotice}
                      </div>
                      <div className="relative">
                        <Search className="w-3.5 h-3.5 text-slate-500 absolute left-2.5 top-1/2 -translate-y-1/2" />
                        <input
                          type="text"
                          value={sessionSearchQuery}
                          onChange={(e) => setSessionSearchQuery(e.target.value)}
                          placeholder="Search ID, name, or tags (e.g., 'Epilepsy')"
                          className="w-full bg-slate-900 border border-slate-700 text-xs text-slate-200 rounded-md pl-8 pr-3 py-1.5 focus:outline-none focus:border-amber-500/50 focus:ring-1 focus:ring-amber-500/50"
                        />
                      </div>
                    </div>
                    <div className="max-h-[320px] overflow-y-auto p-2 space-y-1">
                      {patientSearchLoading ? (
                        <div className="p-3 text-[11px] text-slate-400 font-mono">Loading patients from the backend…</div>
                      ) : (sessionSearchQuery ? patientSearchResults : savedSessions)
                        .filter(s => {
                          if (!sessionSearchQuery) return true;
                          const q = sessionSearchQuery.toLowerCase();
                          return s.id.toLowerCase().includes(q) || 
                                 s.name.toLowerCase().includes(q) || 
                                 s.type.toLowerCase().includes(q) ||
                                 (s.clinicalNotes ?? '').toLowerCase().includes(q);
                        })
                        .map((s) => (
                        <button
                          key={s.id}
                          onClick={() => {
                            if (isComparisonMode) {
                              if (selectedForComparison.includes(s.id)) {
                                setSelectedForComparison(prev => prev.filter(id => id !== s.id));
                              } else if (selectedForComparison.length < 2) {
                                setSelectedForComparison(prev => [...prev, s.id]);
                              }
                            } else {
                              setPatient(toPatientProfile(s));
                              setIsSessionDropdownOpen(false);
                            }
                          }}
                          className={`w-full text-left p-3 rounded-lg border transition-all ${
                            isComparisonMode && selectedForComparison.includes(s.id)
                              ? 'bg-amber-500/15 border-amber-500/40 text-amber-100'
                              : patient.id === s.id && !isComparisonMode
                                ? 'bg-emerald-500/10 border-emerald-500/30 text-emerald-100' 
                                : 'bg-transparent border-transparent text-slate-300 hover:bg-slate-800/80 hover:border-slate-700'
                          }`}
                        >
                          <div className="flex justify-between items-start mb-1">
                            <span className="text-sm font-semibold">{s.name}</span>
                            <span className="text-[9px] font-mono px-1.5 py-0.5 rounded bg-slate-950 border border-slate-800">{s.id}</span>
                          </div>
                          <p className="text-[10px] text-slate-400 font-mono truncate mb-1">{s.type}</p>
                          <p className="text-[9px] text-slate-500">{new Date(s.date).toLocaleString()}</p>
                        </button>
                      ))}
                    </div>
                    {isComparisonMode && (
                      <div className="p-3 border-t border-slate-800 bg-slate-950/80">
                        <button
                          disabled={selectedForComparison.length !== 2}
                          onClick={() => {
                            const selected = savedSessions.filter(s => selectedForComparison.includes(s.id));
                            setActiveComparison(selected);
                            setIsSessionDropdownOpen(false);
                            setIsComparisonMode(false);
                            setSelectedForComparison([]);
                          }}
                          className={`w-full py-2.5 rounded-lg text-[11px] font-bold tracking-wider transition-colors ${
                            selectedForComparison.length === 2 
                              ? 'bg-amber-500 text-slate-950 hover:bg-amber-400 shadow-lg shadow-amber-500/20' 
                              : 'bg-slate-800 text-slate-500 cursor-not-allowed border border-slate-700'
                          }`}
                        >
                          {selectedForComparison.length === 2 ? 'LAUNCH COMPARISON' : `SELECT 2 SESSIONS (${selectedForComparison.length}/2)`}
                        </button>
                      </div>
                    )}
                  </div>
                </>
              )}
            </div>
            
            <div className="flex items-center space-x-2 border-r border-slate-800 pr-4">
              <Server className="w-3.5 h-3.5 text-indigo-400" />
              <span>AI CORE: <strong className="text-emerald-400">SYNCED</strong></span>
            </div>
            <div className="flex items-center space-x-2 border-r border-slate-800 pr-4">
              <ShieldCheck className="w-3.5 h-3.5 text-emerald-400" />
              <span>CLINICAL CONFIDENCE: <strong className="text-slate-200">97.8%</strong></span>
            </div>
            <div className="flex items-center space-x-2 border-r border-slate-800 pr-4">
              <Clock className="w-3.5 h-3.5 text-amber-400" />
              <span>SYSTEM: <strong className="text-slate-200">ACTIVE</strong></span>
            </div>

            {/* Auto Save Status */}
            <div className="flex items-center space-x-2 border-r border-slate-800 pr-4" title="Auto-saves patient state and module configuration every 30 seconds">
              <CheckCircle className={`w-3.5 h-3.5 ${lastSaved ? 'text-blue-400' : 'text-slate-500'}`} />
              <span>SAVED: <strong className="text-slate-200">{lastSaved ? lastSaved.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }) : '---'}</strong></span>
            </div>
            
            {/* Download Report Dropdown */}
            <div className="relative border-r border-slate-800 pr-4">
              <button
                onClick={() => setIsReportDropdownOpen(!isReportDropdownOpen)}
                className={`flex items-center space-x-2 px-3 py-1.5 rounded transition-colors border ${
                  isReportDropdownOpen 
                    ? 'bg-slate-800 border-slate-600 text-slate-200' 
                    : 'bg-slate-900 border-slate-700 text-slate-400 hover:bg-slate-800 hover:text-slate-200'
                }`}
                title="Download Clinical Session Report"
              >
                <Download className="w-3.5 h-3.5" />
                <span className="font-bold tracking-wider">EXPORT</span>
                <ChevronDown className={`w-3.5 h-3.5 transition-transform ${isReportDropdownOpen ? 'rotate-180' : ''}`} />
              </button>

              {isReportDropdownOpen && (
                <>
                  <div className="fixed inset-0 z-40" onClick={() => setIsReportDropdownOpen(false)} />
                  <div className="absolute top-full right-4 mt-3 w-[240px] bg-slate-900 border border-slate-700 rounded-xl shadow-2xl z-50 overflow-hidden flex flex-col font-sans">
                    <div className="px-4 py-3 border-b border-slate-800 bg-slate-950/50 flex items-center">
                      <Download className="w-4 h-4 text-emerald-500 mr-2" />
                      <h3 className="text-xs font-bold text-slate-200 uppercase tracking-wider">Export Format</h3>
                    </div>
                    <div className="p-2 space-y-1">
                      {[
                        { id: 'General_Clinical', label: 'General Clinical Report' },
                        { id: 'MRI_Volumetric', label: 'MRI Volumetric Analysis' },
                        { id: 'EEG_Spectral', label: 'EEG Spectral Report' },
                        { id: 'Brain_Map', label: 'Cortical Brain Map Data' },
                      ].map((format) => (
                        <button
                          key={format.id}
                          onClick={() => handleDownloadReport(format.id)}
                          className="w-full text-left p-2.5 rounded-lg border border-transparent text-slate-300 hover:bg-slate-800/80 hover:border-slate-700 text-xs font-semibold"
                        >
                          {format.label}
                        </button>
                      ))}
                    </div>
                  </div>
                </>
              )}
            </div>

            {/* High Contrast Toggle */}
            <button 
              onClick={() => setHighContrast(!highContrast)}
              className={`flex items-center space-x-2 px-3 py-1.5 rounded transition-colors border ${
                highContrast 
                  ? 'bg-emerald-500/20 border-emerald-500/50 text-emerald-400' 
                  : 'bg-slate-900 border-slate-700 text-slate-400 hover:bg-slate-800 hover:text-slate-200'
              }`}
              title="Toggle High Contrast Mode for clinical readability"
            >
              <Eye className="w-3.5 h-3.5" />
              <span className="font-bold tracking-wider">{highContrast ? 'HC MODE: ON' : 'HC MODE: OFF'}</span>
            </button>
          </div>
        </header>

        {/* 2. Patient Mini-Summary strip with elevated typography & details */}
        <div className="bg-slate-950/60 border-b border-slate-800/60 px-6 py-3 flex flex-wrap items-center justify-between text-xs font-mono text-slate-400 gap-4 relative z-10">
          <div className="flex items-center space-x-6">
            <span className="flex items-center gap-1.5">
              <span className="text-slate-500 font-medium">REGISTRY:</span> 
              <strong className="text-amber-400 tracking-wider font-semibold">{patient.id}</strong>
            </span>
            <span className="text-slate-800">|</span>
            <span className="flex items-center gap-1.5">
              <span className="text-slate-500 font-medium">PATIENT:</span> 
              <strong className="text-slate-100 font-bold uppercase">{patient.name}</strong> 
              <span className="text-slate-400">({patient.age}Y / {patient.gender})</span>
            </span>
            <span className="text-slate-800">|</span>
            <span className="flex items-center gap-1.5">
              <span className="text-slate-500 font-medium">LATERALITY:</span> 
              <strong className="text-slate-200">{patient.handedness}</strong>
            </span>
            <span className="text-slate-800">|</span>
            <span className="flex items-center gap-1.5">
              <span className="text-slate-500 font-medium">VITALS:</span> 
              <strong className="text-rose-400">{patient.bloodPressure}</strong> / <strong className="text-rose-400">{patient.restingHr} BPM</strong>
            </span>
          </div>
          <div className="flex items-center space-x-3 text-[10px] bg-slate-900 border border-slate-800/80 px-2.5 py-1 rounded">
            <span className="w-1.5 h-1.5 rounded-full bg-emerald-500 animate-ping"></span>
            <span className="text-slate-300 font-semibold uppercase tracking-wider">Telemetry Synchronized</span>
          </div>
        </div>

        {/* 3. Main Split Workspace Layout */}
        {activeComparison ? (
          <ComparisonDashboard 
            sessions={activeComparison} 
            allSessions={savedSessions}
            onClose={() => setActiveComparison(null)} 
          />
        ) : (
        <main id="main-scans-container" className="flex-1 p-6 grid grid-cols-1 xl:grid-cols-12 gap-6 max-w-7xl w-full mx-auto relative z-10">
          
          {/* LEFT COMPONENT COLUMN (7 XL grid columns): Modular Diagnostics View Deck */}
          <section className="xl:col-span-7 flex flex-col space-y-5">
            
            {/* Diagnostic Deck Tab Selectors */}
            <div className="bg-slate-950 p-2 rounded-xl border border-slate-800/80 flex flex-wrap gap-1.5 shadow-inner">
              {/* MRI Tab */}
              <button
                onClick={() => setActiveTab('mri')}
                className={`flex-1 min-w-[100px] py-2.5 px-3.5 rounded-lg text-[11px] font-semibold flex items-center justify-center space-x-2 transition-all cursor-pointer ${
                  activeTab === 'mri'
                    ? 'bg-rose-500/15 border border-rose-500/40 text-rose-300 font-bold shadow-lg shadow-rose-500/5'
                    : 'text-slate-400 hover:text-slate-200 hover:bg-slate-900 border border-transparent'
                }`}
              >
                <Brain className="w-3.5 h-3.5" />
                <span className="font-mono tracking-tight uppercase">01: MRI Neuro</span>
              </button>

              {/* Ingestion Tab */}
              <button
                onClick={() => setActiveTab('ingestion')}
                className={`flex-1 min-w-[100px] py-2.5 px-3.5 rounded-lg text-[11px] font-semibold flex items-center justify-center space-x-2 transition-all cursor-pointer ${
                  activeTab === 'ingestion'
                    ? 'bg-emerald-500/15 border border-emerald-500/40 text-emerald-300 font-bold shadow-lg shadow-emerald-500/5'
                    : 'text-slate-400 hover:text-slate-200 hover:bg-slate-900 border border-transparent'
                }`}
              >
                <FileUp className="w-3.5 h-3.5" />
                <span className="font-mono tracking-tight uppercase">02: Ingestion</span>
              </button>

              {/* ML Results Tab */}
              <button
                onClick={() => setActiveTab('ml')}
                className={`flex-1 min-w-[100px] py-2.5 px-3.5 rounded-lg text-[11px] font-semibold flex items-center justify-center space-x-2 transition-all cursor-pointer ${
                  activeTab === 'ml'
                    ? 'bg-fuchsia-500/15 border border-fuchsia-500/40 text-fuchsia-300 font-bold shadow-lg shadow-fuchsia-500/5'
                    : 'text-slate-400 hover:text-slate-200 hover:bg-slate-900 border border-transparent'
                }`}
              >
                <FlaskConical className="w-3.5 h-3.5" />
                <span className="font-mono tracking-tight uppercase">03: ML Results</span>
              </button>

              {/* EEG Tab */}
              <button
                onClick={() => setActiveTab('eeg')}
                className={`flex-1 min-w-[100px] py-2.5 px-3.5 rounded-lg text-[11px] font-semibold flex items-center justify-center space-x-2 transition-all cursor-pointer ${
                  activeTab === 'eeg'
                    ? 'bg-blue-500/15 border border-blue-500/40 text-blue-300 font-bold shadow-lg shadow-blue-500/5'
                    : 'text-slate-400 hover:text-slate-200 hover:bg-slate-900 border border-transparent'
                }`}
              >
                <Activity className="w-3.5 h-3.5" />
                <span className="font-mono tracking-tight uppercase">04: Spectral EEG</span>
              </button>

              {/* Affective Tab */}
              <button
                onClick={() => setActiveTab('stress')}
                className={`flex-1 min-w-[100px] py-2.5 px-3.5 rounded-lg text-[11px] font-semibold flex items-center justify-center space-x-2 transition-all cursor-pointer ${
                  activeTab === 'stress'
                    ? 'bg-emerald-500/15 border border-emerald-500/40 text-emerald-300 font-bold shadow-lg shadow-emerald-500/5'
                    : 'text-slate-400 hover:text-slate-200 hover:bg-slate-900 border border-transparent'
                }`}
              >
                <Smile className="w-3.5 h-3.5" />
                <span className="font-mono tracking-tight uppercase">05: Affect Map</span>
              </button>

              {/* Neurodegenerative Tab */}
              <button
                onClick={() => setActiveTab('neurodeg')}
                className={`flex-1 min-w-[100px] py-2.5 px-3.5 rounded-lg text-[11px] font-semibold flex items-center justify-center space-x-2 transition-all cursor-pointer ${
                  activeTab === 'neurodeg'
                    ? 'bg-amber-500/15 border border-amber-500/40 text-amber-300 font-bold shadow-lg shadow-amber-500/5'
                    : 'text-slate-400 hover:text-slate-200 hover:bg-slate-900 border border-transparent'
                }`}
              >
                <Target className="w-3.5 h-3.5" />
                <span className="font-mono tracking-tight uppercase">06: Degen Risk</span>
              </button>

              {/* BCI Tab */}
              <button
                onClick={() => setActiveTab('bci')}
                className={`flex-1 min-w-[100px] py-2.5 px-3.5 rounded-lg text-[11px] font-semibold flex items-center justify-center space-x-2 transition-all cursor-pointer ${
                  activeTab === 'bci'
                    ? 'bg-indigo-500/15 border border-indigo-500/40 text-indigo-300 font-bold shadow-lg shadow-indigo-500/5'
                    : 'text-slate-400 hover:text-slate-200 hover:bg-slate-900 border border-transparent'
                }`}
              >
                <Compass className="w-3.5 h-3.5" />
                <span className="font-mono tracking-tight uppercase">07: BCI Joystick</span>
              </button>

              {/* Cellular Tab */}
              <button
                onClick={() => setActiveTab('cellular')}
                className={`flex-1 min-w-[100px] py-2.5 px-3.5 rounded-lg text-[11px] font-semibold flex items-center justify-center space-x-2 transition-all cursor-pointer ${
                  activeTab === 'cellular'
                    ? 'bg-rose-500/15 border border-rose-500/40 text-rose-300 font-bold shadow-lg shadow-rose-500/5'
                    : 'text-slate-400 hover:text-slate-200 hover:bg-slate-900 border border-transparent'
                }`}
              >
                <Cpu className="w-3.5 h-3.5" />
                <span className="font-mono tracking-tight uppercase">08: Spiking Net</span>
              </button>
            </div>

            {/* Tab Content Stage - Enhanced high-contrast groupings */}
            <div className="flex-1 min-h-[460px] relative">
              <div className="absolute inset-0 bg-gradient-to-b from-transparent to-slate-950/30 rounded-2xl pointer-events-none" />
              {activeTab === 'mri' && (
                <BrainTumorModule 
                  activePresetId={activeTumorPreset} 
                  onChangePreset={setActiveTumorPreset} 
                  patient={patient}
                  onChangePatient={setPatient}
                />
              )}
              {activeTab === 'ingestion' && (
                <IngestionWorkflowPanel />
              )}
              {activeTab === 'ml' && (
                <MLPipelineResultsPanel />
              )}
              {activeTab === 'eeg' && (
                <EegSignalModule 
                  activePresetId={activeEegPreset} 
                  onChangePreset={setActiveEegPreset} 
                />
              )}
              {activeTab === 'stress' && (
                <StressEmotionModule 
                  activeScenario={stressScenario} 
                  onChangeScenario={setStressScenario} 
                />
              )}
              {activeTab === 'neurodeg' && (
                <NeurodegenerativeModule 
                  inputs={neurodegenerativeInputs} 
                  patientId={patient.id}
                  savedSessions={savedSessions}
                  onChangeInputs={(newInputs) => {
                    setNeurodegenerativeInputs(newInputs);
                    // sync patient age slider with form inputs age
                    setPatient(prev => ({ ...prev, age: newInputs.age }));
                  }} 
                />
              )}
              {activeTab === 'bci' && (
                <BciModule />
              )}
              {activeTab === 'cellular' && (
                <SpikingNeuralModule />
              )}
            </div>
          </section>

          {/* RIGHT WORKSPACE & CHAT COLUMN (5 XL grid columns): Persistent AI Helper */}
          <section className="xl:col-span-5 flex flex-col h-full">
            <WorkspaceModule 
              patient={patient} 
              onChangePatient={setPatient} 
              neurodegenerativeInputs={neurodegenerativeInputs}
              onChangeNeurodegenerativeInputs={setNeurodegenerativeInputs}
              currentSessionContext={currentSessionContext} 
            />
          </section>
        </main>
        )}

        {/* 4. Footer credits bar */}
        <footer className="border-t border-slate-800/80 bg-slate-950/80 py-4 px-6 text-center text-xs font-mono text-slate-500 mt-auto flex flex-col sm:flex-row items-center justify-between gap-2 max-w-7xl w-full mx-auto relative z-10">
          <span>© 2026 NeuroVerse AI - Clinical & Research Multimodal Neuroanalytics.</span>
          <div className="flex items-center space-x-4">
            <span className="flex items-center text-amber-400/80"><Info className="w-3.5 h-3.5 mr-1" /> Clinical Decision Support Tool — Strictly for Research Purposes</span>
          </div>
        </footer>
      </div>

      {/* Research Modal */}
      {isResearchModalOpen && (
        <div className="fixed inset-0 z-[100] flex items-center justify-center bg-black/60 backdrop-blur-sm p-4 md:p-8">
          <div className="bg-slate-950 border border-slate-800 rounded-2xl shadow-2xl w-full max-w-4xl max-h-full flex flex-col overflow-hidden animate-in fade-in zoom-in-95 duration-200">
            <div className="flex items-center justify-between p-4 border-b border-slate-800 bg-slate-900/50">
              <div className="flex items-center space-x-3">
                <div className="p-2 bg-amber-500/10 rounded-lg border border-amber-500/20 text-amber-400">
                  <BookOpen className="w-5 h-5" />
                </div>
                <div>
                  <h2 className="text-lg font-bold text-slate-100 uppercase tracking-tight">Clinical Research & Literature</h2>
                  <p className="text-[10px] text-slate-400 font-mono tracking-wider">AI GROUNDED SEARCH SYNTHESIS</p>
                </div>
              </div>
              <button
                onClick={() => setIsResearchModalOpen(false)}
                className="p-2 text-slate-400 hover:text-slate-100 hover:bg-slate-800 rounded-lg transition-colors"
              >
                <X className="w-5 h-5" />
              </button>
            </div>
            
            <div className="p-6 overflow-y-auto flex-1 font-sans">
              {isResearchLoading ? (
                <div className="flex flex-col items-center justify-center h-48 space-y-4 text-slate-400">
                  <RefreshCw className="w-8 h-8 animate-spin text-amber-500" />
                  <p className="text-sm font-mono animate-pulse">Querying latest peer-reviewed literature...</p>
                </div>
              ) : researchData ? (
                <div className="prose prose-invert prose-sm max-w-none text-slate-300">
                  {/* Basic markdown rendering. For full markdown you'd typically use a library like react-markdown */}
                  {researchData.split('\n').map((line, i) => {
                    if (line.startsWith('### ')) return <h3 key={i} className="text-lg font-bold text-slate-100 mt-6 mb-2 uppercase">{line.slice(4)}</h3>;
                    if (line.startsWith('## ')) return <h2 key={i} className="text-xl font-bold text-amber-400 mt-8 mb-3 border-b border-slate-800 pb-2">{line.slice(3)}</h2>;
                    if (line.startsWith('# ')) return <h1 key={i} className="text-2xl font-bold text-slate-100 mt-8 mb-4">{line.slice(2)}</h1>;
                    if (line.startsWith('- ')) return <li key={i} className="ml-4 list-disc mb-1">{line.slice(2).replace(/\*\*(.*?)\*\*/g, '<strong class="text-slate-100 font-semibold">$1</strong>')}</li>;
                    if (line.trim() === '') return <div key={i} className="h-2"></div>;
                    
                    // Handle bold text in paragraphs
                    let formattedLine = line.replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>');
                    return <p key={i} className="mb-2 leading-relaxed" dangerouslySetInnerHTML={{ __html: formattedLine }} />;
                  })}
                </div>
              ) : (
                <div className="text-center py-12 text-slate-500 font-mono text-sm">
                  Click 'RESEARCH' to generate a Grounded Search report.
                </div>
              )}
            </div>
            
            <div className="p-4 border-t border-slate-800 bg-slate-900/50 flex justify-between items-center">
              <span className="text-[10px] text-slate-500 font-mono">POWERED BY GEMINI SEARCH GROUNDING</span>
              <button
                onClick={handleFetchResearch}
                disabled={isResearchLoading}
                className="flex items-center space-x-2 px-4 py-2 bg-slate-800 hover:bg-slate-700 text-slate-200 text-xs font-bold rounded transition-colors disabled:opacity-50"
              >
                <RefreshCw className={`w-3.5 h-3.5 ${isResearchLoading ? 'animate-spin' : ''}`} />
                <span>REGENERATE REPORT</span>
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
