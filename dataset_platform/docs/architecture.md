# EMDIP Architecture Diagrams

## 1. Component Architecture

```mermaid
graph TB
    subgraph "REST API Layer"
        API["FastAPI Router<br/>/ingestion/*"]
    end

    subgraph "Service Layer"
        US["Upload Service"]
        FD["File Discovery Engine"]
        FTD["File Type Detector"]
        EXT["Extractor Registry"]
        VAL["Validation Engine"]
        DUP["Duplicate Detector"]
        SR["Storage Router"]
        NS["Notification Service"]
        PL["Ingestion Pipeline"]
    end

    subgraph "Queue Layer"
        CW["Celery Worker"]
        RB["Redis Broker"]
    end

    subgraph "Extractors"
        DICOM["DICOM Extractor"]
        NIFTI["NIfTI Extractor"]
        EDF["EDF Extractor"]
        CSV["CSV Extractor"]
        JSON["JSON Extractor"]
    end

    subgraph "Storage Layer"
        MC["MinIO Client"]
        MINIO["MinIO Server"]
        PG["PostgreSQL"]
    end

    API --> US
    API --> PL
    PL --> FD
    PL --> FTD
    PL --> EXT
    PL --> VAL
    PL --> DUP
    PL --> SR
    PL --> NS
    API --> CW
    CW --> RB
    CW --> PL
    EXT --> DICOM
    EXT --> NIFTI
    EXT --> EDF
    EXT --> CSV
    EXT --> JSON
    SR --> MC
    MC --> MINIO
    PL --> PG
    NS --> PG
```

## 2. Ingestion Lifecycle Sequence

```mermaid
sequenceDiagram
    participant Client
    participant API
    participant Upload as Upload Service
    participant Queue as Celery Worker
    participant Discovery as File Discovery
    participant Detector as Type Detector
    participant Extractor as Metadata Extractor
    participant Validator as Validator
    participant DupCheck as Duplicate Detector
    participant Storage as Storage Router
    participant DB as PostgreSQL
    participant Notify as Notifications

    Client->>API: POST /ingestion/upload
    API->>DB: Create IngestionJob (QUEUED)
    API->>Upload: receive_single(stream)
    Upload-->>API: (path, sha256, size)
    API->>Queue: process_ingestion_job.delay(job_id)
    API-->>Client: 201 {job_id, status: "queued"}

    Queue->>DB: Update status → DISCOVERING
    Queue->>Discovery: scan(job_dir)
    Discovery-->>Queue: InventoryReport

    loop For each file
        Queue->>DB: Update status → DETECTING
        Queue->>Detector: detect(filename, header)
        Detector-->>Queue: FileTypeResult

        Queue->>DB: Update status → EXTRACTING
        Queue->>Extractor: extract(file_path)
        Extractor-->>Queue: metadata dict

        Queue->>DB: Update status → VALIDATING
        Queue->>Validator: validate(payload, file_type)
        Validator-->>Queue: ValidationResult

        Queue->>DB: Update status → DEDUPLICATING
        Queue->>DupCheck: check(checksum, size, metadata)
        DupCheck-->>Queue: DuplicateResult

        Queue->>DB: Update status → STORING
        Queue->>Storage: route(file, modality, layer)
        Storage-->>Queue: StorageDestination

        Queue->>DB: Record provenance
    end

    Queue->>DB: Update status → COMPLETED
    Queue->>Notify: notify_processing_finished()
    Notify-->>Client: Webhook (optional)
```

## 3. Data Flow

```mermaid
flowchart LR
    subgraph Input
        F1["DICOM .dcm"]
        F2["NIfTI .nii/.nii.gz"]
        F3["EDF .edf"]
        F4["CSV .csv"]
        F5["JSON .json"]
        F6["ZIP Archive"]
    end

    subgraph Detection
        MB["Magic Bytes"]
        EX["Extension"]
        HE["Heuristic"]
    end

    subgraph Extraction
        DX["DICOM Tags"]
        NX["NIfTI Header"]
        EX2["EDF Channels"]
        CX["CSV Schema"]
        JX["JSON Schema"]
    end

    subgraph Validation
        INT["Integrity"]
        REQ["Required Fields"]
        SZ["Size Check"]
        ENC["Encoding"]
    end

    subgraph Storage
        RAW["Raw Layer"]
        VAL2["Validated Layer"]
    end

    F1 & F2 & F3 & F4 & F5 & F6 --> MB & EX & HE
    MB & EX & HE --> DX & NX & EX2 & CX & JX
    DX & NX & EX2 & CX & JX --> INT & REQ & SZ & ENC
    INT & REQ & SZ & ENC --> RAW --> VAL2
```

## 4. Job Lifecycle State Machine

```mermaid
stateDiagram-v2
    [*] --> QUEUED
    QUEUED --> DISCOVERING: Worker picks up
    DISCOVERING --> DETECTING: Files inventoried
    DETECTING --> EXTRACTING: Types identified
    EXTRACTING --> VALIDATING: Metadata extracted
    VALIDATING --> DEDUPLICATING: Validation complete
    DEDUPLICATING --> STORING: Duplicates checked
    STORING --> REGISTERING: Files routed
    REGISTERING --> COMPLETED: Dataset registered

    QUEUED --> CANCELLED: User cancels
    DISCOVERING --> CANCELLED: User cancels
    DETECTING --> CANCELLED: User cancels
    EXTRACTING --> CANCELLED: User cancels
    VALIDATING --> CANCELLED: User cancels
    DEDUPLICATING --> CANCELLED: User cancels
    STORING --> CANCELLED: User cancels

    DISCOVERING --> FAILED: Error
    DETECTING --> FAILED: Error
    EXTRACTING --> FAILED: Error
    VALIDATING --> FAILED: Error
    STORING --> FAILED: Error
    REGISTERING --> FAILED: Error

    FAILED --> QUEUED: Retry (up to 3x)
    COMPLETED --> [*]
    CANCELLED --> [*]
    FAILED --> [*]
```

## 5. Failure Recovery Workflow

```mermaid
flowchart TD
    START["Task Execution"] --> CHECK{"Check<br/>cancellation"}
    CHECK -->|Cancelled| CANCEL["Mark CANCELLED<br/>Notify user"]
    CHECK -->|Active| EXEC["Execute pipeline step"]

    EXEC --> SUCCESS{"Step<br/>succeeded?"}
    SUCCESS -->|Yes| NEXT["Next step"]
    SUCCESS -->|No| RETRY{"Retries<br/>remaining?"}

    RETRY -->|Yes| BACKOFF["Exponential backoff<br/>2^n × 60s"]
    BACKOFF --> REQUEUE["Re-queue task"]
    REQUEUE --> CHECK

    RETRY -->|No| FAIL["Mark FAILED<br/>Record error<br/>Notify user"]

    NEXT --> CHECK
    NEXT --> DONE["Mark COMPLETED<br/>Notify user"]

    CANCEL --> LOG["Audit log"]
    FAIL --> LOG
    DONE --> LOG
```
