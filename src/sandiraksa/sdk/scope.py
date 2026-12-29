"""
Privacy scope lifecycle management.

Provides immutable scope objects that bound tokenization sessions with
strict state transition validation.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
from enum import StrEnum
from uuid import UUID, uuid4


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

    def __post_init__(self) -> None:
        """Validate scope fields at construction time."""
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
        now = datetime.now(UTC)
        expires = datetime.fromtimestamp(now.timestamp() + ttl_seconds, tz=UTC)

        return cls(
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

    def is_active(self) -> bool:
        """Check if scope is in active state."""
        return self.status == PrivacyScopeState.ACTIVE

    def is_expired_by_time(self) -> bool:
        """Check if the scope has passed its expiration time."""
        expires = datetime.fromisoformat(self.expires_at)
        now = datetime.now(UTC)
        return now > expires

    def is_usable(self) -> bool:
        """Check if the scope can be used for tokenization/restoration."""
        return self.is_active() and not self.is_expired_by_time()

    def transition_to(self, new_status: PrivacyScopeState) -> PrivacyScope:
        """
        Create a new scope with the given status.

        Args:
            new_status: Target state to transition to.

        Returns:
            New PrivacyScope with updated status.

        Raises:
            InvalidScopeTransitionError: If the transition is not allowed.
        """
        if new_status not in _VALID_TRANSITIONS[self.status]:
            raise InvalidScopeTransitionError(self.status, new_status)

        return PrivacyScope(
            scope_id=self.scope_id,
            principal_id=self.principal_id,
            mission_id=self.mission_id,
            run_id=self.run_id,
            policy_id=self.policy_id,
            policy_version=self.policy_version,
            created_at=self.created_at,
            expires_at=self.expires_at,
            status=new_status,
        )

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
