"""
Token restoration primitives.

Provides authorized restoration of tokenized text to original values
using encrypted mappings from EphemeralMappingStore.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime
from hashlib import sha256
from typing import TYPE_CHECKING

from cryptography.exceptions import InvalidTag as DecryptionError

from sandiraksa.sdk.reversible import RESERVED, REVERSIBLE_TOKEN_PATTERN
from sandiraksa.sdk.scope import PrivacyScope, PrivacyScopeState

if TYPE_CHECKING:
    from sandiraksa.sdk.protected_store import EphemeralMappingStore

# Error codes for restoration operations
ERROR_SCOPE_INVALID = "scope_invalid"
ERROR_SCOPE_EXPIRED = "scope_expired"
ERROR_SCOPE_CLOSED = "scope_closed"
ERROR_SCOPE_REVOKED = "scope_revoked"
ERROR_TOKEN_NOT_FOUND = "token_not_found"  # noqa: S105
ERROR_TOKEN_MALFORMED = "token_malformed"  # noqa: S105
ERROR_DECRYPTION_FAILED = "decryption_failed"


class _PrivateString(str):
    def __repr__(self):
        return "<private>"

    def __reduce_ex__(self, protocol):
        raise TypeError("private data")


@dataclass(frozen=True)
class RestorationEvidence:
    """Evidence of successful restoration."""

    scope_id: str
    tokens_restored: int
    restored_at: str
    payload_sha256: str = field(repr=False)

    @classmethod
    def create(
        cls,
        scope_id: str,
        tokens_restored: int,
        restored_text: str,
    ) -> RestorationEvidence:
        """Create evidence with current timestamp."""
        return cls(
            scope_id=scope_id,
            tokens_restored=tokens_restored,
            restored_at=datetime.now(UTC).isoformat(),
            payload_sha256=_PrivateString(sha256(restored_text.encode("utf-8")).hexdigest()),
        )


@dataclass(frozen=True)
class RestorationResult:
    """
    Successful restoration result.

    Contains the restored text with tokens replaced by original values.
    """

    restored_text: str = field(repr=False)
    tokens_restored: int
    scope_id: str
    evidence: RestorationEvidence

    def __post_init__(self):
        object.__setattr__(self, "restored_text", _PrivateString(self.restored_text))

    def diagnostics(self):
        return {"tokens_restored": self.tokens_restored}


@dataclass(frozen=True)
class RestorationDenied:
    """
    Denied restoration result.

    Returned when restoration cannot proceed due to scope issues
    or token problems. Contains only safe error codes.
    """

    reason_code: str
    scope_id: str | None = None
    token_id: str | None = field(default=None, repr=False)  # Only for token-specific errors


def restore(
    tokenized_text: str,
    scope: PrivacyScope,
    store: EphemeralMappingStore,
) -> RestorationResult | RestorationDenied:
    """
    Restore tokenized text to original values.

    Parses tokens from text, looks up encrypted values in store,
    decrypts and replaces tokens with original values.

    Fail-closed: returns RestorationDenied on:
    - Scope not active/expired/revoked/closed
    - Scope mismatch with store
    - Token not found in store
    - Token malformed
    - Decryption failure (tampered data)

    Args:
        tokenized_text: Text containing [[SR_TYPE_ID]] tokens.
        scope: Privacy scope (must be usable).
        store: Ephemeral mapping store with token mappings.

    Returns:
        RestorationResult with restored_text on success,
        RestorationDenied with reason_code on failure.
    """
    try:
        with scope._lock:
            return _restore(tokenized_text, scope, store)
    except Exception:
        return RestorationDenied(ERROR_DECRYPTION_FAILED)


def _restore(tokenized_text, scope, store):
    scope.is_usable()
    scope_id = str(scope.scope_id)

    # 1. Check scope is usable
    if scope.is_expired_by_time():
        return RestorationDenied(
            reason_code=ERROR_SCOPE_EXPIRED,
            scope_id=scope_id,
        )

    if scope.status == PrivacyScopeState.EXPIRED:
        return RestorationDenied(
            reason_code=ERROR_SCOPE_EXPIRED,
            scope_id=scope_id,
        )

    if scope.status == PrivacyScopeState.REVOKED:
        return RestorationDenied(
            reason_code=ERROR_SCOPE_REVOKED,
            scope_id=scope_id,
        )

    if scope.status == PrivacyScopeState.CLOSED:
        return RestorationDenied(
            reason_code=ERROR_SCOPE_CLOSED,
            scope_id=scope_id,
        )

    if not scope.is_active():
        return RestorationDenied(
            reason_code=ERROR_SCOPE_INVALID,
            scope_id=scope_id,
        )

    # 2. Verify store matches scope
    if store.scope_id != scope_id:
        return RestorationDenied(
            reason_code=ERROR_SCOPE_INVALID,
            scope_id=scope_id,
        )

    try:
        store.bind(scope)
    except ValueError:
        return RestorationDenied(ERROR_SCOPE_INVALID, scope_id)
    if len(tokenized_text.encode()) > 2097152 or RESERVED.search(
        REVERSIBLE_TOKEN_PATTERN.sub("", tokenized_text)
    ):
        return RestorationDenied(ERROR_TOKEN_MALFORMED, scope_id)
    size = len(tokenized_text.encode())
    # 3. Find all tokens in text
    tokens = list(REVERSIBLE_TOKEN_PATTERN.finditer(tokenized_text))

    if not tokens:
        # No tokens to restore - return as-is
        evidence = RestorationEvidence.create(
            scope_id=scope_id,
            tokens_restored=0,
            restored_text=tokenized_text,
        )
        return RestorationResult(
            restored_text=tokenized_text,
            tokens_restored=0,
            scope_id=scope_id,
            evidence=evidence,
        )

    # 4. Collect replacements (process in order, track positions)
    replacements: list[tuple[int, int, str]] = []

    for match in tokens:
        entity_type = match.group("type")
        token_id = match.group("id")

        # Validate token format
        if not entity_type or not token_id:
            return RestorationDenied(
                reason_code=ERROR_TOKEN_MALFORMED,
                scope_id=scope_id,
                token_id=token_id if token_id else None,
            )

        if len(token_id) != 32:  # Must be 32 hex chars (128-bit)
            return RestorationDenied(
                reason_code=ERROR_TOKEN_MALFORMED,
                scope_id=scope_id,
                token_id=token_id,
            )

        # Validate hex format
        try:
            int(token_id, 16)
        except ValueError:
            return RestorationDenied(
                reason_code=ERROR_TOKEN_MALFORMED,
                scope_id=scope_id,
                token_id=token_id,
            )

        # Look up in store
        if not store.has_token(token_id):
            return RestorationDenied(
                reason_code=ERROR_TOKEN_NOT_FOUND,
                scope_id=scope_id,
                token_id=token_id,
            )

        # Verify entity type matches
        stored_type = store.get_entity_type(token_id)
        if stored_type != entity_type:
            return RestorationDenied(
                reason_code=ERROR_TOKEN_NOT_FOUND,
                scope_id=scope_id,
                token_id=token_id,
            )

        # Decrypt
        try:
            original_value = store.retrieve(token_id, entity_type)
            if original_value is None:
                return RestorationDenied(
                    reason_code=ERROR_TOKEN_NOT_FOUND,
                    scope_id=scope_id,
                    token_id=token_id,
                )
        except DecryptionError:
            return RestorationDenied(
                reason_code=ERROR_DECRYPTION_FAILED,
                scope_id=scope_id,
                token_id=token_id,
            )

        size += len(original_value.encode()) - len(match[0])
        if size > 2097152:
            return RestorationDenied("output_oversized", scope_id)
        replacements.append((match.start(), match.end(), original_value))

    parts = []
    pos = 0
    for start, end, value in replacements:
        parts.extend([tokenized_text[pos:start], value])
        pos = end
    restored = "".join([*parts, tokenized_text[pos:]])
    if not scope.is_usable():
        return RestorationDenied(ERROR_SCOPE_INVALID, scope_id)
    # 6. Create evidence
    evidence = RestorationEvidence.create(
        scope_id=scope_id,
        tokens_restored=len(replacements),
        restored_text=restored,
    )

    return RestorationResult(
        restored_text=restored,
        tokens_restored=len(replacements),
        scope_id=scope_id,
        evidence=evidence,
    )


__all__ = [
    "ERROR_DECRYPTION_FAILED",
    "ERROR_SCOPE_CLOSED",
    "ERROR_SCOPE_EXPIRED",
    "ERROR_SCOPE_INVALID",
    "ERROR_SCOPE_REVOKED",
    "ERROR_TOKEN_MALFORMED",
    "ERROR_TOKEN_NOT_FOUND",
    "RestorationDenied",
    "RestorationEvidence",
    "RestorationResult",
    "restore",
]
