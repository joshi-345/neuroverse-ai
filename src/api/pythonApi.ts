import { PythonApiClient, jsonBody } from "./client";
import type { CancelResponse, ClinicalImportResponse, ClinicalJob, ClinicalMetadata, ClinicalOperationResponse, ClinicalQualityReport, Dataset, DatasetInput, DatasetLineage, DatasetManifest, DatasetProvenance, DatasetValidationResult, DatasetVersion, DatasetVersionComparison, DatasetVersionHistory, DatasetVersionInput, HealthResponse, IngestionJob, IngestionJobListItem, IngestionLog, IngestionMetadata, IngestionStatus, LicensesResponse, MetadataFieldsResponse, MlDataQualityIssue, MlExperimentRun, MlModelCard, MlModelEvaluation, MlModelSummary, MriJob, MriMetadata, MriPreprocessResponse, StorageObject, StorageSearchResult, StorageStructure, StorageUploadInput, UUID, UploadResponse } from "./types";

export interface IngestionJobFilters {
  status?: string;
  job_type?: string;
  limit?: number;
  offset?: number;
}

export interface StorageListFilters {
  modality?: string;
}

export interface PatientStateConsentRequest {
  accepted: boolean;
  actor: string;
  rationale?: string;
}

export interface PatientStateConsentResponse {
  accepted: boolean;
  actor: string;
  recorded_at: string;
}

export interface PatientStateRecordRequest {
  actor: string;
  kind: string;
  payload: Record<string, unknown>;
}

export interface PatientStateRecordResponse {
  id: string;
  kind: string;
  payload: Record<string, unknown>;
  created_at: string;
  updated_at: string;
}

export interface PatientStateAuditEntry {
  id: string;
  action: string;
  actor: string;
  resource: string;
  created_at: string;
}

export interface PatientRecord {
  id: string;
  name: string;
  age: number;
  gender: string;
  clinicalNotes: string;
  medications: string;
  restingHr: number;
  bloodPressure: string;
  handedness: string;
  medicalHistory?: string[];
}

export interface SessionHistoryEntry {
  id: string;
  patientId: string;
  name: string;
  startedAt: string;
  type: string;
  status: string;
}

/** Complete typed surface for the currently mounted Python FastAPI endpoints. */
export class NeuroVersePythonApi {
  constructor(private readonly client = new PythonApiClient()) {}
  health = () => this.client.request<HealthResponse>("/health");
  licenses = () => this.client.request<LicensesResponse>("/licenses");
  metadataFields = () => this.client.request<MetadataFieldsResponse>("/metadata");
  listDatasets = () => this.client.request<Dataset[]>("/datasets");
  getDataset = (id: UUID) => this.client.request<Dataset>(`/datasets/${id}`);
  createDataset = (payload: DatasetInput) => this.client.request<Dataset>("/datasets", { method: "POST", body: jsonBody(payload) });
  updateDataset = (id: UUID, payload: DatasetInput) => this.client.request<Dataset>(`/datasets/${id}`, { method: "PUT", body: jsonBody(payload) });
  deleteDataset = (id: UUID) => this.client.request<void>(`/datasets/${id}`, { method: "DELETE" });
  validateDataset = (id: UUID) => this.client.request<DatasetValidationResult>(`/datasets/${id}/validate`, { method: "POST" });
  listDatasetVersions = (id: UUID) => this.client.request<DatasetVersion[]>(`/datasets/${id}/versions`);
  createDatasetVersion = (id: UUID, payload: DatasetVersionInput) => this.client.request<DatasetVersion>(`/datasets/${id}/versions`, { method: "POST", body: jsonBody(payload) });
  getDatasetVersion = (id: UUID) => this.client.request<DatasetVersion>(`/versions/${id}`);
  getDatasetManifest = (id: UUID) => this.client.request<DatasetManifest>(`/versions/${id}/manifest`);
  getDatasetLineage = (id: UUID) => this.client.request<DatasetLineage>(`/datasets/${id}/lineage`);
  getDatasetProvenance = (id: UUID) => this.client.request<DatasetProvenance>(`/datasets/${id}/provenance`);
  compareDatasetVersions = (left: UUID, right: UUID) => this.client.request<DatasetVersionComparison>(`/versions/${left}/compare/${right}`);
  getDatasetVersionHistory = (id: UUID) => this.client.request<DatasetVersionHistory>(`/versions/${id}/history`);
  publishDatasetVersion = (id: UUID) => this.client.request<DatasetVersion>(`/versions/${id}/publish`, { method: "POST" });
  archiveDatasetVersion = (id: UUID) => this.client.request<DatasetVersion>(`/versions/${id}/archive`, { method: "POST" });
  uploadIngestion = (file: File, source?: string) => this.client.request<UploadResponse>("/ingestion/upload", { method: "POST", body: this.client.form({ file, source }) }, true);
  uploadIngestionFolder = (file: File, source?: string) => this.client.request<UploadResponse>("/ingestion/folder", { method: "POST", body: this.client.form({ file, source }) }, true);
  uploadIngestionArchive = (file: File, source?: string) => this.client.request<UploadResponse>("/ingestion/archive", { method: "POST", body: this.client.form({ file, source }) }, true);
  listIngestionJobs = (filters: IngestionJobFilters = {}) => {
    const params = new URLSearchParams();
    Object.entries(filters).forEach(([key, value]) => {
      if (value !== undefined) params.set(key, String(value));
    });
    const query = params.toString();
    return this.client.request<IngestionJobListItem[]>(query ? `/ingestion/jobs?${query}` : "/ingestion/jobs", {}, true);
  };
  getIngestionJob = (id: UUID) => this.client.request<IngestionJob>(`/ingestion/jobs/${id}`, {}, true);
  getIngestionStatus = (id: UUID) => this.client.request<IngestionStatus>(`/ingestion/jobs/${id}/status`, {}, true);
  cancelIngestionJob = (id: UUID) => this.client.request<CancelResponse>(`/ingestion/jobs/${id}/cancel`, { method: "POST" }, true);
  getIngestionLogs = (id: UUID) => this.client.request<IngestionLog[]>(`/ingestion/jobs/${id}/logs`, {}, true);
  getIngestionMetadata = (id: UUID) => this.client.request<IngestionMetadata>(`/ingestion/jobs/${id}/metadata`, {}, true);
  importClinical = (file: File, datasetName: string, source?: string) => this.client.request<ClinicalImportResponse>("/clinical/import", { method: "POST", body: this.client.form({ file, dataset_name: datasetName, source }) });
  cleanClinical = (jobId: UUID, dropDuplicates = true, fillMissing = "median") => this.client.request<ClinicalOperationResponse>("/clinical/clean", { method: "POST", body: jsonBody({ job_id: jobId, drop_duplicates: dropDuplicates, fill_missing: fillMissing }) });
  encodeClinical = (jobId: UUID, method = "one-hot") => this.client.request<ClinicalOperationResponse>("/clinical/encode", { method: "POST", body: jsonBody({ job_id: jobId, method }) });
  scaleClinical = (jobId: UUID, method = "standard") => this.client.request<ClinicalOperationResponse>("/clinical/scale", { method: "POST", body: jsonBody({ job_id: jobId, method }) });
  validateClinical = (jobId: UUID) => this.client.request<ClinicalOperationResponse>("/clinical/validate", { method: "POST", body: jsonBody({ job_id: jobId }) });
  listClinicalJobs = () => this.client.request<ClinicalJob[]>("/clinical/jobs");
  getClinicalResults = (jobId: UUID) => this.client.request<ClinicalOperationResponse>(`/clinical/results/${jobId}`);
  getClinicalMetadata = (jobId: UUID) => this.client.request<ClinicalMetadata>(`/clinical/metadata/${jobId}`);
  getClinicalQuality = (jobId: UUID) => this.client.request<ClinicalQualityReport>(`/clinical/qc/${jobId}`);
  preprocessMri = (file: File, subjectId?: string, sessionId?: string, profile?: string) => this.client.request<MriPreprocessResponse>("/mri/preprocess", { method: "POST", body: this.client.form({ file, subject_id: subjectId, session_id: sessionId, profile }) }, true);
  runMriAdPipeline = (file: File, subjectId: string, sessionId?: string) => this.client.request<MriAdPipelineResponse>("/mri/ad/pipeline", { method: "POST", body: this.client.form({ file, subject_id: subjectId, session_id: sessionId }) }, true);
  batchPreprocessMri = (files: File[], profile?: string) => { const form = this.client.form({ profile }); files.forEach((file) => form.append("files", file)); return this.client.request<MriPreprocessResponse[]>("/mri/batch", { method: "POST", body: form }, true); };
  listMriJobs = () => this.client.request<MriJob[]>("/mri/jobs", {}, true);
  getMriJob = (id: UUID) => this.client.request<MriJob>(`/mri/jobs/${id}`, {}, true);
  getMriMetadata = (id: UUID) => this.client.request<MriMetadata>(`/mri/metadata/${id}`, {}, true);
  listMlModels = () => this.client.request<MlModelSummary[]>("/ml/models");
  getMlModelEvaluation = (id: UUID) => this.client.request<MlModelEvaluation>(`/ml/models/${id}/evaluation`);
  getMlModelCard = (id: UUID) => this.client.request<MlModelCard>(`/ml/models/${id}/card`);
  getMlDataQuality = (id: UUID) => this.client.request<MlDataQualityIssue[]>(`/ml/models/${id}/data-quality`);
  getMlExperimentHistory = (id: UUID) => this.client.request<MlExperimentRun[]>(`/ml/models/${id}/experiments`);
  uploadStorage = (input: StorageUploadInput) => this.client.request<StorageObject>("/storage/upload", { method: "POST", body: this.client.form(input) });
  validateStorageObject = (id: UUID) => this.client.request<StorageObject>(`/storage/objects/${id}/validate`, { method: "POST" });
  listStorageObjects = (filters: StorageListFilters = {}) => {
    const params = new URLSearchParams();
    if (filters.modality !== undefined) params.set("modality", filters.modality);
    const query = params.toString();
    return this.client.request<StorageSearchResult>(query ? `/storage/objects?${query}` : "/storage/objects");
  };
  downloadStorageObject = (id: UUID) => this.client.download(`/storage/objects/${id}/download`);
  getStorageStructure = () => this.client.request<StorageStructure>("/storage/structure");
  consentToPatientState = (payload: PatientStateConsentRequest) => this.client.request<PatientStateConsentResponse>("/patient-state/consent", { method: "POST", body: jsonBody(payload) });
  savePatientState = (payload: PatientStateRecordRequest) => this.client.request<PatientStateRecordResponse>("/patient-state", { method: "PUT", body: jsonBody(payload) });
  loadPatientState = (kind: string, actor: string) => this.client.request<PatientStateRecordResponse>(`/patient-state?kind=${encodeURIComponent(kind)}&actor=${encodeURIComponent(actor)}`);
  listPatientStateAudit = () => this.client.request<PatientStateAuditEntry[]>("/patient-state/audit");
  searchPatients = (query?: string) => this.client.request<PatientRecord[]>(`/patients${query ? `?query=${encodeURIComponent(query)}` : ""}`);
  getSessionHistory = (actor?: string) => this.client.request<SessionHistoryEntry[]>(`/sessions${actor ? `?actor=${encodeURIComponent(actor)}` : ""}`);
}

export const pythonApi = new NeuroVersePythonApi();
