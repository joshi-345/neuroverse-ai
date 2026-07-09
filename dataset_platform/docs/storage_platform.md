# Enterprise Multimodal Research Data Lake & Storage Platform

## Overview

The storage layer provides a foundational object-storage abstraction for NeuroVerse AI. It supports upload, validation, retrieval, metadata capture, and search for multimodal research assets such as MRI, CT, PET, fMRI, EEG, clinical tables, and research documents.

## Storage hierarchy

- raw/: immutable ingested files
- validated/: schema-verified and duplicate-checked assets
- cleaned/: normalized or preprocessed outputs
- processed/: downstream transformed assets
- features/: extracted feature artifacts
- training/: training and evaluation datasets
- models/: model weights and metadata
- inference/: predictions and explanations
- reports/: study reports and summaries
- experiments/: experiment outputs and logs
- metadata/: metadata snapshots and indexes
- lineage/: lineage references
- provenance/: provenance records
- audit/: audit logs
- cache/, backups/, archives/: operational storage

## API

- POST /storage/upload
- POST /storage/objects/{id}/validate
- GET /storage/objects
- GET /storage/objects/{id}/download
- GET /storage/structure
