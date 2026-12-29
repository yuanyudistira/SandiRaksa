"""
Ephemeral protected token mapping store.

Provides in-process encrypted storage for token-to-value mappings
with AES-256-GCM and HMAC-based deterministic token IDs.
"""

from __future__ import annotations

import secrets
from dataclasses import dataclass, field
from typing import TYPE_CHECKING

from sandiraksa.security.crypto import (
    CryptoEngine,
    DecryptionError,
    compute_hmac,
)

if TYPE_CHECKING:
    from uuid import UUID

# Error codes for protected store operations
ERROR_MAPPING_CAPACITY_EXCEEDED = "mapping_capacity_exceeded"
ERROR_TOKEN_NOT_FOUND = "token_not_found"
ERROR_DECRYPTION_FAILED = "decryption_failed"

# Default maximum mappings per scope
DEFAULT_MAX_MAPPINGS = 10_000

# Key size for HMAC-based token ID generation (32 bytes = 256 bits)
SCOPE_KEY_SIZE = 32


@dataclass
class StoredMapping:
    """Internal storage for an encrypted mapping."""

    token_id: str  # 32 hex chars (128-bit entropy)
    entity_type: str
    encrypted_value: bytes  # AES-256-GCM encrypted original value


@dataclass
class EphemeralMappingStore:
    """
    In-process encrypted token mapping store.

    Features:
    - Ephemeral scope key (256 bits, generated per store)
    - AES-256-GCM encryption with AAD = scope_id|token|entity_type
    - HMAC-based deterministic token IDs (128-bit entropy)
    - Bounded capacity to prevent memory exhaustion
    - Same value + entity_type produces same token within scope

    Security invariants:
    - Original values never stored in plaintext
    - Token IDs are deterministic within scope but unpredictable across scopes
    - AAD binding prevents token reuse across different contexts
    """

    scope_id: str
    max_mappings: int = DEFAULT_MAX_MAPPINGS
    _scope_key: bytes = field(default_factory=lambda: secrets.token_bytes(SCOPE_KEY_SIZE))
    _mappings: dict[str, StoredMapping] = field(default_factory=dict)
    _crypto: CryptoEngine | None = field(default=None, repr=False)

    def __post_init__(self) -> None:
        """Initialize crypto engine with scope key."""
        if self._crypto is None:
            object.__setattr__(self, "_crypto", CryptoEngine(self._scope_key))

    @classmethod
    def create(cls, scope_id: str | UUID, max_mappings: int = DEFAULT_MAX_MAPPINGS) -> EphemeralMappingStore:
        """
        Create a new ephemeral mapping store for a scope.

        Args:
            scope_id: Unique scope identifier (UUID or string).
            max_mappings: Maximum number of mappings allowed.

        Returns:
            New EphemeralMappingStore instance.
        """
        return cls(
            scope_id=str(scope_id),
            max_mappings=max_mappings,
        )

    def _compute_token_id(self, entity_type: str, normalized_value: str) -> str:
        """
        Compute deterministic token ID using HMAC.

        Uses HMAC-SHA256 with scope key over entity_type|normalized_value.
        Takes first 16 bytes (128 bits) for 32 hex character ID.

        Args:
            entity_type: Entity type (e.g., "EMAIL_ADDRESS").
            normalized_value: Normalized original value.

        Returns:
            32-character hex token ID.
        """
        # Combine entity_type and value with separator
        data = f"{entity_type}|{normalized_value}".encode("utf-8")
        hmac_digest = compute_hmac(self._scope_key, data)
        # Take first 16 bytes (128 bits) = 32 hex chars
        return hmac_digest[:16].hex()

    def _build_aad(self, token_id: str, entity_type: str) -> bytes:
        """
        Build Additional Authenticated Data for encryption.

        AAD = scope_id|token_id|entity_type

        Args:
            token_id: The token identifier.
            entity_type: Entity type.

        Returns:
            AAD bytes for authenticated encryption.
        """
        return f"{self.scope_id}|{token_id}|{entity_type}".encode("utf-8")

    def store_or_get(
        self,
        entity_type: str,
        original_value: str,
    ) -> tuple[str, bool]:
        """
        Store a value and return its token ID, or return existing token ID.

        If the same entity_type + original_value was stored before, returns
        the existing token ID without storing again.

        Args:
            entity_type: Entity type (e.g., "EMAIL_ADDRESS").
            original_value: Original sensitive value to protect.

        Returns:
            Tuple of (token_id, is_new) where is_new is True if newly stored.

        Raises:
            ValueError: If mapping capacity would be exceeded.
        """
        # Normalize value for consistent lookup
        normalized = original_value.strip()
        token_id = self._compute_token_id(entity_type, normalized)

        # Check if already stored
        if token_id in self._mappings:
            return token_id, False

        # Check capacity
        if len(self._mappings) >= self.max_mappings:
            raise ValueError(ERROR_MAPPING_CAPACITY_EXCEEDED)

        # Encrypt and store
        aad = self._build_aad(token_id, entity_type)
        encrypted = self._crypto.encrypt_to_bytes(
            original_value.encode("utf-8"),
            associated_data=aad,
        )

        self._mappings[token_id] = StoredMapping(
            token_id=token_id,
            entity_type=entity_type,
            encrypted_value=encrypted,
        )

        return token_id, True

    def retrieve(self, token_id: str, entity_type: str) -> str | None:
        """
        Retrieve and decrypt original value for a token.

        Args:
            token_id: Token identifier to look up.
            entity_type: Expected entity type (must match).

        Returns:
            Decrypted original value, or None if not found.

        Raises:
            DecryptionError: If decryption fails (tampered data).
        """
        mapping = self._mappings.get(token_id)
        if mapping is None:
            return None

        # Verify entity type matches
        if mapping.entity_type != entity_type:
            return None

        # Decrypt with AAD verification
        aad = self._build_aad(token_id, entity_type)
        try:
            plaintext = self._crypto.decrypt_from_bytes(
                mapping.encrypted_value,
                associated_data=aad,
            )
            return plaintext.decode("utf-8")
        except DecryptionError:
            raise

    def has_token(self, token_id: str) -> bool:
        """Check if a token exists in the store."""
        return token_id in self._mappings

    def get_entity_type(self, token_id: str) -> str | None:
        """Get the entity type for a stored token."""
        mapping = self._mappings.get(token_id)
        return mapping.entity_type if mapping else None

    @property
    def count(self) -> int:
        """Number of mappings stored."""
        return len(self._mappings)

    def clear(self) -> None:
        """
        Securely clear all mappings.

        Called on scope close to release memory.
        """
        self._mappings.clear()


__all__ = [
    "DEFAULT_MAX_MAPPINGS",
    "ERROR_DECRYPTION_FAILED",
    "ERROR_MAPPING_CAPACITY_EXCEEDED",
    "ERROR_TOKEN_NOT_FOUND",
    "EphemeralMappingStore",
    "StoredMapping",
]
