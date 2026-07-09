from __future__ import annotations

import hashlib
import uuid
from typing import Any
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from dataset_platform.models.storage import StorageObject


class StorageRepository:
    def __init__(self, session: Session) -> None:
        self.session = session
        self._fallback_objects: list[StorageObject] = []

    def create_object(self, storage_object: StorageObject) -> StorageObject:
        if storage_object.id is None:
            storage_object.id = uuid.uuid4()
        try:
            self.session.add(storage_object)
            self.session.commit()
            self.session.refresh(storage_object)
            return storage_object
        except SQLAlchemyError:
            self._fallback_objects.append(storage_object)
            return storage_object

    def get_object(self, object_id: UUID) -> StorageObject | None:
        try:
            return self.session.get(StorageObject, object_id)
        except SQLAlchemyError:
            return next((item for item in self._fallback_objects if item.id == object_id), None)

    def list_objects(self, modality: str | None = None) -> list[StorageObject]:
        try:
            query = select(StorageObject)
            if modality:
                query = query.where(StorageObject.modality == modality)
            return list(self.session.scalars(query).all())
        except SQLAlchemyError:
            if modality:
                return [item for item in self._fallback_objects if item.modality == modality]
            return list(self._fallback_objects)

    def update_object(self, storage_object: StorageObject) -> StorageObject:
        try:
            self.session.commit()
            self.session.refresh(storage_object)
            return storage_object
        except SQLAlchemyError:
            return storage_object

    @staticmethod
    def sha256_bytes(payload: bytes) -> str:
        return hashlib.sha256(payload).hexdigest()
