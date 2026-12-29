"""
Privacy scope lifecycle management.

Provides host-owned scope objects that bound tokenization sessions with
strict state transition validation.
"""

from __future__ import annotations

import math
import time
from dataclasses import dataclass, field
from datetime import UTC, datetime
from enum import StrEnum
from threading import RLock
from uuid import UUID, uuid4
from weakref import WeakValueDictionary

_scopes = WeakValueDictionary()
_registry_lock = RLock()


class PrivacyScopeState(StrEnum):
    """Lifecycle states for a privacy scope."""

    ACTIVE = "active"
    EXPIRED = "expired"
    REVOKED = "revoked"
    CLOSED = "closed"


# Valid state transitions - only these are allowed
_VALID_TRANSITIONS: dict[PrivacyScopeState, frozenset[PrivacyScopeState]] = {
    PrivacyScopeState.ACTIVE: frozenset(
        {PrivacyScopeState.EXPIRED, PrivacyScopeState.REVOKED, PrivacyScopeState.CLOSED}
    ),
    PrivacyScopeState.EXPIRED: frozenset(),  # Terminal
    PrivacyScopeState.REVOKED: frozenset(),  # Terminal
    PrivacyScopeState.CLOSED: frozenset(),  # Terminal
}


class InvalidScopeTransitionError(ValueError):
    """Raised when an invalid scope state transition is attempted."""

    def __init__(self, from_state: PrivacyScopeState, to_state: PrivacyScopeState) -> None:
        self.from_state = from_state
        self.to_state = to_state
        super().__init__(f"Invalid scope transition: {from_state.value} -> {to_state.value}")


@dataclass(frozen=True)
class PrivacyScope:
    """
    Immutable privacy scope that bounds a tokenization session.

    A scope is bound to a principal, mission, and run, with an expiration
    time. State transitions follow a strict lifecycle:
    - ACTIVE: Normal operation, tokenization allowed
    - EXPIRED: Time-based expiration, no new operations
    - REVOKED: Administratively revoked, no operations
    - CLOSED: Cleanly closed by host, no operations

    Attributes:
        scope_id: Unique identifier for this scope.
        principal_id: Host-assigned principal identity.
        mission_id: Parent mission identifier.
        run_id: Unique run identifier.
        policy_id: Privacy policy identity.
        policy_version: Privacy policy version.
        created_at: ISO 8601 timestamp of scope creation.
        expires_at: ISO 8601 timestamp when scope expires.
        status: Current lifecycle state.
    """

    scope_id: UUID
    principal_id: str
    mission_id: str
    run_id: str
    policy_id: str
    policy_version: str
    created_at: str
    expires_at: str
    status: PrivacyScopeState
    _lock: object = field(default_factory=RLock, init=False, repr=False, compare=False)
    _stores: list = field(default_factory=list, init=False, repr=False, compare=False)
    _deadline: float = field(init=False, repr=False, compare=False)

    def __post_init__(self) -> None:
        """Validate scope fields at construction time."""
        remaining = (datetime.fromisoformat(self.expires_at) - datetime.now(UTC)).total_seconds()
        if remaining > 86400:
            raise ValueError("invalid TTL")
        object.__setattr__(self, "_deadline", time.monotonic() + remaining)
        if not self.principal_id:
            raise ValueError("principal_id cannot be empty")
        if not self.mission_id:
            raise ValueError("mission_id cannot be empty")
        if not self.run_id:
            raise ValueError("run_id cannot be empty")
        if not self.policy_id:
            raise ValueError("policy_id cannot be empty")
        if not self.policy_version:
            raise ValueError("policy_version cannot be empty")

    @staticmethod
    def _resolve(scope_id):
        with _registry_lock:
            return _scopes.get(str(scope_id))

    @classmethod
    def create(
        cls,
        principal_id: str,
        mission_id: str,
        run_id: str,
        policy_id: str,
        policy_version: str,
        ttl_seconds: float = 3600.0,
    ) -> PrivacyScope:
        """
        Create a new active privacy scope.

        Args:
            principal_id: Host-assigned principal identity.
            mission_id: Parent mission identifier.
            run_id: Unique run identifier.
            policy_id: Privacy policy identity.
            policy_version: Privacy policy version.
            ttl_seconds: Time-to-live in seconds (default 1 hour).

        Returns:
            New PrivacyScope in ACTIVE state.
        """
        if not math.isfinite(ttl_seconds) or not 0 < ttl_seconds <= 86400:
            raise ValueError("invalid TTL")
        now = datetime.now(UTC)
        expires = datetime.fromtimestamp(now.timestamp() + ttl_seconds, tz=UTC)

        scope = cls(
            scope_id=uuid4(),
            principal_id=principal_id,
            mission_id=mission_id,
            run_id=run_id,
            policy_id=policy_id,
            policy_version=policy_version,
            created_at=now.isoformat(),
            expires_at=expires.isoformat(),
            status=PrivacyScopeState.ACTIVE,
        )

        with _registry_lock:
            _scopes[str(scope.scope_id)] = scope
        return scope

    def is_active(self) -> bool:
        """Check if scope is in active state."""
        return self.status == PrivacyScopeState.ACTIVE

    def is_expired_by_time(self) -> bool:
        """Check if the scope has passed its expiration time."""
        return time.monotonic() >= self._deadline or datetime.now(UTC) >= datetime.fromisoformat(
            self.expires_at
        )

    def is_usable(self):
        with self._lock:
            if self.is_active() and self.is_expired_by_time():
                self.expire()
            return self.is_active()

    def transition_to(self, new_status: PrivacyScopeState) -> PrivacyScope:
        with self._lock:
            if new_status not in _VALID_TRANSITIONS[self.status]:
                raise InvalidScopeTransitionError(self.status, new_status)
            object.__setattr__(self, "status", new_status)
            for store in self._stores:
                store.clear()
            self._stores.clear()
            return self

    def close(self) -> PrivacyScope:
        """Transition to CLOSED state."""
        return self.transition_to(PrivacyScopeState.CLOSED)

    def revoke(self) -> PrivacyScope:
        """Transition to REVOKED state."""
        return self.transition_to(PrivacyScopeState.REVOKED)

    def expire(self) -> PrivacyScope:
        """Transition to EXPIRED state."""
        return self.transition_to(PrivacyScopeState.EXPIRED)


__all__ = [
    "InvalidScopeTransitionError",
    "PrivacyScope",
    "PrivacyScopeState",
]
