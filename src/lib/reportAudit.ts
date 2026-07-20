export interface ReportSourceReference {
  kind: string;
  id: string;
  label?: string;
}

export interface AuditReportRecord {
  report_id: string;
  created_at: string;
  patient_id: string;
  session_id: string;
  report_type: string;
  source_references: ReportSourceReference[];
  model_version: string;
  clinician_sign_off: string;
  content: string;
  immutable: true;
}

export function createAuditReportRecord(input: {
  patientId: string;
  sessionId: string;
  reportType: string;
  sourceReferences: ReportSourceReference[];
  clinicianSignOff: string;
  content: string;
  modelVersion: string;
}): AuditReportRecord {
  return {
    report_id: `report-${Date.now()}-${Math.random().toString(16).slice(2, 8)}`,
    created_at: new Date().toISOString(),
    patient_id: input.patientId,
    session_id: input.sessionId,
    report_type: input.reportType,
    source_references: input.sourceReferences,
    model_version: input.modelVersion,
    clinician_sign_off: input.clinicianSignOff,
    content: input.content,
    immutable: true,
  };
}
