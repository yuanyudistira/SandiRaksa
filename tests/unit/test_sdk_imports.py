"""
SDK import tests.

Verifies SDK can be imported without desktop dependencies (PySide6, openpyxl).
"""

from __future__ import annotations

import sys

import pytest


class TestSDKImportsWithoutDesktopDependencies:
    """Test SDK imports succeed without PySide6/openpyxl."""

    def test_sdk_imports_without_pyside6(self):
        """SDK imports succeed even if PySide6 is not installed."""
        # Verify PySide6 is NOT in this environment (headless SDK setup)
        try:
            import PySide6

            pytest.skip("PySide6 is installed, cannot test headless scenario")
        except ImportError:
            pass

        # SDK imports should work without PySide6
        from sandiraksa.sdk import (
            BlockedResult,
            ProtectionResult,
            ProtectionStatus,
            TextPrivacyEngine,
            TextPrivacyPolicy,
        )

        # Verify classes are accessible
        assert TextPrivacyEngine is not None
        assert TextPrivacyPolicy is not None
        assert ProtectionResult is not None
        assert ProtectionStatus is not None
        assert BlockedResult is not None

    def test_sdk_imports_without_openpyxl(self):
        """SDK imports succeed even if openpyxl is not installed."""
        # Verify openpyxl is NOT in this environment (headless SDK setup)
        try:
            import openpyxl

            pytest.skip("openpyxl is installed, cannot test headless scenario")
        except ImportError:
            pass

        # SDK imports should work without openpyxl
        from sandiraksa.sdk import (
            BlockedResult,
            ProtectionResult,
            ProtectionStatus,
            TextPrivacyEngine,
            TextPrivacyPolicy,
        )

        # Verify classes are accessible
        assert TextPrivacyEngine is not None
        assert TextPrivacyPolicy is not None
        assert ProtectionResult is not None
        assert ProtectionStatus is not None
        assert BlockedResult is not None

    def test_sdk_core_classes_importable(self):
        """Core SDK classes can be imported from main module."""
        from sandiraksa.sdk import (
            BlockedResult,
            ProtectionResult,
            ProtectionStatus,
            TextPrivacyEngine,
            TextPrivacyPolicy,
        )

        # Verify they are the expected types
        assert callable(TextPrivacyEngine)
        assert callable(TextPrivacyPolicy)
        assert callable(ProtectionResult)
        assert callable(BlockedResult)

    def test_policy_default_factory(self):
        """TextPrivacyPolicy.default() works without desktop deps."""
        from sandiraksa.sdk import TextPrivacyPolicy

        policy = TextPrivacyPolicy.default()

        assert policy.policy_id == "default"
        assert len(policy.enabled_entity_types) > 0
        assert policy.max_input_bytes == 1_048_576  # 1MB
        assert policy.deadline_seconds == 30.0

    def test_protection_status_enum(self):
        """ProtectionStatus enum is accessible."""
        from sandiraksa.sdk import ProtectionStatus

        assert ProtectionStatus.PROTECTED.value == "protected"
        assert ProtectionStatus.BLOCKED.value == "blocked"
