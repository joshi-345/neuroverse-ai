# NEUROVERSE AI — DATABASE DESIGN SPECIFICATION
**Version:** 1.0.0  
**Status:** Under Engineering Review  

---

## 1. Multi-tier Storage Strategy
NeuroVerse AI adopts a hybrid storage engine architecture to resolve the conflicting requirements of medical imaging assets, time-series EEG waveforms, and highly structured relational patient registries.

```
       +--------------------------------------------------------------------------------+
       |                               DATA STORAGE TIER                                |
       +-----------------------+-----------------------+--------------------------------+
       |     STORAGE ENGINE    |      DATA DOMAIN      |          JUSTIFICATION         |
       +-----------------------+-----------------------+--------------------------------+
       | PostgreSQL            | Patient registries,   | ACID compliance, complex joint |
       |                       | organizational roles, | relational constraints for     |
       |                       | audit logs, and keys  | security and auditability.     |
       +-----------------------+-----------------------+--------------------------------+
       | MinIO / AWS S3        | Raw NIfTI, DICOM scans| Elastic scalability, low-cost  |
       |                       | and saved PDF reports | object storage, direct pre-    |
       |                       |                       | signed upload capability.      |
       +-----------------------+-----------------------+--------------------------------+
       | TimescaleDB           | High-frequency EEG,   | Sub-millisecond continuous     |
       |                       | electroelectrophy-    | aggregations, highly compressed|
       |                       | siological microvolts | hypertable partitions.         |
       +-----------------------+-----------------------+--------------------------------+
       | Redis                 | Shared cache, active  | Sub-millisecond read access for|
       |                       | clinical sessions     | interactive workspace loops.   |
       +-----------------------+-----------------------+--------------------------------+
```

---

## 2. Relational Database Schema (PostgreSQL)
Below is the core logical schema for structured patient metadata and diagnostic tracking records.

```mermaid
erDiagram
    PATIENTS {
        uuid id PK
        string registry_id
        string full_name
        integer age
        string gender
        text clinical_notes
        timestamp created_at
    }
    
    MRI_SCANS {
        uuid id PK
        uuid patient_id FK
        string dicom_s3_uri
        string tumor_class_prediction
        float prediction_confidence
        integer coordinate_x
        integer coordinate_y
        float estimated_volume_cm3
        timestamp scanned_at
    }

    EEG_RECORDINGS {
        uuid id PK
        uuid patient_id FK
        string state_preset_id
        float alpha_power_density
        float beta_power_density
        float theta_power_density
        float delta_power_density
        boolean seizure_detected
        timestamp recorded_at
    }

    CLINICAL_REPORTS {
        uuid id PK
        uuid patient_id FK
        text md_report_content
        string generated_by_model
        timestamp generated_at
    }

    PATIENTS ||--o{ MRI_SCANS : "scanned"
    PATIENTS ||--o{ EEG_RECORDINGS : "recorded"
    PATIENTS ||--o{ CLINICAL_REPORTS : "summarized"
```

---

## 3. Indexing & Partitioning Recommendations
- **MRI_SCANS Partitioning**: List-partitioned by `tumor_class_prediction` to optimize research search queries for specific clinical cohort studies.
- **EEG_RECORDINGS Indexing**: Build an index on `(patient_id, recorded_at)` using a B-Tree structure to support rapid chronological loading of past recordings for baseline comparison.
- **CLINICAL_REPORTS full-text search**: Enable a GIN (Generalized Inverted Index) on `md_report_content` to allow clinicians to perform instant keyword lookups across thousands of unstructured reports.
