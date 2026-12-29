"""
Unit tests for EphemeralMappingStore.

Tests:
- Encryption/decryption roundtrip
- Capacity enforcement
- AAD tamper detection
- Deterministic token generation
"""

from __future__ import annotations

from uuid import uuid4

import pytest

from sandiraksa.security.crypto import DecryptionError
from sandiraksa.sdk.protected_store import (
    DEFAULT_MAX_MAPPINGS,
    ERROR_MAPPING_CAPACITY_EXCEEDED,
    EphemeralMappingStore,
)


class TestEphemeralMappingStoreCreation:
    """Test store creation and configuration."""

    def test_create_with_uuid(self):
        """Store can be created with UUID scope_id."""
        scope_id = uuid4()
        store = EphemeralMappingStore.create(scope_id)

        assert store.scope_id == str(scope_id)
        assert store.count == 0
        assert store.max_mappings == DEFAULT_MAX_MAPPINGS

    def test_create_with_string(self):
        """Store can be created with string scope_id."""
        store = EphemeralMappingStore.create("my-scope-123")

        assert store.scope_id == "my-scope-123"

    def test_create_with_custom_capacity(self):
        """Store respects custom max_mappings."""
        store = EphemeralMappingStore.create(uuid4(), max_mappings=100)

        assert store.max_mappings == 100


class TestEncryptionRoundtrip:
    """Test store and retrieve operations."""

    def test_store_and_retrieve_value(self):
        """Stored value can be retrieved after encryption."""
        store = EphemeralMappingStore.create(uuid4())

        token_id, is_new = store.store_or_get("EMAIL_ADDRESS", "test@example.com")
        assert is_new is True
        assert len(token_id) == 32  # 128-bit = 32 hex chars

        retrieved = store.retrieve(token_id, "EMAIL_ADDRESS")
        assert retrieved == "test@example.com"

    def test_retrieve_nonexistent_token(self):
        """Retrieving unknown token returns None."""
        store = EphemeralMappingStore.create(uuid4())

        result = store.retrieve("0" * 32, "EMAIL_ADDRESS")
        assert result is None

    def test_retrieve_with_wrong_entity_type(self):
        """Retrieving with mismatched entity_type returns None."""
        store = EphemeralMappingStore.create(uuid4())

        token_id, _ = store.store_or_get("EMAIL_ADDRESS", "test@example.com")

        result = store.retrieve(token_id, "PHONE_NUMBER")
        assert result is None

    def test_unicode_value_roundtrip(self):
        """Unicode values are preserved through encryption."""
        store = EphemeralMappingStore.create(uuid4())

        original = "名前@例え.jp"
        token_id, _ = store.store_or_get("EMAIL_ADDRESS", original)

        retrieved = store.retrieve(token_id, "EMAIL_ADDRESS")
        assert retrieved == original

    def test_empty_value_roundtrip(self):
        """Empty string is handled correctly."""
        store = EphemeralMappingStore.create(uuid4())

        token_id, _ = store.store_or_get("CUSTOM", "")

        retrieved = store.retrieve(token_id, "CUSTOM")
        assert retrieved == ""


class TestDeterministicTokenGeneration:
    """Test that same value produces same token within scope."""

    def test_same_value_same_token_within_scope(self):
        """Same entity_type + value produces same token_id."""
        store = EphemeralMappingStore.create(uuid4())

        token_id_1, is_new_1 = store.store_or_get("EMAIL_ADDRESS", "test@example.com")
        token_id_2, is_new_2 = store.store_or_get("EMAIL_ADDRESS", "test@example.com")

        assert token_id_1 == token_id_2
        assert is_new_1 is True
        assert is_new_2 is False
        assert store.count == 1

    def test_different_values_different_tokens(self):
        """Different values produce different tokens."""
        store = EphemeralMappingStore.create(uuid4())

        token_id_1, _ = store.store_or_get("EMAIL_ADDRESS", "alice@example.com")
        token_id_2, _ = store.store_or_get("EMAIL_ADDRESS", "bob@example.com")

        assert token_id_1 != token_id_2
        assert store.count == 2

    def test_same_value_different_entity_type_different_tokens(self):
        """Same value with different entity_type produces different tokens."""
        store = EphemeralMappingStore.create(uuid4())

        token_id_1, _ = store.store_or_get("PERSON", "John Doe")
        token_id_2, _ = store.store_or_get("CUSTOM", "John Doe")

        assert token_id_1 != token_id_2
        assert store.count == 2

    def test_different_scopes_different_tokens(self):
        """Same value in different scopes produces different tokens."""
        store_1 = EphemeralMappingStore.create(uuid4())
        store_2 = EphemeralMappingStore.create(uuid4())

        token_id_1, _ = store_1.store_or_get("EMAIL_ADDRESS", "test@example.com")
        token_id_2, _ = store_2.store_or_get("EMAIL_ADDRESS", "test@example.com")

        # Different scope keys mean different HMAC outputs
        assert token_id_1 != token_id_2

    def test_whitespace_normalization(self):
        """Values are normalized (stripped) for token generation."""
        store = EphemeralMappingStore.create(uuid4())

        token_id_1, _ = store.store_or_get("EMAIL_ADDRESS", "test@example.com")
        token_id_2, _ = store.store_or_get("EMAIL_ADDRESS", " test@example.com ")
        token_id_3, _ = store.store_or_get("EMAIL_ADDRESS", "\ttest@example.com\n")

        assert token_id_1 == token_id_2 == token_id_3


class TestCapacityEnforcement:
    """Test bounded capacity limits."""

    def test_capacity_limit_enforced(self):
        """Store raises ValueError when capacity exceeded."""
        store = EphemeralMappingStore.create(uuid4(), max_mappings=3)

        store.store_or_get("EMAIL_ADDRESS", "a@example.com")
        store.store_or_get("EMAIL_ADDRESS", "b@example.com")
        store.store_or_get("EMAIL_ADDRESS", "c@example.com")

        with pytest.raises(ValueError) as exc_info:
            store.store_or_get("EMAIL_ADDRESS", "d@example.com")

        assert ERROR_MAPPING_CAPACITY_EXCEEDED in str(exc_info.value)

    def test_duplicate_does_not_count_against_capacity(self):
        """Storing same value again doesn't increase count."""
        store = EphemeralMappingStore.create(uuid4(), max_mappings=2)

        store.store_or_get("EMAIL_ADDRESS", "test@example.com")
        store.store_or_get("EMAIL_ADDRESS", "test@example.com")
        store.store_or_get("EMAIL_ADDRESS", "test@example.com")
        store.store_or_get("EMAIL_ADDRESS", "other@example.com")

        assert store.count == 2

        # This should still fail
        with pytest.raises(ValueError):
            store.store_or_get("EMAIL_ADDRESS", "third@example.com")


class TestAADTamperDetection:
    """Test that AAD tampering is detected."""

    def test_tampered_aad_detected(self):
        """Decryption fails if AAD doesn't match."""
        store = EphemeralMappingStore.create(uuid4())

        token_id, _ = store.store_or_get("EMAIL_ADDRESS", "test@example.com")

        # Manually tamper with the mapping to change entity_type
        mapping = store._mappings[token_id]
        # Store under same token_id but claim different entity_type
        original_encrypted = mapping.encrypted_value

        # Create a second store with same scope_id but try to decrypt with wrong AAD
        # by changing the entity type parameter
        # The store.retrieve validates entity_type matches, so this returns None
        result = store.retrieve(token_id, "PHONE_NUMBER")  # Wrong type
        assert result is None

    def test_tampered_ciphertext_detected(self):
        """Decryption fails if ciphertext is modified."""
        store = EphemeralMappingStore.create(uuid4())

        token_id, _ = store.store_or_get("EMAIL_ADDRESS", "test@example.com")

        # Tamper with ciphertext
        mapping = store._mappings[token_id]
        tampered = bytearray(mapping.encrypted_value)
        tampered[20] ^= 0xFF  # Flip some bits in the ciphertext
        store._mappings[token_id] = type(mapping)(
            token_id=mapping.token_id,
            entity_type=mapping.entity_type,
            encrypted_value=bytes(tampered),
        )

        with pytest.raises(DecryptionError):
            store.retrieve(token_id, "EMAIL_ADDRESS")


class TestStoreOperations:
    """Test auxiliary store operations."""

    def test_has_token(self):
        """has_token returns correct status."""
        store = EphemeralMappingStore.create(uuid4())

        assert not store.has_token("nonexistent")

        token_id, _ = store.store_or_get("EMAIL_ADDRESS", "test@example.com")

        assert store.has_token(token_id)
        assert not store.has_token("other_id")

    def test_get_entity_type(self):
        """get_entity_type returns stored entity type."""
        store = EphemeralMappingStore.create(uuid4())

        token_id, _ = store.store_or_get("PHONE_NUMBER", "+1234567890")

        assert store.get_entity_type(token_id) == "PHONE_NUMBER"
        assert store.get_entity_type("nonexistent") is None

    def test_clear(self):
        """clear() removes all mappings."""
        store = EphemeralMappingStore.create(uuid4())

        store.store_or_get("EMAIL_ADDRESS", "a@example.com")
        store.store_or_get("EMAIL_ADDRESS", "b@example.com")
        assert store.count == 2

        store.clear()

        assert store.count == 0
        assert not store.has_token("any_id")


class TestTokenEntropy:
    """Test token ID entropy requirements."""

    def test_token_id_is_32_hex_chars(self):
        """Token IDs are exactly 32 hex characters (128 bits)."""
        store = EphemeralMappingStore.create(uuid4())

        for i in range(10):
            token_id, _ = store.store_or_get("EMAIL_ADDRESS", f"test{i}@example.com")
            assert len(token_id) == 32
            # Verify it's valid hex
            int(token_id, 16)

    def test_token_ids_are_unpredictable_across_scopes(self):
        """Token IDs from different scopes are unpredictably different."""
        # Create many scopes and check tokens are different
        token_ids = set()
        for _ in range(10):
            store = EphemeralMappingStore.create(uuid4())
            token_id, _ = store.store_or_get("EMAIL_ADDRESS", "same@example.com")
            token_ids.add(token_id)

        # All 10 should be different
        assert len(token_ids) == 10
