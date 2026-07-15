export interface PatientProfile {
  id: string;
  name: string;
  age: number;
  gender: 'Male' | 'Female' | 'Other';
  clinicalNotes: string;
  medications: string;
  restingHr: number;
  bloodPressure: string;
  handedness: 'Right' | 'Left' | 'Ambidextrous';
  medicalHistory?: string[];
  mriAnnotations?: { id: string, x: number, y: number, text: string, color: string }[];
}

export type BrainTumorPresetId = 'none' | 'glioma' | 'meningioma' | 'pituitary';

export interface BrainTumorPreset {
  id: BrainTumorPresetId;
  name: string;
  type: string;
  confidence: number;
  location: string;
  volumeCm3: number;
  coordinates: { x: number; y: number; radius: number };
  description: string;
  imageSrc?: string; // We can render a beautifully styled HTML5 Canvas or SVG instead
}

export type EegStateId = 'resting' | 'seizure' | 'deepsleep' | 'highfocus';

export interface EegStatePreset {
  id: EegStateId;
  name: string;
  description: string;
  dominantBands: string[];
  findings: string;
  alpha: number;
  beta: number;
  theta: number;
  delta: number;
}

export interface NeurodegenerativeRiskInputs {
  age: number;
  mmse: number; // Mini-Mental State Examination (0-30)
  moca: number; // Montreal Cognitive Assessment (0-30)
  apoe4: boolean; // APOE e4 allele presence
  tremorFrequency: number; // hand tremor in Hz
  gaitSpeed: number; // gait speed in m/s
  cerebralVolumeIndex: number; // 0-100% normalized index
}

export interface NeurodegenerativeRiskOutputs {
  alzheimerRisk: number; // 0-100%
  parkinsonRisk: number; // 0-100%
  alzheimerStage: 'Healthy' | 'Mild Cognitive Impairment (MCI)' | 'Early Alzheimer\'s' | 'Advanced Alzheimer\'s';
  parkinsonStage: 'Healthy' | 'Prodromal / Early' | 'Mild' | 'Moderate / Severe';
  progressionFiveYears: number[]; // 5 values for years 1-5
}

export interface StressEmotionState {
  valence: number; // -1 to 1 (unpleasant to pleasant)
  arousal: number; // -1 to 1 (calm to excited)
  stressIndex: number; // 0-100
  attentionLevel: number; // 0-100
  fatigueIndex: number; // 0-100
  emotionalState: 'Calm' | 'Happy' | 'Anxious' | 'Fatigued' | 'Excited';
}

export type BciImageryType = 'left_hand' | 'right_hand' | 'feet' | 'tongue' | 'neutral';

export interface BciState {
  currentImagery: BciImageryType;
  decodedCommand: BciImageryType;
  confidence: number;
  cursorPosition: { x: number; y: number }; // Percentage 0-100
  signalToNoiseRatioDb: number;
  successRate: number;
}

export interface SpikingNeuralMetrics {
  firingRateHz: number;
  burstRatio: number;
  syncIndex: number;
  isAbnormal: boolean;
  neuronCount: number;
}

export interface ChatMessage {
  id: string;
  sender: 'user' | 'assistant';
  text: string;
  timestamp: string;
}

export interface NeuroVerseSession {
  patient: PatientProfile;
  activeTumorPreset: BrainTumorPresetId;
  activeEegPreset: EegStateId;
  neurodegenerativeInputs: NeurodegenerativeRiskInputs;
  stressSimulationMode: 'resting' | 'stroop' | 'meditation' | 'math';
  bciState: BciState;
  spikingMetrics: SpikingNeuralMetrics;
}

/** Lightweight summary of a saved session shown in the sidebar session list. */
export interface SavedSessionSummary {
  id: string;
  name: string;
  age: number;
  gender: string;
  clinicalNotes: string;
  medications: string;
  restingHr: number;
  bloodPressure: string;
  handedness: string;
  date: string;
  type: string;
  mmse: number;
}

/** The live session context passed to the Workspace module.
 *  Does not always include BCI/spiking data (those modules are independent). */
export interface SessionContext {
  patient: PatientProfile;
  activeTumorPreset: BrainTumorPresetId;
  activeEegPreset: EegStateId;
  neurodegenerativeInputs: NeurodegenerativeRiskInputs;
  stressSimulationMode: 'resting' | 'stroop' | 'meditation' | 'math';
  systemUptimeSec: number;
  bciState?: BciState;
  spikingMetrics?: SpikingNeuralMetrics;
}

