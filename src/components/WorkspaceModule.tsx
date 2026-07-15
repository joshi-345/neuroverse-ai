import React, { useState } from 'react';
import { jsPDF } from 'jspdf';
import { 
  Send, 
  FileText, 
  User, 
  MessageSquare, 
  Download, 
  Clipboard, 
  RefreshCw, 
  AlertCircle, 
  Bot, 
  Activity, 
  Heart, 
  ShieldAlert, 
  Stethoscope,
  Layers,
  Sparkles,
  ListFilter
} from 'lucide-react';
import { PatientProfile, ChatMessage, NeurodegenerativeRiskInputs, SessionContext } from '../types';

interface WorkspaceModuleProps {
  patient: PatientProfile;
  onChangePatient: (patient: PatientProfile) => void;
  neurodegenerativeInputs: NeurodegenerativeRiskInputs;
  onChangeNeurodegenerativeInputs: (inputs: NeurodegenerativeRiskInputs) => void;
  currentSessionContext: SessionContext;
}

type PatientGender = PatientProfile['gender'];
type PatientHandedness = PatientProfile['handedness'];

// Beautiful patient clinical presets for quick user simulation
const CLINICAL_PRESETS = [
  {
    name: "Eleanor Vance (MCI/Tremor)",
    patient: {
      id: "PAT-9021-X",
      name: "Eleanor Vance",
      age: 68,
      gender: "Female" as const,
      clinicalNotes: "Presented with mild progressive memory retrieval deficits and mild resting tremor in the right hand. No history of epilepsy.",
      medications: "Donepezil 5mg QD, Levodopa 100mg TID",
      restingHr: 72,
      bloodPressure: "128/82 mmHg",
      handedness: "Right" as const,
      medicalHistory: [
        '2018-04-12: Diagnosed with mild essential tremor',
        '2021-11-05: Incident of orthostatic hypotension',
        '2023-08-22: Routine MRI showed age-appropriate atrophy, no focal lesions',
        '2025-01-14: Noted mild short-term memory decline during annual physical',
        '2026-03-30: Initiated Donepezil 5mg for symptomatic management of cognitive changes'
      ]
    },
    neuro: {
      age: 68,
      mmse: 24,
      moca: 22,
      apoe4: true,
      tremorFrequency: 4.5,
      gaitSpeed: 0.9,
      cerebralVolumeIndex: 82
    }
  },
  {
    name: "Arthur Pendelton (Severe Parkinson's)",
    patient: {
      id: "PAT-4055-Y",
      name: "Arthur Pendelton",
      age: 74,
      gender: "Male" as const,
      clinicalNotes: "Patient displays classical pill-rolling resting tremor of the left hand, severe bradykinesia, and postural instability. Complains of micrographic handwriting.",
      medications: "Carbidopa-Levodopa 25-100mg TID, Rasagiline 1mg QD",
      restingHr: 78,
      bloodPressure: "135/88 mmHg",
      handedness: "Right" as const,
      medicalHistory: [
        '2020-02-15: Initial diagnosis of idiopathic Parkinson\'s disease',
        '2022-06-10: Started Carbidopa-Levodopa therapy',
        '2024-09-05: Experienced mild dyskinesia, dose adjusted',
        '2025-12-20: Recent fall due to postural instability'
      ]
    },
    neuro: {
      age: 74,
      mmse: 28,
      moca: 26,
      apoe4: false,
      tremorFrequency: 5.8,
      gaitSpeed: 0.65,
      cerebralVolumeIndex: 88
    }
  },
  {
    name: "Dr. Clara Sterling (Advanced Alzheimer's)",
    patient: {
      id: "PAT-1182-Z",
      name: "Clara Sterling",
      age: 81,
      gender: "Female" as const,
      clinicalNotes: "Significant disorientation to time and place. Moderate to severe apraxia. Marked decline in executive function and self-care. MRI shows global hippocampal atrophy.",
      medications: "Memantine 10mg BID, Donepezil 10mg QD",
      restingHr: 65,
      bloodPressure: "115/70 mmHg",
      handedness: "Left" as const,
      medicalHistory: [
        '2019-10-02: Diagnosed with Mild Cognitive Impairment (MCI)',
        '2021-05-18: Progression to early-stage Alzheimer\'s disease',
        '2023-01-11: Required full-time caregiving assistance',
        '2025-08-30: Hospitalized for severe dehydration and confusion'
      ]
    },
    neuro: {
      age: 81,
      mmse: 14,
      moca: 11,
      apoe4: true,
      tremorFrequency: 0,
      gaitSpeed: 0.5,
      cerebralVolumeIndex: 72
    }
  },
  {
    name: "Logan Mercer (Normal Healthy Control)",
    patient: {
      id: "PAT-3329-N",
      name: "Logan Mercer",
      age: 52,
      gender: "Male" as const,
      clinicalNotes: "Asymptomatic volunteer subject. Standard baseline neurological examination is entirely normal. High physical fitness level.",
      medications: "None",
      restingHr: 58,
      bloodPressure: "118/74 mmHg",
      handedness: "Right" as const,
      medicalHistory: [
        '2015-11-22: Appendectomy, uncomplicated',
        '2022-04-10: Sports-related minor concussion, fully recovered',
        '2026-01-05: Enrolled as healthy control for NeuroVerse trial'
      ]
    },
    neuro: {
      age: 52,
      mmse: 30,
      moca: 29,
      apoe4: false,
      tremorFrequency: 0,
      gaitSpeed: 1.35,
      cerebralVolumeIndex: 97
    }
  }
];

export default function WorkspaceModule({ 
  patient, 
  onChangePatient, 
  neurodegenerativeInputs, 
  onChangeNeurodegenerativeInputs,
  currentSessionContext 
}: WorkspaceModuleProps) {
  
  // Tab layout state for right panel
  const [activeWorkspaceTab, setActiveWorkspaceTab] = useState<'ehr' | 'chat' | 'report' | 'simulation'>('ehr');
  
  // Treatment Simulation State
  const [simulationDosage, setSimulationDosage] = useState(50);
  const [simulatedDrug, setSimulatedDrug] = useState('Levodopa');

  const [messages, setMessages] = useState<ChatMessage[]>([
    {
      id: 'welcome',
      sender: 'assistant',
      text: `Hello, Dr. ${patient.name ? patient.name.split(' ').pop() : 'Researcher'}. I am the NeuroVerse AI Clinical Decision Support Engine. 

I am fully synchronized with your active physical patient metrics and EEG/MRI findings.

How can I assist you with clinical evaluation, differential diagnosis, or therapeutic simulation today?`,
      timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
    }
  ]);

  const [inputMessage, setInputMessage] = useState('');
  const [isChatLoading, setIsChatLoading] = useState(false);
  const [report, setReport] = useState<string | null>(null);
  const [isReportLoading, setIsReportLoading] = useState(false);
  const [reportStatus, setReportStatus] = useState('');
  const [copyStatus, setCopyStatus] = useState(false);

  // Apply a clinical preset and update both App-level state objects
  const applyPreset = (idx: number) => {
    const selected = CLINICAL_PRESETS[idx];
    onChangePatient(selected.patient);
    onChangeNeurodegenerativeInputs(selected.neuro);
    
    // Add assistant prompt notification
    const notification: ChatMessage = {
      id: Date.now().toString(),
      sender: 'assistant',
      text: `🔄 **System Note**: Loaded patient dossier for **${selected.patient.name}** (ID: ${selected.patient.id}). All physical biomarkers (MMSE: ${selected.neuro.mmse}, MoCA: ${selected.neuro.moca}, Gait: ${selected.neuro.gaitSpeed} m/s) have been successfully mapped across active predictive modules.`,
      timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
    };
    setMessages(prev => [...prev, notification]);
  };

  // Send Chat message to Express server-side Gemini endpoint
  const handleSendMessage = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!inputMessage.trim() || isChatLoading) return;

    const userMsg: ChatMessage = {
      id: Date.now().toString(),
      sender: 'user',
      text: inputMessage,
      timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
    };

    setMessages(prev => [...prev, userMsg]);
    const prompt = inputMessage;
    setInputMessage('');
    setIsChatLoading(true);

    try {
      const response = await fetch('/api/chat', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          message: prompt,
          context: {
            ...currentSessionContext,
            patient,
            neurodegenerativeInputs
          }
        })
      });

      if (!response.ok) {
        throw new Error('Neural network timeout. Ensure your API Key is set in Settings > Secrets.');
      }

      const data = await response.json();
      const assistantMsg: ChatMessage = {
        id: (Date.now() + 1).toString(),
        sender: 'assistant',
        text: data.text,
        timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
      };
      setMessages(prev => [...prev, assistantMsg]);
    } catch (error: unknown) {
      const msg = error instanceof Error ? error.message : 'Failed to communicate with AI model. Please verify your Gemini API key.';
      setMessages(prev => [
        ...prev,
        {
          id: (Date.now() + 1).toString(),
          sender: 'assistant',
          text: `⚠️ **NeuroVerse Error**: ${msg}`,
          timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
        }
      ]);
    } finally {
      setIsChatLoading(false);
    }
  };

  // Generate Report from Express server-side Gemini endpoint
  const handleGenerateReport = async () => {
    setIsReportLoading(true);
    setReport(null);
    setReportStatus('Compiling active EHR and neuro-imaging segmentation parameters...');

    const statuses = [
      'Ingesting axial T2-FLAIR MRI segmentation boundaries...',
      'Performing Fourier Fast Transform (FFT) on EEG multi-channel wave trains...',
      'Running Alzheimer\'s & Parkinson\'s Cox regression predictors...',
      'Synthesizing valence-arousal affective loads and cognitive fatigue...',
      'Structuring academic references and finalizing clinical report formatting...'
    ];

    let statusIdx = 0;
    const interval = setInterval(() => {
      if (statusIdx < statuses.length) {
        setReportStatus(statuses[statusIdx]);
        statusIdx++;
      }
    }, 1200);

    try {
      const response = await fetch('/api/generate-report', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ 
          sessionData: {
            ...currentSessionContext,
            patient,
            neurodegenerativeInputs
          }
        })
      });

      clearInterval(interval);

      if (!response.ok) {
        throw new Error('Connection failed. Please verify that process.env.GEMINI_API_KEY is active in Settings > Secrets.');
      }

      const data = await response.json();
      setReport(data.report);
    } catch (error: unknown) {
      clearInterval(interval);
      const msg = error instanceof Error ? error.message : 'An error occurred during report generation. Make sure the server has a valid Gemini API Key.';
      setReport(`### ⚠️ Generation Failed\n\n${msg}`);
    } finally {
      setIsReportLoading(false);
    }
  };

  // Simple Markdown parser for beautiful UI display
  const renderMarkdown = (text: string) => {
    return text.split('\n').map((line, idx) => {
      let trimmed = line.trim();
      if (trimmed.startsWith('###')) {
        return <h4 key={idx} className="text-sm font-bold text-slate-100 uppercase tracking-wide mt-3 mb-1 font-sans">{trimmed.replace('###', '')}</h4>;
      }
      if (trimmed.startsWith('##')) {
        return <h3 key={idx} className="text-base font-bold text-slate-100 border-b border-slate-900 pb-1 mt-4 mb-2 font-sans">{trimmed.replace('##', '')}</h3>;
      }
      if (trimmed.startsWith('#')) {
        return <h2 key={idx} className="text-lg font-bold text-amber-400 mt-5 mb-3 font-sans uppercase">{trimmed.replace('#', '')}</h2>;
      }
      if (trimmed.startsWith('-') || trimmed.startsWith('*')) {
        return <li key={idx} className="text-xs text-slate-300 ml-4 list-disc leading-relaxed mt-1 font-sans">{trimmed.slice(1).trim()}</li>;
      }
      const boldRegex = /\*\*(.*?)\*\*/g;
      if (boldRegex.test(line)) {
        const parts = line.split('**');
        return (
          <p key={idx} className="text-xs text-slate-300 leading-relaxed mt-1 font-sans">
            {parts.map((p, i) => i % 2 === 1 ? <strong key={i} className="text-slate-100 font-semibold">{p}</strong> : p)}
          </p>
        );
      }
      return <p key={idx} className="text-xs text-slate-300 leading-relaxed mt-1.5 font-sans min-h-[1em]">{line}</p>;
    });
  };

  const handleDownloadWord = () => {
    if (!report) return;
    
    // Create simple HTML structure for Word
    const htmlContent = `
      <html xmlns:o='urn:schemas-microsoft-com:office:office' xmlns:w='urn:schemas-microsoft-com:office:word' xmlns='http://www.w3.org/TR/REC-html40'>
      <head><meta charset='utf-8'><title>Clinical Report</title></head>
      <body style="font-family: Arial, sans-serif;">
        <h1>Diagnostic Report: ${patient.name}</h1>
        <div>${report.split('\n').map(line => {
          if (line.startsWith('###')) return `<h4>${line.replace('###', '').trim()}</h4>`;
          if (line.startsWith('##')) return `<h3>${line.replace('##', '').trim()}</h3>`;
          if (line.startsWith('#')) return `<h2>${line.replace('#', '').trim()}</h2>`;
          if (line.startsWith('-') || line.startsWith('*')) return `<ul><li>${line.slice(1).trim()}</li></ul>`;
          return `<p>${line.replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>')}</p>`;
        }).join('')}</div>
      </body>
      </html>
    `;

    const blob = new Blob([htmlContent], { type: 'application/msword;charset=utf-8;' });
    const url = URL.createObjectURL(blob);
    const link = document.createElement('a');
    link.href = url;
    link.setAttribute('download', `neuroverse-report-${patient.name.toLowerCase().replace(/ /g, '-')}.doc`);
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
  };

  const handleDownloadPDF = () => {
    if (!report) return;
    const doc = new jsPDF();
    
    const margin = 15;
    let y = 20;
    
    doc.setFontSize(16);
    doc.setFont("helvetica", "bold");
    doc.text(`Diagnostic Report: ${patient.name}`, margin, y);
    y += 10;
    
    doc.setFontSize(10);
    doc.setFont("helvetica", "normal");
    
    const lines = doc.splitTextToSize(report.replace(/(\*\*|#)/g, ''), 180);
    for (let i = 0; i < lines.length; i++) {
      if (y > 280) {
        doc.addPage();
        y = 20;
      }
      doc.text(lines[i], margin, y);
      y += 6;
    }
    
    doc.save(`neuroverse-report-${patient.name.toLowerCase().replace(/ /g, '-')}.pdf`);
  };

  const handleCopyReport = () => {
    if (!report) return;
    navigator.clipboard.writeText(report);
    setCopyStatus(true);
    setTimeout(() => setCopyStatus(false), 2000);
  };

  return (
    <div className="bg-slate-950/80 border border-slate-800/90 rounded-2xl p-6 shadow-2xl flex flex-col h-full relative overflow-hidden backdrop-blur-md" id="clinical-research-workspace">
      
      {/* Header / Tab Switcher */}
      <div className="flex flex-col space-y-3.5 border-b border-slate-800/80 pb-4 mb-4">
        <div className="flex items-center justify-between">
          <div className="flex items-center space-x-3">
            <div className="p-2 bg-amber-500/10 rounded-lg text-amber-400 border border-amber-500/20">
              <Stethoscope className="w-5 h-5" />
            </div>
            <div>
              <h2 className="text-lg font-bold tracking-tight font-display text-slate-100 uppercase">Active Patient Dossier & Support</h2>
              <p className="text-[10px] text-slate-400 font-mono">BIOMETRIC EHR & MULTI-MODAL AI ENGINE</p>
            </div>
          </div>
          <div className="flex items-center bg-slate-900/80 px-3 py-1.5 rounded text-[10px] font-mono border border-slate-800 text-emerald-400 tracking-wider">
            <span className="w-2 h-2 rounded-full bg-emerald-500 mr-2 animate-pulse"></span>
            EHR_SYNC_ACTIVE
          </div>
        </div>

        {/* Triple Tab Selector */}
        <div className="bg-slate-950 p-1 rounded-xl border border-slate-800/60 flex">
          <button
            onClick={() => setActiveWorkspaceTab('ehr')}
            className={`flex-1 py-1.5 rounded-lg text-xs font-semibold flex items-center justify-center space-x-1.5 transition-all cursor-pointer ${
              activeWorkspaceTab === 'ehr'
                ? 'bg-amber-500/10 border border-amber-500/30 text-amber-300 font-bold'
                : 'text-slate-400 hover:text-slate-200'
            }`}
          >
            <User className="w-3.5 h-3.5" />
            <span>Biometrics Dossier</span>
          </button>
          
          <button
            onClick={() => setActiveWorkspaceTab('chat')}
            className={`flex-1 py-1.5 rounded-lg text-xs font-semibold flex items-center justify-center space-x-1.5 transition-all cursor-pointer ${
              activeWorkspaceTab === 'chat'
                ? 'bg-amber-500/10 border border-amber-500/30 text-amber-300 font-bold'
                : 'text-slate-400 hover:text-slate-200'
            }`}
          >
            <MessageSquare className="w-3.5 h-3.5" />
            <span>AI Assistant</span>
          </button>

          <button
            onClick={() => setActiveWorkspaceTab('report')}
            className={`flex-1 py-1.5 rounded-lg text-xs font-semibold flex items-center justify-center space-x-1.5 transition-all cursor-pointer ${
              activeWorkspaceTab === 'report'
                ? 'bg-amber-500/10 border border-amber-500/30 text-amber-300 font-bold'
                : 'text-slate-400 hover:text-slate-200'
            }`}
          >
            <FileText className="w-3.5 h-3.5" />
            <span>Diagnostic Report</span>
          </button>
          
          <button
            onClick={() => setActiveWorkspaceTab('simulation')}
            className={`flex-1 py-1.5 rounded-lg text-xs font-semibold flex items-center justify-center space-x-1.5 transition-all cursor-pointer ${
              activeWorkspaceTab === 'simulation'
                ? 'bg-amber-500/10 border border-amber-500/30 text-amber-300 font-bold'
                : 'text-slate-400 hover:text-slate-200'
            }`}
          >
            <Activity className="w-3.5 h-3.5" />
            <span>Treatment Sim</span>
          </button>
        </div>
      </div>

      {/* Main Tab Stage */}
      <div className="flex-1 flex flex-col justify-between min-h-[460px]">
        
        {/* TAB 1: EHR & BIOMETRICS DOSSIER */}
        {activeWorkspaceTab === 'ehr' && (
          <div className="space-y-4 animate-fadeIn flex-1 flex flex-col justify-between">
            
            {/* Presets Grid */}
            <div className="space-y-1.5">
              <label className="text-[10px] font-mono text-slate-400 uppercase tracking-wider flex items-center gap-1">
                <ListFilter className="w-3 h-3 text-amber-400" /> Quick-Load Patient Case Templates
              </label>
              <div className="grid grid-cols-2 gap-1.5">
                {CLINICAL_PRESETS.map((p, idx) => (
                  <button
                    key={p.patient.id}
                    onClick={() => applyPreset(idx)}
                    className={`text-left p-1.5 rounded border text-[10px] font-mono transition-all truncate ${
                      patient.id === p.patient.id
                        ? 'bg-amber-500/15 border-amber-500/60 text-amber-300 font-semibold'
                        : 'bg-slate-950/40 border-slate-800 hover:border-slate-700 text-slate-400 hover:text-slate-200'
                    }`}
                  >
                    {p.patient.name}
                  </button>
                ))}
              </div>
            </div>

            {/* Demographics Forms */}
            <div className="bg-slate-950 p-3.5 rounded-xl border border-slate-800/80 space-y-3">
              <span className="text-[10px] font-mono text-slate-400 uppercase block tracking-wider">Subject Registration Demographics</span>
              
              <div className="grid grid-cols-12 gap-2 text-xs font-mono">
                <div className="col-span-4 space-y-1">
                  <label className="text-slate-500 text-[9px]">REGISTRY ID</label>
                  <input 
                    type="text" value={patient.id} 
                    onChange={(e) => onChangePatient({ ...patient, id: e.target.value })}
                    className="bg-slate-900 border border-slate-800 rounded px-2 py-1 text-slate-200 focus:outline-none w-full text-[10px]"
                  />
                </div>

                <div className="col-span-8 space-y-1">
                  <label className="text-slate-500 text-[9px]">PATIENT FULL NAME</label>
                  <div className="flex items-center bg-slate-900 border border-slate-800 rounded px-2 py-1">
                    <User className="w-3 h-3 text-slate-400 mr-1.5" />
                    <input 
                      type="text" value={patient.name} 
                      onChange={(e) => onChangePatient({ ...patient, name: e.target.value })}
                      className="bg-transparent border-none text-slate-200 focus:outline-none w-full p-0 text-[10px]"
                    />
                  </div>
                </div>

                <div className="col-span-4 space-y-1">
                  <label className="text-slate-500 text-[9px]">AGE (YEARS)</label>
                  <input 
                    type="number" value={patient.age} 
                    onChange={(e) => {
                      const ageVal = parseInt(e.target.value) || 0;
                      onChangePatient({ ...patient, age: ageVal });
                      onChangeNeurodegenerativeInputs({ ...neurodegenerativeInputs, age: ageVal });
                    }}
                    className="bg-slate-900 border border-slate-800 rounded px-2 py-1 text-slate-200 focus:outline-none w-full text-[10px]"
                  />
                </div>

                <div className="col-span-4 space-y-1">
                  <label className="text-slate-500 text-[9px]">GENDER</label>
                  <select 
                    value={patient.gender} 
                    onChange={(e) => onChangePatient({ ...patient, gender: e.target.value as PatientGender })}
                    className="bg-slate-900 border border-slate-800 rounded px-2 py-1 text-slate-200 focus:outline-none w-full cursor-pointer text-[10px]"
                  >
                    <option value="Male">Male</option>
                    <option value="Female">Female</option>
                    <option value="Other">Other</option>
                  </select>
                </div>

                <div className="col-span-4 space-y-1">
                  <label className="text-slate-500 text-[9px]">HANDEDNESS</label>
                  <select 
                    value={patient.handedness} 
                    onChange={(e) => onChangePatient({ ...patient, handedness: e.target.value as PatientHandedness })}
                    className="bg-slate-900 border border-slate-800 rounded px-2 py-1 text-slate-200 focus:outline-none w-full cursor-pointer text-[10px]"
                  >
                    <option value="Right">Right</option>
                    <option value="Left">Left</option>
                    <option value="Ambidextrous">Ambidextrous</option>
                  </select>
                </div>
              </div>
            </div>

            {/* Physiological Vitals & Cognitive Bio-metrics */}
            <div className="bg-slate-950 p-3.5 rounded-xl border border-slate-800/80 space-y-2.5">
              <span className="text-[10px] font-mono text-slate-400 uppercase block tracking-wider">Physical Vitals & Biomarkers (Live Inputs)</span>
              
              <div className="grid grid-cols-2 gap-3 text-xs font-mono">
                {/* Blood Pressure */}
                <div className="space-y-1">
                  <label className="text-slate-500 text-[9px]">BLOOD PRESSURE</label>
                  <input 
                    type="text" value={patient.bloodPressure} 
                    onChange={(e) => onChangePatient({ ...patient, bloodPressure: e.target.value })}
                    className="bg-slate-900 border border-slate-800 rounded px-2 py-1 text-slate-200 focus:outline-none w-full text-[10px]"
                    placeholder="e.g. 120/80"
                  />
                </div>

                {/* Resting Heart Rate */}
                <div className="space-y-1">
                  <label className="text-slate-500 text-[9px] flex justify-between">
                    <span>HEART RATE</span>
                    <span className="text-amber-400">{patient.restingHr} BPM</span>
                  </label>
                  <input 
                    type="range" min="40" max="130" value={patient.restingHr} 
                    onChange={(e) => onChangePatient({ ...patient, restingHr: parseInt(e.target.value) || 60 })}
                    className="w-full h-1 bg-slate-900 rounded appearance-none cursor-pointer accent-amber-500"
                  />
                </div>

                {/* Cognitive Score (MMSE) */}
                <div className="space-y-1">
                  <label className="text-slate-500 text-[9px] flex justify-between">
                    <span>MMSE SCORE</span>
                    <span className="text-amber-400">{neurodegenerativeInputs.mmse}/30</span>
                  </label>
                  <input 
                    type="range" min="10" max="30" value={neurodegenerativeInputs.mmse} 
                    onChange={(e) => onChangeNeurodegenerativeInputs({ ...neurodegenerativeInputs, mmse: parseInt(e.target.value) || 20 })}
                    className="w-full h-1 bg-slate-900 rounded appearance-none cursor-pointer accent-amber-500"
                  />
                </div>

                {/* Cognitive Score (MoCA) */}
                <div className="space-y-1">
                  <label className="text-slate-500 text-[9px] flex justify-between">
                    <span>MoCA SCORE</span>
                    <span className="text-amber-400">{neurodegenerativeInputs.moca}/30</span>
                  </label>
                  <input 
                    type="range" min="10" max="30" value={neurodegenerativeInputs.moca} 
                    onChange={(e) => onChangeNeurodegenerativeInputs({ ...neurodegenerativeInputs, moca: parseInt(e.target.value) || 20 })}
                    className="w-full h-1 bg-slate-900 rounded appearance-none cursor-pointer accent-amber-500"
                  />
                </div>
              </div>

              {/* Medications */}
              <div className="space-y-1 text-xs font-mono border-t border-slate-900 pt-2">
                <label className="text-slate-500 text-[9px]">ACTIVE MEDICATIONS</label>
                <input 
                  type="text" value={patient.medications} 
                  onChange={(e) => onChangePatient({ ...patient, medications: e.target.value })}
                  className="bg-slate-900 border border-slate-800 rounded px-2 py-1 text-slate-200 focus:outline-none w-full text-[10px]"
                  placeholder="e.g. Donepezil 10mg, Memantine"
                />
              </div>
            </div>

            {/* Clinical Symptoms Summary */}
            <div className="bg-slate-950 p-3.5 rounded-xl border border-slate-800/80 space-y-1">
              <label className="text-[10px] font-mono text-slate-400 uppercase block tracking-wider">Physical Symptoms & Case History Notes</label>
              <textarea
                value={patient.clinicalNotes}
                onChange={(e) => onChangePatient({ ...patient, clinicalNotes: e.target.value })}
                rows={2}
                className="w-full bg-slate-900 border border-slate-800 rounded p-2 text-[10px] font-mono text-slate-200 focus:outline-none focus:border-slate-700 resize-none"
                placeholder="Type real-time symptoms or clinical findings..."
              />
            </div>
            
            {/* Historical Medical Events */}
            <div className="bg-slate-950 p-3.5 rounded-xl border border-slate-800/80 space-y-2 flex-1 min-h-[100px] flex flex-col">
              <label className="text-[10px] font-mono text-slate-400 uppercase block tracking-wider flex items-center justify-between shrink-0">
                <span>Historical Medical Events</span>
                <span className="text-[9px] bg-slate-900 border border-slate-700 px-1.5 py-0.5 rounded text-slate-500">{patient.medicalHistory?.length || 0} Records</span>
              </label>
              <div className="flex-1 overflow-y-auto space-y-1.5 pr-1 custom-scrollbar">
                {patient.medicalHistory && patient.medicalHistory.length > 0 ? (
                  patient.medicalHistory.map((historyItem, idx) => {
                    const [date, ...descParts] = historyItem.split(':');
                    const desc = descParts.join(':').trim();
                    return (
                      <div key={idx} className="bg-slate-900 border border-slate-800/50 rounded p-2 text-[10px] text-slate-300 font-sans leading-relaxed">
                        <div className="flex items-center gap-1.5 mb-1">
                          <div className="w-1.5 h-1.5 rounded-full bg-amber-500/80" />
                          <span className="font-mono text-amber-500/80 font-bold">{date}</span>
                        </div>
                        <p className="pl-3">{desc}</p>
                      </div>
                    );
                  })
                ) : (
                  <div className="text-[10px] text-slate-500 font-mono italic p-2 text-center border border-dashed border-slate-800 rounded">
                    No historical events recorded.
                  </div>
                )}
              </div>
            </div>
          </div>
        )}

        {/* TAB 2: AI CLINICAL CHAT */}
        {activeWorkspaceTab === 'chat' && (
          <div className="bg-slate-950 rounded-xl border border-slate-800/80 p-4 flex flex-col flex-1 min-h-[460px] justify-between">
            <span className="text-[10px] font-mono text-slate-400 uppercase mb-2 block border-b border-slate-900 pb-1.5 flex items-center justify-between">
              <span>Conversational Decision Support System</span>
              <span className="text-amber-500 text-[9px]">Gemini 3.5 Active</span>
            </span>

            {/* Scrollable chat thread */}
            <div className="flex-1 overflow-y-auto space-y-3.5 pr-1 text-xs mb-3 max-h-[340px]">
              {messages.map((m) => (
                <div key={m.id} className={`flex ${m.sender === 'user' ? 'justify-end' : 'justify-start'}`}>
                  <div className={`max-w-[90%] rounded-lg px-3 py-2 leading-relaxed ${
                    m.sender === 'user' 
                      ? 'bg-amber-500/10 border border-amber-500/30 text-slate-100' 
                      : 'bg-slate-900/80 border border-slate-800 text-slate-300'
                  }`}>
                    {renderMarkdown(m.text)}
                    <span className="block text-[8px] font-mono text-slate-500 text-right mt-1">{m.timestamp}</span>
                  </div>
                </div>
              ))}
              {isChatLoading && (
                <div className="flex justify-start">
                  <div className="bg-slate-900 border border-slate-800 rounded-lg px-3 py-2 text-slate-400 flex items-center space-x-2">
                    <RefreshCw className="w-3.5 h-3.5 animate-spin text-amber-500" />
                    <span className="text-[10px]">Gemini is analyzing patient biometrics...</span>
                  </div>
                </div>
              )}
            </div>

            {/* Input bar */}
            <form onSubmit={handleSendMessage} className="flex gap-2 border-t border-slate-900 pt-3">
              <input 
                type="text" 
                placeholder={`Ask about ${patient.name ? patient.name.split(' ')[0] : 'patient'}...`} 
                value={inputMessage}
                onChange={(e) => setInputMessage(e.target.value)}
                disabled={isChatLoading}
                className="flex-1 bg-slate-900 border border-slate-800 rounded-lg px-3 py-2 text-xs text-slate-200 placeholder-slate-500 focus:outline-none focus:border-slate-700"
              />
              <button 
                type="submit"
                disabled={isChatLoading || !inputMessage.trim()}
                className="bg-amber-500 hover:bg-amber-400 disabled:bg-slate-800 disabled:text-slate-500 text-slate-950 font-bold px-4 py-2 rounded-lg text-xs flex items-center transition-all cursor-pointer"
              >
                <Send className="w-4 h-4" />
              </button>
            </form>
          </div>
        )}

        {/* TAB 3: DIAGNOSTIC REPORT */}
        {activeWorkspaceTab === 'report' && (
          <div className="flex flex-col justify-between bg-slate-950 p-4 rounded-xl border border-slate-800/80 flex-1 min-h-[460px]">
            <div className="flex justify-between items-center mb-3">
              <span className="text-[10px] font-mono text-slate-400 uppercase">Research Report Workspace</span>
              <span className="text-[9px] font-mono text-slate-500">Auto-generated via Gemini 3.5</span>
            </div>

            {/* Report Display or Loading or Setup Call to Action */}
            <div className="flex-1 bg-slate-900/60 rounded-xl border border-slate-900 p-4 overflow-y-auto mb-4 flex flex-col justify-center max-h-[340px]">
              {isReportLoading ? (
                <div className="text-center space-y-3.5 py-8">
                  <RefreshCw className="w-8 h-8 animate-spin text-amber-500 mx-auto" />
                  <p className="text-xs font-mono text-slate-400">{reportStatus}</p>
                  <p className="text-[9px] text-slate-500 animate-pulse">Running advanced diagnostic inference (~10s)</p>
                </div>
              ) : report ? (
                <div className="space-y-1.5 text-left select-text text-xs overflow-y-auto h-full pr-1">
                  {renderMarkdown(report)}
                </div>
              ) : (
                <div className="text-center space-y-3 py-6 max-w-sm mx-auto">
                  <FileText className="w-9 h-9 text-slate-700 mx-auto" />
                  <h3 className="text-xs font-semibold text-slate-300 uppercase">Clinical Diagnostic Summary</h3>
                  <p className="text-[11px] text-slate-500 leading-normal font-sans">
                    Synthesize {patient.name || 'the patient'}'s MRI scan overlays, spectral EEG waves, physiological indices, and neurodegenerative factors into an exhaustive medical summary.
                  </p>
                  <button 
                    onClick={handleGenerateReport}
                    className="bg-amber-500 hover:bg-amber-400 text-slate-950 font-mono text-xs px-4 py-2 rounded-lg font-bold transition-all mx-auto block cursor-pointer"
                  >
                    Create Clinical Summary
                  </button>
                </div>
              )}
            </div>

            {/* Action buttons for report */}
            {report && !isReportLoading && (
              <div className="flex gap-2 text-xs font-mono">
                <button 
                  onClick={handleDownloadPDF}
                  className="flex-1 py-2 px-3 bg-slate-900 hover:bg-slate-800 border border-slate-800 rounded text-slate-300 flex items-center justify-center gap-1.5 transition-colors cursor-pointer"
                >
                  <Download className="w-3.5 h-3.5" /> PDF
                </button>
                <button 
                  onClick={handleDownloadWord}
                  className="flex-1 py-2 px-3 bg-slate-900 hover:bg-slate-800 border border-slate-800 rounded text-slate-300 flex items-center justify-center gap-1.5 transition-colors cursor-pointer"
                >
                  <Download className="w-3.5 h-3.5" /> Word
                </button>
                <button 
                  onClick={handleCopyReport}
                  className="flex-1 py-2 px-3 bg-slate-900 hover:bg-slate-800 border border-slate-800 rounded text-slate-300 flex items-center justify-center gap-1.5 transition-colors cursor-pointer"
                >
                  <Clipboard className="w-3.5 h-3.5" /> {copyStatus ? 'Copied!' : 'Copy'}
                </button>
                <button 
                  onClick={handleGenerateReport}
                  className="p-2 bg-slate-900 hover:bg-slate-800 border border-slate-800 rounded text-slate-300 flex items-center justify-center transition-colors cursor-pointer"
                  title="Regenerate Summary"
                >
                  <RefreshCw className="w-3.5 h-3.5" />
                </button>
              </div>
            )}
          </div>
        )}

        {/* TAB 4: TREATMENT SIMULATION */}
        {activeWorkspaceTab === 'simulation' && (
          <div className="bg-slate-950 rounded-xl border border-slate-800/80 p-4 flex flex-col flex-1 min-h-[460px]">
            <span className="text-[10px] font-mono text-slate-400 uppercase mb-4 block border-b border-slate-900 pb-1.5 flex items-center justify-between">
              <span>Predictive Treatment Simulator</span>
              <span className="text-amber-500 text-[9px]"><Sparkles className="w-3 h-3 inline mr-1" /> AI Projected</span>
            </span>

            <div className="space-y-6 flex-1">
              <div className="space-y-3">
                <label className="text-xs font-mono text-slate-400 uppercase">Select Medication</label>
                <div className="flex gap-2">
                  {['Levodopa', 'Donepezil', 'Memantine'].map(drug => (
                    <button
                      key={drug}
                      onClick={() => setSimulatedDrug(drug)}
                      className={`flex-1 py-2 rounded border text-xs font-bold transition-all ${
                        simulatedDrug === drug
                          ? 'bg-amber-500/15 border-amber-500/40 text-amber-300'
                          : 'bg-slate-900 border-slate-800 text-slate-400 hover:text-slate-200 hover:border-slate-700'
                      }`}
                    >
                      {drug}
                    </button>
                  ))}
                </div>
              </div>

              <div className="space-y-3">
                <div className="flex justify-between text-xs font-mono">
                  <span className="text-slate-400 uppercase">Simulated Dosage</span>
                  <span className="text-amber-400">{simulationDosage} mg</span>
                </div>
                <input
                  type="range"
                  min="0"
                  max="100"
                  value={simulationDosage}
                  onChange={(e) => setSimulationDosage(Number(e.target.value))}
                  className="w-full h-1.5 bg-slate-900 rounded-lg appearance-none cursor-pointer accent-amber-500"
                />
              </div>

              <div className="border-t border-slate-800/80 pt-4 space-y-4">
                <h4 className="text-[10px] font-mono text-slate-500 uppercase">Projected Clinical Outcomes (T+30 Days)</h4>
                
                <div className="grid grid-cols-2 gap-4">
                  <div className="bg-slate-900/60 rounded-xl p-4 border border-slate-800">
                    <span className="block text-[9px] text-slate-500 font-mono uppercase mb-1">Tremor Frequency</span>
                    <div className="flex items-baseline gap-2">
                      <span className="text-xl font-bold text-slate-200">
                        {Math.max(0, neurodegenerativeInputs.tremorFrequency - (simulationDosage / 100) * (simulatedDrug === 'Levodopa' ? 4.0 : 0.5)).toFixed(1)}
                      </span>
                      <span className="text-[10px] text-slate-500">Hz</span>
                    </div>
                    <span className="text-[9px] text-emerald-400/80 block mt-1">
                      Baseline: {neurodegenerativeInputs.tremorFrequency} Hz
                    </span>
                  </div>

                  <div className="bg-slate-900/60 rounded-xl p-4 border border-slate-800">
                    <span className="block text-[9px] text-slate-500 font-mono uppercase mb-1">MMSE Score</span>
                    <div className="flex items-baseline gap-2">
                      <span className="text-xl font-bold text-slate-200">
                        {Math.min(30, neurodegenerativeInputs.mmse + Math.round((simulationDosage / 100) * (simulatedDrug === 'Donepezil' || simulatedDrug === 'Memantine' ? 3 : 0)))}
                      </span>
                      <span className="text-[10px] text-slate-500">/ 30</span>
                    </div>
                    <span className="text-[9px] text-emerald-400/80 block mt-1">
                      Baseline: {neurodegenerativeInputs.mmse}
                    </span>
                  </div>

                  <div className="bg-slate-900/60 rounded-xl p-4 border border-slate-800">
                    <span className="block text-[9px] text-slate-500 font-mono uppercase mb-1">Gait Speed</span>
                    <div className="flex items-baseline gap-2">
                      <span className="text-xl font-bold text-slate-200">
                        {(neurodegenerativeInputs.gaitSpeed + (simulationDosage / 100) * (simulatedDrug === 'Levodopa' ? 0.3 : 0.05)).toFixed(2)}
                      </span>
                      <span className="text-[10px] text-slate-500">m/s</span>
                    </div>
                    <span className="text-[9px] text-emerald-400/80 block mt-1">
                      Baseline: {neurodegenerativeInputs.gaitSpeed} m/s
                    </span>
                  </div>

                  <div className="bg-slate-900/60 rounded-xl p-4 border border-slate-800">
                    <span className="block text-[9px] text-slate-500 font-mono uppercase mb-1">MoCA Score</span>
                    <div className="flex items-baseline gap-2">
                      <span className="text-xl font-bold text-slate-200">
                        {Math.min(30, neurodegenerativeInputs.moca + Math.round((simulationDosage / 100) * (simulatedDrug === 'Donepezil' || simulatedDrug === 'Memantine' ? 2 : 0)))}
                      </span>
                      <span className="text-[10px] text-slate-500">/ 30</span>
                    </div>
                    <span className="text-[9px] text-emerald-400/80 block mt-1">
                      Baseline: {neurodegenerativeInputs.moca}
                    </span>
                  </div>
                </div>
              </div>
            </div>
          </div>
        )}

      </div>
    </div>
  );
}
