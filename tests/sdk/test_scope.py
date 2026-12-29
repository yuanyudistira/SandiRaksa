"""
Unit tests for PrivacyScope state transitions and lifecycle.

Tests:
- State transition validation
- Expiry detection
- Invalid transition rejection
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest

from sandiraksa.sdk.scope import (
    InvalidScopeTransitionError,
    PrivacyScope,
    PrivacyScopeState,
)


class TestPrivacyScopeCreation:
    """Test PrivacyScope creation and validation."""

    def test_create_active_scope(self):
        """Created scope is in ACTIVE state."""
        scope = PrivacyScope.create(
            principal_id="principal_1",
            mission_id="mission_1",
            run_id="run_1",
            policy_id="policy_1",
            policy_version="1.0.0",
        )

        assert scope.status == PrivacyScopeState.ACTIVE
        assert scope.is_active()
        assert scope.is_usable()
        assert scope.principal_id == "principal_1"
        assert scope.mission_id == "mission_1"
        assert scope.run_id == "run_1"
        assert scope.policy_id == "policy_1"
        assert scope.policy_version == "1.0.0"
        assert scope.scope_id is not None

    def test_create_with_custom_ttl(self):
        """Scope expiration respects custom TTL."""
        scope = PrivacyScope.create(
            principal_id="p1",
            mission_id="m1",
            run_id="r1",
            policy_id="pol1",
            policy_version="1.0.0",
            ttl_seconds=60.0,  # 1 minute
        )

        created = datetime.fromisoformat(scope.created_at)
        expires = datetime.fromisoformat(scope.expires_at)
        delta = (expires - created).total_seconds()

        assert 59.0 <= delta <= 61.0  # Allow small timing variance

    def test_scope_is_frozen(self):
        """PrivacyScope is immutable."""
        scope = PrivacyScope.create(
            principal_id="p1",
            mission_id="m1",
            run_id="r1",
            policy_id="pol1",
            policy_version="1.0.0",
        )

        with pytest.raises(AttributeError):
            scope.status = PrivacyScopeState.CLOSED

    def test_empty_principal_rejected(self):
        """Empty principal_id raises ValueError."""
        with pytest.raises(ValueError, match="principal_id cannot be empty"):
            PrivacyScope(
                scope_id=uuid4(),
                principal_id="",
                mission_id="m1",
                run_id="r1",
                policy_id="pol1",
                policy_version="1.0.0",
                created_at=datetime.now(UTC).isoformat(),
                expires_at=datetime.now(UTC).isoformat(),
                status=PrivacyScopeState.ACTIVE,
            )

    def test_empty_mission_rejected(self):
        """Empty mission_id raises ValueError."""
        with pytest.raises(ValueError, match="mission_id cannot be empty"):
            PrivacyScope(
                scope_id=uuid4(),
                principal_id="p1",
                mission_id="",
                run_id="r1",
                policy_id="pol1",
                policy_version="1.0.0",
                created_at=datetime.now(UTC).isoformat(),
                expires_at=datetime.now(UTC).isoformat(),
                status=PrivacyScopeState.ACTIVE,
            )


class TestPrivacyScopeExpiry:
    """Test time-based expiration detection."""

    def test_expired_by_time_returns_true_when_past_expiration(self):
        """is_expired_by_time returns True for expired scope."""
        past = datetime.now(UTC) - timedelta(hours=1)
        scope = PrivacyScope(
            scope_id=uuid4(),
            principal_id="p1",
            mission_id="m1",
            run_id="r1",
            policy_id="pol1",
            policy_version="1.0.0",
            created_at=(past - timedelta(hours=1)).isoformat(),
            expires_at=past.isoformat(),
            status=PrivacyScopeState.ACTIVE,
        )

        assert scope.is_expired_by_time()
        assert not scope.is_usable()  # Still active status but expired by time

    def test_expired_by_time_returns_false_when_not_expired(self):
        """is_expired_by_time returns False for valid scope."""
        scope = PrivacyScope.create(
            principal_id="p1",
            mission_id="m1",
            run_id="r1",
            policy_id="pol1",
            policy_version="1.0.0",
            ttl_seconds=3600.0,
        )

        assert not scope.is_expired_by_time()
        assert scope.is_usable()

    def test_is_usable_requires_active_and_not_expired(self):
        """is_usable checks both status and time expiration."""
        # Active and not expired
        scope = PrivacyScope.create(
            principal_id="p1",
            mission_id="m1",
            run_id="r1",
            policy_id="pol1",
            policy_version="1.0.0",
        )
        assert scope.is_usable()

        # Closed status
        closed = scope.close()
        assert not closed.is_usable()


class TestPrivacyScopeTransitions:
    """Test state transition validation."""

    def test_active_to_closed_allowed(self):
        """ACTIVE -> CLOSED is a valid transition."""
        scope = PrivacyScope.create(
            principal_id="p1",
            mission_id="m1",
            run_id="r1",
            policy_id="pol1",
            policy_version="1.0.0",
        )

        closed = scope.close()

        assert closed.status == PrivacyScopeState.CLOSED
        assert not closed.is_active()
        assert not closed.is_usable()

    def test_active_to_revoked_allowed(self):
        """ACTIVE -> REVOKED is a valid transition."""
        scope = PrivacyScope.create(
            principal_id="p1",
            mission_id="m1",
            run_id="r1",
            policy_id="pol1",
            policy_version="1.0.0",
        )

        revoked = scope.revoke()

        assert revoked.status == PrivacyScopeState.REVOKED
        assert not revoked.is_active()

    def test_active_to_expired_allowed(self):
        """ACTIVE -> EXPIRED is a valid transition."""
        scope = PrivacyScope.create(
            principal_id="p1",
            mission_id="m1",
            run_id="r1",
            policy_id="pol1",
            policy_version="1.0.0",
        )

        expired = scope.expire()

        assert expired.status == PrivacyScopeState.EXPIRED
        assert not expired.is_active()

    def test_closed_is_terminal(self):
        """CLOSED state cannot transition to other states."""
        scope = PrivacyScope.create(
            principal_id="p1",
            mission_id="m1",
            run_id="r1",
            policy_id="pol1",
            policy_version="1.0.0",
        )
        closed = scope.close()

        with pytest.raises(InvalidScopeTransitionError) as exc_info:
            closed.transition_to(PrivacyScopeState.ACTIVE)

        assert exc_info.value.from_state == PrivacyScopeState.CLOSED
        assert exc_info.value.to_state == PrivacyScopeState.ACTIVE

    def test_revoked_is_terminal(self):
        """REVOKED state cannot transition to other states."""
        scope = PrivacyScope.create(
            principal_id="p1",
            mission_id="m1",
            run_id="r1",
            policy_id="pol1",
            policy_version="1.0.0",
        )
        revoked = scope.revoke()

        with pytest.raises(InvalidScopeTransitionError):
            revoked.transition_to(PrivacyScopeState.CLOSED)

    def test_expired_is_terminal(self):
        """EXPIRED state cannot transition to other states."""
        scope = PrivacyScope.create(
            principal_id="p1",
            mission_id="m1",
            run_id="r1",
            policy_id="pol1",
            policy_version="1.0.0",
        )
        expired = scope.expire()

        with pytest.raises(InvalidScopeTransitionError):
            expired.transition_to(PrivacyScopeState.ACTIVE)

    def test_active_to_active_rejected(self):
        """ACTIVE -> ACTIVE is not allowed (redundant)."""
        scope = PrivacyScope.create(
            principal_id="p1",
            mission_id="m1",
            run_id="r1",
            policy_id="pol1",
            policy_version="1.0.0",
        )

        with pytest.raises(InvalidScopeTransitionError):
            scope.transition_to(PrivacyScopeState.ACTIVE)

    def test_transition_preserves_other_fields(self):
        """State transition preserves all other scope fields."""
        scope = PrivacyScope.create(
            principal_id="principal_1",
            mission_id="mission_1",
            run_id="run_1",
            policy_id="policy_1",
            policy_version="1.0.0",
        )

        closed = scope.close()

        assert closed.scope_id == scope.scope_id
        assert closed.principal_id == scope.principal_id
        assert closed.mission_id == scope.mission_id
        assert closed.run_id == scope.run_id
        assert closed.policy_id == scope.policy_id
        assert closed.policy_version == scope.policy_version
        assert closed.created_at == scope.created_at
        assert closed.expires_at == scope.expires_at


class TestInvalidScopeTransitionError:
    """Test error details for invalid transitions."""

    def test_error_contains_states(self):
        """InvalidScopeTransitionError includes from and to states."""
        scope = PrivacyScope.create(
            principal_id="p1",
            mission_id="m1",
            run_id="r1",
            policy_id="pol1",
            policy_version="1.0.0",
        )
        closed = scope.close()

        try:
            closed.expire()
        except InvalidScopeTransitionError as e:
            assert e.from_state == PrivacyScopeState.CLOSED
            assert e.to_state == PrivacyScopeState.EXPIRED
            assert "closed" in str(e).lower()
            assert "expired" in str(e).lower()
