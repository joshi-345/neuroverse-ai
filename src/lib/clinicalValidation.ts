import type { PatientProfile, NeurodegenerativeRiskInputs } from '../types';

export interface ClinicalValidationIssue {
  field: string;
  message: string;
}

const MAX_AGE = 120;
const MIN_AGE = 0;
const MIN_HEART_RATE = 30;
const MAX_HEART_RATE = 220;
const MIN_BP_SYSTOLIC = 60;
const MAX_BP_SYSTOLIC = 260;
const MIN_BP_DIASTOLIC = 40;
const MAX_BP_DIASTOLIC = 180;
const MIN_MMSE = 0;
const MAX_MMSE = 30;
const MIN_MOCA = 0;
const MAX_MOCA = 30;
const MIN_TREMOR_HZ = 0;
const MAX_TREMOR_HZ = 12;
const MIN_GAIT_SPEED = 0.2;
const MAX_GAIT_SPEED = 2.5;
const MIN_CEREBRAL_VOLUME = 0;
const MAX_CEREBRAL_VOLUME = 100;

function normalizeBloodPressure(value: string): { systolic: number; diastolic: number; unit: 'mmHg' | 'kPa' | null } | null {
  if (!value?.trim()) return null;

  const match = value.trim().match(/^(\d+(?:\.\d+)?)\s*\/\s*(\d+(?:\.\d+)?)\s*(mmHg|kPa)?$/i);
  if (!match) return null;

  const [, systolicRaw, diastolicRaw, unitRaw] = match;
  const systolic = Number(systolicRaw);
  const diastolic = Number(diastolicRaw);
  const unit = (unitRaw?.toLowerCase() as 'mmhg' | 'kpa' | undefined) === 'kpa' ? 'kPa' : 'mmHg';

  if (!Number.isFinite(systolic) || !Number.isFinite(diastolic)) return null;
  return { systolic, diastolic, unit };
}

export function validatePatientProfile(patient: PatientProfile): ClinicalValidationIssue[] {
  const issues: ClinicalValidationIssue[] = [];

  if (!patient.name?.trim()) {
    issues.push({ field: 'name', message: 'Patient name is required.' });
  }

  if (!patient.id?.trim()) {
    issues.push({ field: 'id', message: 'Patient identifier is required.' });
  }

  if (!Number.isInteger(patient.age) || patient.age < MIN_AGE || patient.age > MAX_AGE) {
    issues.push({ field: 'age', message: `Age must be an integer between ${MIN_AGE} and ${MAX_AGE} years.` });
  }

  if (!patient.clinicalNotes?.trim()) {
    issues.push({ field: 'clinicalNotes', message: 'Clinical notes are required.' });
  }

  if (!patient.medications?.trim()) {
    issues.push({ field: 'medications', message: 'Medication list is required.' });
  }

  if (!Number.isInteger(patient.restingHr) || patient.restingHr < MIN_HEART_RATE || patient.restingHr > MAX_HEART_RATE) {
    issues.push({ field: 'restingHr', message: `Resting heart rate must be an integer between ${MIN_HEART_RATE} and ${MAX_HEART_RATE} bpm.` });
  }

  const bp = normalizeBloodPressure(patient.bloodPressure);
  if (!bp) {
    issues.push({ field: 'bloodPressure', message: 'Blood pressure must be entered as systolic/diastolic with an optional unit (mmHg or kPa).' });
  } else {
    if (bp.unit === 'kPa') {
      if (bp.systolic < MIN_BP_SYSTOLIC / 7.5 || bp.systolic > MAX_BP_SYSTOLIC / 7.5) {
        issues.push({ field: 'bloodPressure', message: `Systolic pressure must be between ${MIN_BP_SYSTOLIC / 7.5} and ${MAX_BP_SYSTOLIC / 7.5} kPa.` });
      }
      if (bp.diastolic < MIN_BP_DIASTOLIC / 7.5 || bp.diastolic > MAX_BP_DIASTOLIC / 7.5) {
        issues.push({ field: 'bloodPressure', message: `Diastolic pressure must be between ${MIN_BP_DIASTOLIC / 7.5} and ${MAX_BP_DIASTOLIC / 7.5} kPa.` });
      }
    } else {
      if (bp.systolic < MIN_BP_SYSTOLIC || bp.systolic > MAX_BP_SYSTOLIC) {
        issues.push({ field: 'bloodPressure', message: `Systolic pressure must be between ${MIN_BP_SYSTOLIC} and ${MAX_BP_SYSTOLIC} mmHg.` });
      }
      if (bp.diastolic < MIN_BP_DIASTOLIC || bp.diastolic > MAX_BP_DIASTOLIC) {
        issues.push({ field: 'bloodPressure', message: `Diastolic pressure must be between ${MIN_BP_DIASTOLIC} and ${MAX_BP_DIASTOLIC} mmHg.` });
      }
    }
  }

  return issues;
}

export function validateNeurodegenerativeRiskInputs(inputs: NeurodegenerativeRiskInputs): ClinicalValidationIssue[] {
  const issues: ClinicalValidationIssue[] = [];

  if (!Number.isInteger(inputs.age) || inputs.age < 45 || inputs.age > 95) {
    issues.push({ field: 'age', message: 'Age must be an integer between 45 and 95 years for this risk model.' });
  }

  if (!Number.isInteger(inputs.mmse) || inputs.mmse < MIN_MMSE || inputs.mmse > MAX_MMSE) {
    issues.push({ field: 'mmse', message: `MMSE must be an integer between ${MIN_MMSE} and ${MAX_MMSE}.` });
  }

  if (!Number.isInteger(inputs.moca) || inputs.moca < MIN_MOCA || inputs.moca > MAX_MOCA) {
    issues.push({ field: 'moca', message: `MoCA must be an integer between ${MIN_MOCA} and ${MAX_MOCA}.` });
  }

  if (!Number.isFinite(inputs.tremorFrequency) || inputs.tremorFrequency < MIN_TREMOR_HZ || inputs.tremorFrequency > MAX_TREMOR_HZ) {
    issues.push({ field: 'tremorFrequency', message: `Tremor frequency must be between ${MIN_TREMOR_HZ} and ${MAX_TREMOR_HZ} Hz.` });
  }

  if (!Number.isFinite(inputs.gaitSpeed) || inputs.gaitSpeed < MIN_GAIT_SPEED || inputs.gaitSpeed > MAX_GAIT_SPEED) {
    issues.push({ field: 'gaitSpeed', message: `Gait speed must be between ${MIN_GAIT_SPEED} and ${MAX_GAIT_SPEED} m/s.` });
  }

  if (!Number.isFinite(inputs.cerebralVolumeIndex) || inputs.cerebralVolumeIndex < MIN_CEREBRAL_VOLUME || inputs.cerebralVolumeIndex > MAX_CEREBRAL_VOLUME) {
    issues.push({ field: 'cerebralVolumeIndex', message: `Cerebral volume index must be between ${MIN_CEREBRAL_VOLUME} and ${MAX_CEREBRAL_VOLUME}%.` });
  }

  return issues;
}

export function validateClinicalFile(file: File | null, expectedExtension?: string): ClinicalValidationIssue[] {
  const issues: ClinicalValidationIssue[] = [];

  if (!file) {
    issues.push({ field: 'file', message: 'A clinical file is required.' });
    return issues;
  }

  const filename = file.name.toLowerCase();
  const normalizedExpectedExtension = expectedExtension?.toLowerCase();
  const acceptedExtensions = ['.edf', '.dcm', '.nii', '.nii.gz', '.nrrd', '.mha', '.mhd'];
  const isAccepted = acceptedExtensions.some((ext) => filename.endsWith(ext)) || (normalizedExpectedExtension ? filename.endsWith(normalizedExpectedExtension) : false);
  if (!isAccepted) {
    issues.push({ field: 'file', message: 'Unsupported file type. Please upload an EDF, DICOM, or NIfTI file.' });
  }

  if (file.size <= 0) {
    issues.push({ field: 'file', message: 'The selected file is empty.' });
  }

  if (file.size > 2 * 1024 * 1024 * 1024) {
    issues.push({ field: 'file', message: 'The selected file is too large. Maximum size is 2 GB.' });
  }

  return issues;
}
