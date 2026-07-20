import test from 'node:test';
import assert from 'node:assert/strict';
import { createAuditReportRecord } from '../src/lib/reportAudit';

test('creates an immutable report record with traceability metadata', () => {
  const record = createAuditReportRecord({
    patientId: 'PAT-001',
    sessionId: 'session-001',
    reportType: 'General_Clinical',
    sourceReferences: [
      { kind: 'patient_profile', id: 'PAT-001' },
      { kind: 'module_state', id: 'mri' },
    ],
    clinicianSignOff: 'Pending clinician review',
    content: 'Server-generated clinical report content',
    modelVersion: 'neuroverse-report-v1',
  });

  assert.equal(record.immutable, true);
  assert.equal(record.patient_id, 'PAT-001');
  assert.equal(record.session_id, 'session-001');
  assert.equal(record.report_type, 'General_Clinical');
  assert.equal(record.model_version, 'neuroverse-report-v1');
  assert.equal(record.clinician_sign_off, 'Pending clinician review');
  assert.ok(record.report_id.startsWith('report-'));
  assert.ok(record.source_references.some((ref) => ref.id === 'PAT-001'));
});
