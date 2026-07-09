# Dataset Versioning & Provenance Platform

## Overview

The NeuroVerse dataset platform now includes a versioning and provenance layer for research datasets. It supports immutable version records, lineage tracking, provenance metadata, file manifests, change history, and comparison endpoints.

## Core capabilities

- Semantic-version dataset versions
- Provenance metadata for source, license, citation, and pipeline history
- Lineage relationships between derived datasets
- Per-version file manifests and checksum metadata
- Automatic change-history recording
- REST endpoints for versions, manifests, lineage, provenance, and comparison

## API highlights

- GET /datasets/{id}/versions
- POST /datasets/{id}/versions
- GET /versions/{version_id}
- GET /versions/{version_id}/manifest
- GET /datasets/{id}/lineage
- GET /datasets/{id}/provenance
- GET /versions/{version_id}/compare/{other_version}
- GET /versions/{version_id}/history
- POST /versions/{version_id}/publish
- POST /versions/{version_id}/archive

## Storage note

The current implementation uses an in-process fallback store when PostgreSQL is unavailable so the local API remains usable for development and tests. Production deployments should point the service at PostgreSQL and optionally MinIO-backed object storage.
