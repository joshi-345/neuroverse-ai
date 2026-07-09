# NEUROVERSE AI — MEDICAL AI ARCHITECTURE DESIGN DOCUMENT (MAADD)
**Version:** 1.0.0  
**Classification:** Confidential - Research & Engineering Group  
**Target Release:** Enterprise Research Sandbox (v1.0.0)  
**Authors:** Chief AI Officer, Chief Medical Officer, Lead Machine Learning Platform Engineer, Principal Neuroscientist  

---

## 1. Executive Summary
This Medical AI Architecture Design Document (MAADD) specifies the end-to-end clinical AI architecture of **NeuroVerse AI**. The platform is designed as a modular, multimodal intelligence system to ingest, process, validate, analyze, and translate complex neuroscience datasets—specifically high-resolution structural MRI scans, multi-channel EEG signals, and longitudinal patient health records—into explainable, actionable insights.

The platform's design focuses strictly on **Clinical Decision Support (CDS)**. It acts as an expert secondary advisor for radiologists, neurologists, and academic clinical investigators. All automated predictions, segmentations, and risks computed by the platform are presented with rigorous confidence metrics and visual saliency masks, under a persistent "human-in-the-loop" framework to guarantee clinical safety and transparency.

---

## 2. Medical AI Vision
The ultimate objective of NeuroVerse AI is to bridge the gap between complex neuroscientific data modalities and actionable clinical research. Rather than deploying isolated machine learning models that address singular diagnostic tasks, NeuroVerse AI implements a unified, multimodal inference mesh. By correlating spatial anatomical indicators (from MRI scans) with temporal physiological fluctuations (from high-density EEG) and structured cognitive assessments (MMSE/MoCA scores), the platform creates a highly dimensional, holistic representation of patient neuro-health.

---

## 3. Core Design Principles
1. **Explainable AI (XAI) First**: Every deep learning output must be accompanied by an attribution map, saliency contour, or feature importance vector. Black-box models are strictly restricted from single-agent diagnostic assertions.
2. **Clinical Rigor & Academic Grounding**: All descriptions, automated summaries, and diagnostic categories are expressed in standard, academically validated anatomical and neurophysiological nomenclature.
3. **Reproducibility of Research Workflows**: Full tracking of dataset lineages, random seeds, hyperparameters, and model checkpoints is enforced across the training and testing pipelines.
4. **Data Privacy by Design**: Full client-side scrub options and sanitization of Patient Health Information (PHI) before any cloud-side processing or external API orchestration to remain compliant with HIPAA and GDPR standards.
5. **Human-in-the-Loop Safeguards**: The platform operates as a decision-support assistant. No critical clinical recommendations or findings are finalized without human neuro-specialist verification.

---

## 4. High-Level Medical AI Architecture
The NeuroVerse AI system is divided into five logical layers that govern the flow of data from raw biological sensor streams to clinical insights and reports.

```mermaid
graph TD
    %% Source Modalities
    subgraph Data Acquisition [1. Acquisition Layer]
        MRI_DICOM[MRI DICOM/NIfTI Scans]
        EEG_EDF[EEG Waveforms EDF/GDF]
        EHR_Scores[EHR Registry & Cognitive Scores]
    end

    %% Ingestion and Validation
    subgraph Ingestion_Validation [2. Ingestion & Quality Layer]
        Upload_Svc[Multi-modal Ingestion Service]
        Quality_Filter[Data Validation & QA Filters]
    end
    
    %% Preprocessing and Features
    subgraph Processing_Feature [3. Pipeline Processing Layer]
        Image_Proc[MRI: Skull Stripping, Registration, Bias Field]
        Signal_Proc[EEG: Butterworth Filters, Epoching, FFT PSD]
        Feature_Engine[Feature Fusion Mesh: Radiomic & Electrophysiological features]
    end

    %% Model Development and Serve
    subgraph AI_Engine_Layer [4. Model Execution & Inference Layer]
        direction TB
        NeuroVision[NeuroVision: 3D-CNN Tumor Segmenter]
        NeuroSignal[NeuroSignal: EEG Temporal Transformer]
        NeuroPredict[NeuroPredict: Multi-variant Cox Predictor]
        Triton_Server[Triton Model Server / Google Gemini 3.5]
    end

    %% CDS, Report, XAI
    subgraph Output_CDS [5. Clinical Interface Layer]
        CDS_Workflow[Clinical Review Dashboard & XAI Grad-CAM]
        Report_Generator[Clinical CDS Report Generator]
        MD_Export[Multi-format Export Workspaces]
    end

    %% Data Flow Connections
    MRI_DICOM & EEG_EDF & EHR_Scores --> Upload_Svc
    Upload_Svc --> Quality_Filter
    Quality_Filter -->|MRI| Image_Proc
    Quality_Filter -->|EEG| Signal_Proc
    Quality_Filter -->|Clinical| Feature_Engine
    Image_Proc & Signal_Proc --> Feature_Engine
    Feature_Engine --> NeuroVision & NeuroSignal & NeuroPredict
    NeuroVision & NeuroSignal & NeuroPredict --> Triton_Server
    Triton_Server --> CDS_Workflow
    CDS_Workflow --> Report_Generator
    Report_Generator --> MD_Export
```

---

## 5. Data Ingestion Layer
The Ingestion Layer is designed to handle high-volume, multi-format medical data payloads.

```mermaid
sequenceDiagram
    autonumber
    actor Clinician as Clinician / Researcher
    participant Portal as Ingestion Web Portal
    participant S3 as Secure Object Storage (S3/MinIO)
    participant Gateway as Express Ingestion API
    participant DB as PostgreSQL Database
    
    Clinician->+Portal: Select files (DICOM, NIfTI, .EDF, EHR JSON)
    Portal->+Gateway: POST /api/ingest/init (file metadata)
    Gateway->+DB: Register file entry (Pending Validation)
    DB-->>-Gateway: Return Session & Signed Upload URL
    Gateway-->>-Portal: Signed Pre-signed Upload URL
    Portal->+S3: Direct secure upload (Encrypted-at-rest S3)
    S3-->>-Portal: Confirm Upload Complete (checksum mismatch validation)
    Portal->-Clinician: Display Upload Succeeded, Initiating AI Pipeline
```

### Ingestion Protocol Details:
- **MRI Upload Service**: Supports `.nii`, `.nii.gz` (NIfTI format), and raw compressed zip archives of `.dcm` files (DICOM standard, conforming to PS3.10 standards).
- **EEG Electrophysiology Service**: Supports `.edf` (European Data Format) and `.gdf` (General Data Format) streams, automatically extracting recording sample rates, hardware filter specifications, and electrode mapping channel configurations.
- **Patient Cognitive Registry**: API endpoints accepting demographic vectors and cognitive diagnostic matrices (MMSE, MoCA, UPDRS scales) via securely signed JSON envelopes.

---

## 6. Data Validation Layer
Before any data moves downstream to GPU-bound deep learning pipelines, it undergoes a strict multi-modal validation checklist:

```mermaid
graph TD
    Upload[Ingested Data Stream] --> Schema_Check{JSON Schema Validation}
    Schema_Check -->|Fail| Terminate[Return Error to Client]
    Schema_Check -->|Pass| Type_Check{Modality Classification}
    
    Type_Check -->|MRI| MRI_QA{MRI Header & Quality checks}
    Type_Check -->|EEG| EEG_QA{Electrode Impedance & NaN checks}
    
    MRI_QA -->|Low Resolution / Artifacts| Terminate
    MRI_QA -->|Pass| Preprocess_MRI[Proceed to MRI Pipeline]
    
    EEG_QA -->|High Impedance & Saturation| Terminate
    EEG_QA -->|Pass| Preprocess_EEG[Proceed to EEG Pipeline]
```

### Validation Quality Assurance Metrics:
- **MRI Spatial Integrity Checks**: Verified via voxel size checking. Minimum voxel matrix must be $256 \times 256 \times 176$ with a slice thickness of $\leq 1.5\text{ mm}$ to ensure high-fidelity structural rendering.
- **EEG Signal Impedance Audits**: Checks and rejects channels where standard deviation drops below $0.1\text{ µV}$ (flatline/loose electrode indicator) or where artifact peaks exceed $350\text{ µV}$ (electrode movement/sweating artifact).
- **Clinical Schema Alignment**: MMSE values must be bounded between $0$ and $30$. MoCA scores must fall strictly between $0$ and $30$. Patient ages must fall within a reasonable biological cohort range of $18$ to $105$ years.

---

## 7. Data Preprocessing Layer
Raw medical signals contain substantial noise that must be filtered out before feature extraction.

```mermaid
graph TD
    subgraph MRI Preprocessing Pipeline
        MRI_Raw[Raw T2-FLAIR NIfTI] --> Skull_Strip[FSL-BET Skull Stripping]
        Skull_Strip --> Bias_Field[N4ITK Bias Field Correction]
        Bias_Field --> Registration[MNI152 Spatial Registration]
        Registration --> Intensity_Norm[Z-Score Intensity Normalization]
    end

    subgraph EEG Preprocessing Pipeline
        EEG_Raw[Raw EDF Signal] --> Decimate[Resample to 250 Hz]
        Decimate --> Bandpass[0.5 - 70 Hz Butterworth Filter]
        Bandpass --> Notch[50 / 60 Hz Line Noise Filter]
        Notch --> ICA[ICA Artifact Removal - EOG, EMG]
    end
```

### MRI Pipeline Specifics:
1. **FSL-BET Skull Stripping**: Eliminates non-brain anatomical structures (scalp, eyes, skull bones) to prevent misleading neural network features.
2. **N4ITK Bias Field Correction**: Resolves low-frequency spatial intensity variations caused by RF coil inhomogeneity in high-field MR systems (e.g., 3T MRI scanners).
3. **MNI152 Spatial Registration**: Affinely registers individual scans into a standardized template space (MNI152) to maintain absolute structural coordinate consistency.

### EEG Pipeline Specifics:
1. **0.5 - 70 Hz Butterworth Filter**: Preserves classical clinical frequency bands (Delta, Theta, Alpha, Beta, Gamma) while suppressing high-frequency electromyographic (EMG) noise and low-frequency motion drift.
2. **50 / 60 Hz Notch Filter**: Eliminates high-amplitude electrical power grid line hum.
3. **Independent Component Analysis (ICA)**: Decomposes EEG signals into statistically independent spatial components to isolate and mathematically eliminate ocular (blinking) and cardiac artifact vectors.

---

## 8. Feature Engineering Layer
Features are calculated mathematically to extract diagnostic biomarkers:

```mermaid
graph LR
    subgraph Feature Fusion Engine
        MRI_Features[MRI: GLCM Textures, Gray Matter Volumes] --> Fusion[Multimodal Concatenation Mesh]
        EEG_Features[EEG: Delta/Alpha Ratio, Coherence Matrices] --> Fusion
        Clinical_Features[Clinical: MMSE, MoCA, APOE4 Status] --> Fusion
        Fusion --> Feature_Vector[Comprehensive Patient Vector]
    end
```

### Clinically Meaningful Feature Sets:
- **Anatomical Textures (MRI)**: Gray Level Co-occurrence Matrix (GLCM) features like contrast, entropy, and homogeneity to index microstructural tissue degeneration or localized neoplastic infiltration.
- **Power Spectral Densities (EEG)**: Absolute and relative power of Delta ($0.5-4\text{ Hz}$), Theta ($4-8\text{ Hz}$), Alpha ($8-12\text{ Hz}$), and Beta ($12-30\text{ Hz}$) bands. The **Alpha/Theta ratio** is used as a biomarker for cognitive load and fatigue, while sudden **Delta-band synchronization** is used to flag epileptic ictal patterns.
- **Electrophysiological Coherence**: Multi-channel phase coherence matrix representing synchronized communication between frontal ($F3, F4$) and parietal ($P3, P4$) electrode zones.

---

## 9. AI Model Development Layer

The AI core is structured into three independent, specialized analytical services:

### 9.1 NeuroVision MRI Segmentation & Classification
- **Primary Algorithm**: SegResNet3D / 3D-U-Net for volumetric lesion segmentation, paired with a ResNet-101 backbone for multi-class classification.
- **Baseline Model**: 2D VGG-16 slice classifier using transfer learning on ImageNet.
- **Clinical Evaluation Metrics**: Dice Similarity Coefficient (target $\geq 0.88$ for volumetric tumor segmentation), Pixel Accuracy, and F1-Score for tissue classification.
- **Failure Modes**: Misclassification of stroke lesions as neoplastic tissue due to similar contrast enhancement profiles in acute phases.

### 9.2 NeuroSignal Electrophysiology Analysis
- **Primary Algorithm**: Temporal Transformer Network with multi-head self-attention to capture long-range temporal dependencies and spike paroxysms in EEG streams.
- **Baseline Model**: Long Short-Term Memory (LSTM) recurrent network.
- **Clinical Evaluation Metrics**: Sensitivity for seizure spike detection (target $\geq 94\%$), Specificity, and False Positive Rate (FPR) per 24 hours.
- **Failure Modes**: Muscle contraction artifact (clenching teeth) masquerading as high-frequency seizure-like beta/gamma bursts.

### 9.3 NeuroPredict Neurodegenerative Risk Engine
- **Primary Algorithm**: Cox Proportional Hazards Model with elastic net regularization, paired with a DeepSurv neural network for non-linear survival curve modeling.
- **Baseline Model**: Logistic Regression with standard L1/L2 penalties.
- **Clinical Evaluation Metrics**: Harrell's Concordance Index (C-Index, target $\geq 0.85$ for Alzheimer's/Parkinson's multi-year risk prediction).
- **Failure Modes**: Over-estimating degenerative progression rates in patients with low baseline cognitive scores due to acute delirium or medication reactions rather than chronic neurodegeneration.

---

## 10. Experiment Tracking & 11. Model Registry
Reproducibility is enforced by tracking the lifecycle of every model:

```mermaid
graph LR
    subgraph MLOps Lifecycle Pipeline
        Git_Commit[Code Version Control] --> Training_Run[MLflow Run Tracking]
        Training_Run --> Log_Metrics[Log Weights, Loss, Dataset Hash]
        Log_Metrics --> Approval_Gates{Accuracy & Safety Gates}
        Approval_Gates -->|Pass| Model_Registry[Secure Model Registry]
        Approval_Gates -->|Fail| Retrain[Trigger Pipeline Diagnostics]
        Model_Registry -->|Triton Deployment| Live_Inference[Production Serving]
    end
```

### MLOps Governance Rules:
- **Dataset Hashing**: Every training dataset is version-controlled using data-version-control (DVC) and logged via an SHA-256 hash.
- **Registry Promotion Gate**: A model is only eligible for "Staging" and "Production" tags if its validation score exceeds the active production benchmark, passes a dataset bias-assessment check, and generates compliant explainability maps.

---

## 12. AI Inference Layer
The Inference Layer executes model code, generating predictions, confidence bands, and visual saliency masks:

```mermaid
sequenceDiagram
    autonumber
    actor Clinician as Clinician Dashboard
    participant Gateway as Express Gateway
    participant Triton as Triton Model Serving (GPU)
    participant Gemini as Google Gemini API
    
    Clinician->+Gateway: POST /api/inference/mri (Patient ID)
    Gateway->+Triton: Run Forward Pass (3D-U-Net weights)
    Triton-->>-Gateway: Return Class Probability & Saliency Matrix (Grad-CAM)
    Gateway->+Gemini: Orchestrate CDS Prompt (Incorporate raw metrics & results)
    Gemini-->>-Gateway: Return Structured Clinical CDS Text
    Gateway-->>-Clinician: Display segmented image, Saliency Overlay, and AI explanation
```

---

## 13. Explainable AI (XAI) Layer
Explainability is integrated directly into the core output of all models, tailored to the data modality:

```mermaid
graph TD
    subgraph Explainable AI Engine (XAI)
        Modality{Target Modality}
        Modality -->|Imaging MRI| Grad_CAM[Grad-CAM Feature Activation Saliency]
        Modality -->|Electrophysiology EEG| FFT_Power[FFT Frequency Spectrum & Phase Coherence Map]
        Modality -->|Structured Clinical| SHAP[SHAP / LIME Feature Attribution Coordinates]
    end
```

- **Grad-CAM (Gradient-weighted Class Activation Mapping)**: Calculates gradients of the final target classification score with respect to the feature maps of the final convolutional layer. This creates heatmaps highlighting the exact spatial regions (e.g., temporal lobes or pituitary sellar regions) that drove the classification.
- **SHAP (SHapley Additive exPlanations)**: Allocates game-theoretic credit to individual clinical indicators (such as MMSE, patient age, or genetic markers). This shows whether a biomarker pushed the dementia risk assessment score upward or downward relative to the population baseline.

---

## 14. Clinical Decision Support Layer
To ensure safety and academic rigor, NeuroVerse AI structures all automated outputs under a **Clinical Decision Support (CDS) review workflow**:

```mermaid
graph TD
    subgraph CDS Review Flow
        AI_Output[Raw AI Classifications & Confidence Bands] --> Checklist[Auto-Compile Quality Checklist]
        Checklist --> Evidence[Auto-Query PubMed Reference Citations]
        Evidence --> Dashboard[Clinical Review Screen - Display Findings & Citations]
        Dashboard --> Sign_Off{Clinician Verification Checkpoint}
        Sign_Off -->|Approve| Report[Generate Formal Diagnostic Report]
        Sign_Off -->|Reject/Amend| Log_Error[Log Amendment & Route to System Diagnostic Log]
    end
```

---

## 15. Reporting Layer
Completed reports are generated dynamically by combining active patient parameters with model outputs and querying the high-performance Gemini 3.5 API. 

### Report Structure Checklist:
1. **Platform Header**: Official clinical decision support registry identification stamps.
2. **Demographics**: Synchronized registry age, gender, and current clinical observations.
3. **Anatomical Findings (MRI)**: Automated classifications (e.g., Glioma, Meningioma, Pituitary Adenoma, or Normal), volume calculations, and spatial coordinates.
4. **Electrophysiological Analytics (EEG)**: Average Delta/Alpha/Theta/Beta bands distribution and spike detection warnings.
5. **Neurodegenerative Risk Curve**: Calculated risk indices, Parkinson's/Alzheimer's stage estimations, and 5-year progression coordinates.
6. **Academic Context**: Hypothetical or direct peer-reviewed references to ground the findings in academic literature.

---

## 16. Monitoring & Continuous Improvement
The platform maintains strict surveillance of live models to detect drift and protect patient safety:

```mermaid
graph TD
    subgraph Model Observability & Feedback
        Inference[Active Production Inference] --> Data_Drift{Data Drift Analyzer}
        Inference --> User_Feedback{Clinical User Feedback Loop}
        
        Data_Drift -->|Features Shifting - e.g. new scanner| Retrain[Trigger Pipeline Retraining Run]
        User_Feedback -->|Clinician Overrides & Approvals| Retrain
        
        Retrain --> Evaluate[Evaluate Metrics vs Benchmark]
    end
```

- **Data Drift Monitoring**: Calculates the Kolmogorov-Smirnov statistical test over incoming feature distributions to detect if incoming scan profiles differ significantly from the training dataset baseline (e.g., due to different hospital MRI scanner models or hardware calibration drifts).

---

## 17. Responsible AI & Ethics
NeuroVerse AI enforces strict medical AI ethics policies:
- **Demographic Parity Auditing**: Training runs are audited to ensure consistent classification sensitivity and specificity across genders and age brackets, mitigating algorithmic bias.
- **Audit Logging**: Every single user click, prediction execution, prompt query, and clinical override is written to a tamper-proof PostgreSQL audit table.
- **Explicit Constraints**: No automated drug prescription or autonomous surgical recommendations are allowed. The system acts solely as an analytical decision-support assistant.

---

## 18. Future Medical AI Roadmap
- **Multimodal Foundation Transformers**: Training unified multi-modal transformers that process 3D brain images and sequential EEG waves inside a single, synchronized neural attention block.
- **Federated Learning Support**: Enabling collaborative model training across multiple research universities and medical institutions without centralizing private clinical datasets, maintaining strict local HIPAA boundaries.
- **Brain Digital Twins**: Building detailed 3D multi-sequence computational simulations of cerebral blood flow and neurological atrophy progression mapped in real-time to active patient sensors.
- **Hospital Interoperability (HL7/FHIR)**: Integrating direct PACS and Electronic Health Record databases using standards-compliant HL7/FHIR APIs to enable direct, automated ingestion during standard clinical workflows.
