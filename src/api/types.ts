/** Types mirrored from the implemented FastAPI routers and Pydantic schemas. */

export type UUID = string;
export type ISODateTime = string;
export type JsonPrimitive = string | number | boolean | null;
export type JsonValue = JsonPrimitive | JsonObject | JsonValue[];
export interface JsonObject { [key: string]: JsonValue; }

export interface ApiErrorPayload {
  detail?: string | JsonValue;
  error?: string;
  message?: string;
  code?: string;
  errors?: JsonObject;
}

export interface ApiClientErrorShape {
  status: number;
  url: string;
  payload: ApiErrorPayload;
}

export interface HealthResponse { status: string; service: string; version: string; }
export interface LicensesResponse { licenses: string[]; }
export interface MetadataFieldsResponse { metadata_fields: string[]; }

export interface DatasetInput { name: string; description?: string | null; research_purpose?: string | null; dataset_type: string; modality: string; disease?: string | null; institution?: string | null; source_url?: string | null; download_url?: string | null; license: string; citation?: string | null; version?: string; language?: string | null; file_count?: number; total_size_bytes?: number; status?: string; validation_status?: string; tags?: JsonObject | null; }
export interface Dataset extends DatasetInput { id: UUID; created_at: ISODateTime; updated_at: ISODateTime; }
export interface DatasetVersionInput { version: string; version_name?: string | null; description?: string | null; changelog?: string | null; release_notes?: string | null; parent_version?: string | null; created_by?: string | null; metadata_snapshot?: JsonObject | null; validation_report?: JsonObject | null; checksum?: string | null; digital_fingerprint?: string | null; storage_location?: string | null; file_manifest?: JsonObject | null; file_count?: number; dataset_size?: number; }
export interface DatasetVersion extends DatasetVersionInput { id: UUID; dataset_id: UUID; is_latest: boolean; created_at: ISODateTime; status: string; provenance_summary?: JsonObject | null; lineage_summary?: JsonObject | null; }
export interface DatasetManifest { version_id: UUID; files: JsonObject[]; }

export interface UploadResponse { job_id: UUID; status: string; file_type?: string | null; files_discovered: number; storage_path?: string | null; }
export interface IngestionJobListItem { job_id: UUID; status: string; job_type: string; progress: number; total_files: number; created_at?: ISODateTime | null; }
export interface IngestionJob extends IngestionJobListItem { source?: string | null; processed_files: number; total_bytes: number; processed_bytes: number; error_message?: string | null; user_id?: string | null; priority: number; started_at?: ISODateTime | null; completed_at?: ISODateTime | null; }
export interface IngestionStatus { job_id: UUID; status: string; progress: number; }
export interface IngestionLog { log_id: UUID; level: string; message: string; details?: JsonObject | null; created_at?: ISODateTime | null; }
export interface IngestionFile { file_id: UUID; original_name: string; file_type: string; detected_type?: string | null; size_bytes: number; checksum?: string | null; validation_status: string; is_duplicate: boolean; metadata?: JsonObject | null; storage_path?: string | null; }
export interface IngestionMetadata { job_id: UUID; files: IngestionFile[]; }
export interface CancelResponse { job_id: UUID; status: string; message: string; }

export interface ClinicalImportResponse { job_id: UUID; dataset_id: UUID; status: string; }
export interface ClinicalJob { job_id: UUID; status: string; job_type: string; }
export interface ClinicalOperationResponse { job_id: UUID; status: string; report?: JsonObject; }
export interface ClinicalMetadata { dataset_id: UUID; version: string; schema: JsonObject | null; metadata: JsonObject; }
export interface ClinicalQualityReport { completeness?: number; consistency?: number; validity?: number; uniqueness?: number; missing_values?: number; duplicates?: number; shape?: number[]; [key: string]: JsonValue | undefined; }

export interface MriPreprocessResponse { job_id: UUID; status: string; profile?: string | null; [key: string]: JsonValue | undefined; }
export interface MriJob { job_id: UUID; status: string; profile?: string | null; metadata?: JsonObject | null; }
export interface MriMetadata { job_id: UUID; subject_id?: string | null; session_id?: string | null; modality?: string | null; dimensions?: number[] | null; voxel_spacing?: number[] | null; affine?: number[][] | null; orientation?: string[] | null; }

export interface MriAdPipelineResponse {
  subject_id: string;
  session_id?: string | null;
  modality: string;
  segmentation_path: string;
  overlay_image_path: string;
  overlay_image_data: string;
  confidence: number;
  feature_importance: { feature: string; importance: number }[];
  region_metrics: { region: string; dice: number; volume: number }[];
  disclaimer: string;
}

export interface StorageObject { id: UUID; dataset_id: UUID; version_id: UUID; modality: string; layer: string; file_type: string; disease_category?: string | null; license?: string | null; source?: string | null; citation?: string | null; checksum?: string | null; size_bytes: number; mime_type?: string | null; storage_path: string; validation_status: string; created_at: ISODateTime; updated_at: ISODateTime; }
export interface StorageSearchResult { items: StorageObject[]; total: number; }
export interface StorageUploadInput { file: File; dataset_id: UUID; version_id: UUID; modality: string; layer: string; file_type: string; disease_category?: string; license?: string; source?: string; citation?: string; [key: string]: unknown; }

/* ── Stronger return types for endpoints that previously used Record<string, unknown> ── */

export interface DatasetValidationResult {
  dataset_id: UUID;
  passed: boolean;
  summary?: string;
  report?: JsonObject;
  [key: string]: JsonValue | undefined;
}

export interface DatasetLineage {
  dataset_id: UUID;
  lineage: JsonObject[];
  [key: string]: JsonValue | undefined;
}

export interface DatasetProvenance {
  dataset_id: UUID;
  provenance: JsonObject[];
  [key: string]: JsonValue | undefined;
}

export interface DatasetVersionComparison {
  left_version_id: UUID;
  right_version_id: UUID;
  changes: JsonObject[];
  [key: string]: JsonValue | undefined;
}

export interface DatasetVersionHistory {
  version_id: UUID;
  history: JsonObject[];
  [key: string]: JsonValue | undefined;
}

export interface StorageStructure {
  layers: string[];
  modalities: string[];
  buckets?: JsonObject[];
  [key: string]: JsonValue | undefined;
}

export interface MlModelSummary {
  id: UUID;
  name: string;
  version?: string | null;
  status?: string | null;
  description?: string | null;
}

export interface MlModelEvaluation {
  model_id: UUID;
  accuracy?: number;
  calibration_points?: Array<{ expected: number; observed: number }>;
  confusion_matrix?: { labels: string[]; matrix: number[][] };
  feature_importance?: Array<{ feature: string; importance?: number | null }>;
  metrics?: JsonObject;
}

export interface MlModelCard {
  model_id: UUID;
  description: string;
  training_data_summary: string;
  intended_use: string;
  limitations: string;
}

export interface MlDataQualityIssue {
  source: string;
  severity: string;
  message: string;
}

export interface MlExperimentRun {
  id: UUID;
  name: string;
  status: string;
  metrics: JsonObject;
  created_at?: ISODateTime | null;
}

/* ── Error utility — replaces untyped error handling in UI code ── */

export function isApiErrorPayload(value: unknown): value is ApiErrorPayload {
  if (!value || typeof value !== "object") return false;
  const candidate = value as Record<string, unknown>;
  return "detail" in candidate || "error" in candidate || "message" in candidate || "code" in candidate || "errors" in candidate;
}

/** Safely extract a human-readable message from an `unknown` error. */
export function getErrorMessage(error: unknown): string {
  if (error instanceof Error) return error.message;
  if (typeof error === "string") return error;
  if (isApiErrorPayload(error)) {
    if (typeof error.detail === "string") return error.detail;
    if (typeof error.message === "string") return error.message;
    if (typeof error.error === "string") return error.error;
  }
  return "An unexpected error occurred";
}

