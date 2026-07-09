# NEUROVERSE AI — SYSTEM ARCHITECTURE SPECIFICATION
**Version:** 2.0.0  
**Classification:** Technical Blueprint  

---

## 1. High-Level Architectural Vision
NeuroVerse AI is designed around the principles of **Clean Architecture** and **Domain-Driven Design (DDD)**. The platform is structured as a modular, API-first full-stack application.

```mermaid
graph TD
    %% Clients
    Browser[Web Browser / React SPA] -->|HTTPS / WSS| APIGateway[Express API Gateway]
    
    %% Gateway to Internal Services
    subgraph Microservices Workspace
        APIGateway -->|gRPC / REST| NeuroVision[NeuroVision MRI Service]
        APIGateway -->|gRPC / REST| NeuroSignal[NeuroSignal EEG Wave Service]
        APIGateway -->|gRPC / REST| NeuroPredict[NeuroPredict Risk Prognosis]
        APIGateway -->|gRPC / REST| NeuroResearch[NeuroResearch GenAI Workspace]
    end

    %% Storage & Caching Layers
    NeuroVision -->|S3 API| ObjectStorage[(Cloud Object Storage - DICOM Files)]
    NeuroSignal -->|TimeSeries Query| TimescaleDB[(TimescaleDB - Raw EEG Signal)]
    NeuroPredict -->|SQL Query| PostgreSQL[(PostgreSQL - Metadata & Risks)]
    NeuroResearch -->|Read/Write| Redis[(Redis Caching Layer)]
    
    %% AI Inference Orchestrators
    NeuroVision -->|RPC| Triton[Triton Model Server - GPU Nodes]
    NeuroResearch -->|HTTPS| GeminiAPI[Google Gemini 3.5 API Server]
```

---

## 2. Microservice Architecture Boundaries
To ensure elastic scalability and horizontal separation of concerns, the core system domain is split into five bounded contexts:

### 2.1 NeuroVision MRI Service
* **Responsibilities**: DICOM/NIfTI medical image parsing, automated multi-class brain tumor classification, 3D/2D contour segmentations, and explainable AI saliency map calculations.
* **Internal Engine**: Built on PyTorch and the MONAI framework. Uses a pre-trained ResNet3D / SegResNet backbone deployed on GPU nodes.
* **Outputs**: Class probabilities, tumor location tags, coordinate-based segmentation contours, and 3D bounding boxes.

### 2.2 NeuroSignal EEG Wave Service
* **Responsibilities**: High-speed, real-time multi-channel electrophysiological telemetry rendering, digital filtering, and Fourier Fast Transform (FFT) spectral band decomposition.
* **Internal Engine**: Built with MNE-Python and NumPy. Employs a spatial bandpass filter (0.5 - 70Hz Butterworth) and Welch's method for Power Spectral Density (PSD).
* **Outputs**: Filtered microvolt stream values, alpha/beta/theta/delta ratio values, and epileptic ictal paroxysm alerts.

### 2.3 NeuroPredict Risk Prognosis Service
* **Responsibilities**: Longitudinal modeling of neurodegenerative markers for late-onset Alzheimer's and Parkinson's disease.
* **Internal Engine**: Implements Cox Proportional Hazard survival regressions and multivariate regression estimators trained on longitudinal patient cohort datasets.
* **Inputs**: Demographic indicators, cognitive test records (MMSE, MoCA), genetic modifiers (APOE e4), motor metrics (hand tremor frequencies, gait speeds), and volumetric brain index.
* **Outputs**: Multi-year progression hazard functions, stage estimations, and cumulative risk curves.

### 2.4 NeuroResearch GenAI Workspace
* **Responsibilities**: Contextual AI chatbot coordination, clinical consultation narrative summarization, and academic research citation fetching.
* **Internal Engine**: Express.js server interfacing with the `@google/genai` TypeScript SDK. Configured with a low temperature (0.3) for clinical reporting and high temperature (0.7) for researcher dialogue.
* **Outputs**: Markdown clinical summaries, downloadable consultation briefs, and interactive chat replies.

---

## 3. Sequence Diagram — Multi-Modal Clinical Report Compilation
This sequence diagram documents the clinical consultation workflow, from raw client parameters through the Express API gateway to the model generation layer.

```mermaid
sequenceDiagram
    autonumber
    actor Clinician as Web UI/Clinician
    participant Gateway as Express Server / API Gateway
    participant Predict as NeuroPredict Service
    participant Gemini as Gemini AI Orchestration
    
    Clinician->+Gateway: POST /api/generate-report (payload: active patient/sensor metrics)
    Note over Gateway: Payload includes MRI coordinates, EEG spectral, MMSE index, and stress loads
    Gateway->+Predict: Query Longitudinal Survival Model (Patient Bio-markers)
    Predict---Gateway: Return 5-Year Risk Curves & Disease stage predictions
    Gateway->+Gemini: Request GenerateContent (Model: gemini-3.5-flash)
    Note over Gemini: Ingests clinical prompt with exact anatomical, electrophysiological, and progression contexts
    Gemini---Gateway: Return Markdown Clinical Decision Support Report
    Gateway-->>-Clinician: Stream completed report to UI with download metadata
```

---

## 4. Key Performance Indicators (KPIs) & Target Latency
| Metric ID | Description | Targeted Benchmark | Achievement Strategy |
| :--- | :--- | :--- | :--- |
| **KPI-01** | API Gateway REST routing latency | `< 15 ms` | Express.js async middleware + keep-alive HTTP sockets |
| **KPI-02** | MRI Tumor AI Segmentation (3D Saliency) | `< 2.5 seconds` | ONNX Runtime + TensorRT optimizations on NVIDIA Tensor Core GPUs |
| **KPI-03** | EEG Web Waveform Sweep Rendering | `60 FPS` | Client-side HTML5 Canvas double-buffered frame loops |
| **KPI-04** | Clinical Report Generation (Gemini 3.5) | `< 8 seconds` | Server-side streamed text buffers using the Google GenAI SDK |
| **KPI-05** | Cache hit rate for static reports | `> 85%` | Redis caching keyed by patient ID and simulation state hash |
