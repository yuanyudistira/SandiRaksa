"""Encrypted, bounded, mission-local storage."""

import hashlib
import hmac
import json
import secrets
from contextlib import contextmanager
from threading import RLock

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

DEFAULT_MAX_MAPPINGS = 10000
ERROR_MAPPING_CAPACITY_EXCEEDED = "mapping_capacity_exceeded"
ERROR_TOKEN_NOT_FOUND = "token_not_found"  # noqa: S105
ERROR_DECRYPTION_FAILED = "decryption_failed"


class StoredMapping:
    __slots__ = ("encrypted_value", "entity_type", "token_id")

    def __init__(self, token_id, entity_type, encrypted_value):
        self.token_id = token_id
        self.entity_type = entity_type
        self.encrypted_value = encrypted_value

    def __reduce__(self):
        raise TypeError("private record")


class EphemeralMappingStore:
    def __init__(self, scope_id, max_mappings=DEFAULT_MAX_MAPPINGS):
        if type(max_mappings) is not int or not 0 < max_mappings <= DEFAULT_MAX_MAPPINGS:
            raise ValueError("invalid capacity")
        self.scope_id = str(scope_id)
        self.max_mappings = max_mappings
        self._scope_key = secrets.token_bytes(32)
        self._crypto = AESGCM(secrets.token_bytes(32))
        self._mappings = {}
        self._bytes = 0
        self._scope = None
        self._lock = RLock()
        from sandiraksa.sdk.scope import PrivacyScope

        scope = PrivacyScope._resolve(scope_id)
        if scope is not None:
            if scope.is_usable():
                self.bind(scope)
            else:
                self.clear()

    @classmethod
    def create(cls, scope_id, max_mappings=DEFAULT_MAX_MAPPINGS):
        return cls(scope_id, max_mappings)

    def bind(self, scope):
        with scope._lock:
            if (
                self.scope_id != str(scope.scope_id)
                or not scope.is_usable()
                or self._crypto is None
            ):
                raise ValueError("invalid scope_id")
            if self._scope is None and not scope._stores:
                self._scope = scope
                self._lock = scope._lock
                scope._stores.append(self)
            if self._scope is not scope:
                raise ValueError("invalid scope")

    def diagnostics(self):
        return {"mapping_count": self.count}

    def _usable(self):
        return self._crypto is not None and (self._scope is None or self._scope.is_usable())

    @contextmanager
    def transaction(self):
        with self._lock:
            before = self._mappings.copy()
            size = self._bytes
            committed = []
            try:
                yield committed
            finally:
                if not committed and self._usable():
                    self._mappings = before
                    self._bytes = size

    def _compute_token_id(self, entity_type, original_value):
        data = json.dumps([entity_type, original_value], ensure_ascii=False).encode()
        return hmac.new(self._scope_key, data, hashlib.sha256).hexdigest()[:32]

    def _build_aad(self, token_id, entity_type):
        return json.dumps([self.scope_id, token_id, entity_type]).encode()

    def store_or_get(self, entity_type, original_value):
        with self._lock:
            if not self._usable():
                raise ValueError("inactive store")
            raw = original_value.encode()
            if len(raw) > 65536 or len(entity_type.encode()) > 64:
                raise ValueError(ERROR_MAPPING_CAPACITY_EXCEEDED)
            key = self._compute_token_id(entity_type, original_value)
            if key in self._mappings:
                if self.retrieve(key, entity_type) != original_value:
                    raise ValueError("collision")
                return key, False
            aad = self._build_aad(key, entity_type)
            size = len(raw) + len(aad) + 28
            if (
                len(self._mappings) >= min(self.max_mappings, DEFAULT_MAX_MAPPINGS)
                or self._bytes + size > 4194304
            ):
                raise ValueError(ERROR_MAPPING_CAPACITY_EXCEEDED)
            nonce = secrets.token_bytes(12)
            encrypted = nonce + self._crypto.encrypt(nonce, raw, aad)
            self._mappings[key] = StoredMapping(key, entity_type, encrypted)
            self._bytes += size
            return key, True

    def retrieve(self, token_id, entity_type):
        with self._lock:
            if not self._usable() or self.get_entity_type(token_id) != entity_type:
                return None
            blob = self._mappings[token_id].encrypted_value
            return self._crypto.decrypt(
                blob[:12], blob[12:], self._build_aad(token_id, entity_type)
            ).decode()

    def has_token(self, token_id):
        return self.get_entity_type(token_id) is not None

    def get_entity_type(self, token_id):
        with self._lock:
            record = self._mappings.get(token_id)
            return record.entity_type if record and self._usable() else None

    @property
    def count(self):
        with self._lock:
            return len(self._mappings) if self._usable() else 0

    def clear(self):
        with self._lock:
            self._mappings.clear()
            self._crypto = self._scope_key = None
            self._bytes = 0
