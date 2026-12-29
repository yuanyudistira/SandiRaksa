"""Tests for version module."""

import re

from sandiraksa.version import __version__, __version_info__


def test_version_format():
    """Version should be a valid PEP 440 version string.
    
    Accepts release versions (1.2.3) and development versions (1.2.3.dev1).
    """
    # PEP 440 dev version pattern: X.Y.Z or X.Y.Z.devN
    pattern = r"^\d+\.\d+\.\d+(\.dev\d+)?$"
    assert re.match(pattern, __version__), f"Version {__version__} does not match PEP 440 pattern"


def test_version_info_tuple():
    """Version info should be a tuple of integers."""
    assert isinstance(__version_info__, tuple)
    assert len(__version_info__) == 3
    assert all(isinstance(v, int) for v in __version_info__)


def test_version_consistency():
    """Version string and tuple should be consistent.
    
    The tuple should contain the major, minor, patch integers from the version string.
    """
    # Extract only the numeric parts (before any .devN suffix)
    base_version = __version__.split(".dev")[0]
    expected = tuple(int(x) for x in base_version.split("."))
    assert __version_info__ == expected
