"""Version information for SandiRaksa."""

__version__ = "1.1.0.dev4"
# Parse only the numeric part for version_info
_version_parts = __version__.split(".")
__version_info__ = tuple(int(x) for x in _version_parts[:3] if x.isdigit())

# Build metadata - populated during release build
BUILD_NUMBER: str | None = None
BUILD_DATE: str | None = None
GIT_COMMIT: str | None = None
