import test from 'node:test';
import assert from 'node:assert/strict';
import { validatePatientProfile, validateNeurodegenerativeRiskInputs, validateClinicalFile } from '../src/lib/clinicalValidation';

test('valid patient profile passes validation', () => {
  const issues = validatePatientProfile({
    id: 'PAT-001',
    name: 'Jane Doe',
    age: 67,
    gender: 'Female',
    clinicalNotes: 'Mild short-term memory decline and tremor noted.',
    medications: 'Donepezil 5mg',
    restingHr: 72,
    bloodPressure: '128/82 mmHg',
    handedness: 'Right',
    medicalHistory: ['2024-01-01: baseline assessment'],
  });

  assert.deepEqual(issues, []);
});

test('blood pressure validation accepts mmHg and kPa values', () => {
  const mmHgIssues = validatePatientProfile({
    id: 'PAT-001',
    name: 'Jane Doe',
    age: 67,
    gender: 'Female',
    clinicalNotes: 'Mild short-term memory decline and tremor noted.',
    medications: 'Donepezil 5mg',
    restingHr: 72,
    bloodPressure: '128/82 mmHg',
    handedness: 'Right',
    medicalHistory: [],
  });

  const kPaIssues = validatePatientProfile({
    id: 'PAT-001',
    name: 'Jane Doe',
    age: 67,
    gender: 'Female',
    clinicalNotes: 'Mild short-term memory decline and tremor noted.',
    medications: 'Donepezil 5mg',
    restingHr: 72,
    bloodPressure: '17.1/10.9 kPa',
    handedness: 'Right',
    medicalHistory: [],
  });

  assert.equal(mmHgIssues.length, 0);
  assert.equal(kPaIssues.length, 0);
});

test('neurodegenerative risk inputs reject out-of-range values', () => {
  const issues = validateNeurodegenerativeRiskInputs({
    age: 12,
    mmse: 35,
    moca: -1,
    apoe4: false,
    tremorFrequency: 14,
    gaitSpeed: 0.1,
    cerebralVolumeIndex: 101,
  });

  assert.ok(issues.some((issue) => issue.field === 'age'));
  assert.ok(issues.some((issue) => issue.field === 'mmse'));
  assert.ok(issues.some((issue) => issue.field === 'moca'));
  assert.ok(issues.some((issue) => issue.field === 'tremorFrequency'));
  assert.ok(issues.some((issue) => issue.field === 'gaitSpeed'));
  assert.ok(issues.some((issue) => issue.field === 'cerebralVolumeIndex'));
});

test('file validation rejects unsupported upload types', () => {
  const invalidFile = new File(['abc'], 'notes.txt', { type: 'text/plain' });
  const issues = validateClinicalFile(invalidFile, '.edf');

  assert.ok(issues.some((issue) => issue.field === 'file'));
});
