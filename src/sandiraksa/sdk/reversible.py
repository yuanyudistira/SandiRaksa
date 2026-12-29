"""
Reversible text privacy engine.

Provides tokenization-based privacy protection with encrypted
token-to-value mappings for authorized restoration.
"""

from __future__ import annotations

import logging
import re
from dataclasses import dataclass, field
from datetime import UTC, datetime
from hashlib import sha256
from typing import TYPE_CHECKING

from sandiraksa.clipboard.models import Finding
from sandiraksa.clipboard.normalize import normalize_findings
from sandiraksa.detection.shared_scan import build_context, build_engine, detect
from sandiraksa.sdk.policy import TextPrivacyPolicy
from sandiraksa.sdk.protected_store import (
    ERROR_MAPPING_CAPACITY_EXCEEDED,
    EphemeralMappingStore,
)
from sandiraksa.sdk.result import (
    ERROR_DETECTOR_FAILURE,
    ERROR_INPUT_OVERSIZED,
    ERROR_INTERNAL,
    ERROR_INVALID_SPANS,
    ERROR_OUTPUT_OVERSIZED,
    ERROR_RECOGNIZER_FAILED,
    ERROR_RECOGNIZER_MISSING,
    ERROR_RESIDUAL_FINDINGS,
)
from sandiraksa.sdk.scope import PrivacyScope, PrivacyScopeState
from sandiraksa.sdk.strict import verify_all_recognizers_completed

if TYPE_CHECKING:
    from sandiraksa.detection.engine import DetectionEngine
    from sandiraksa.detection.shared_scan import DetectionMatch


logger = logging.getLogger(__name__)

# Token format for reversible tokenization: [[SR_TYPE_32HEXID]]
# Example: [[SR_EMAIL_ADDRESS_a1b2c3d4e5f6a1b2c3d4e5f6a1b2c3d4]]
REVERSIBLE_TOKEN_PATTERN = re.compile(
    r"\[\[SR_(?P<type>[A-Z][A-Z0-9_]{1,31})_(?P<id>[a-f0-9]{32})\]\]"
)


# Error codes specific to tokenization
ERROR_SCOPE_INVALID = "scope_invalid"
ERROR_SCOPE_EXPIRED = "scope_expired"
ERROR_SCOPE_CLOSED = "scope_closed"
ERROR_SCOPE_REVOKED = "scope_revoked"


@dataclass(frozen=True)
class TokenizationEvidence:
    """
    Evidence of successful tokenization.

    Provides verifiable proof that tokenization completed successfully.
    """

    policy_id: str
    policy_version: str
    scope_id: str
    recognizers_completed: frozenset[str]
    residual_verified: bool
    tokens_created: int
    tokenized_at: str
    payload_sha256: str = field(repr=False)

    @classmethod
    def create(
        cls,
        policy_id: str,
        policy_version: str,
        scope_id: str,
        recognizers_completed: frozenset[str],
        residual_verified: bool,
        tokens_created: int,
        tokenized_text: str,
    ) -> TokenizationEvidence:
        """Create evidence with current timestamp."""
        return cls(
            policy_id=policy_id,
            policy_version=policy_version,
            scope_id=scope_id,
            recognizers_completed=recognizers_completed,
            residual_verified=residual_verified,
            tokens_created=tokens_created,
            tokenized_at=datetime.now(UTC).isoformat(),
            payload_sha256=sha256(tokenized_text.encode("utf-8")).hexdigest(),
        )


@dataclass(frozen=True)
class TokenizedResult:
    """
    Successful tokenization result.

    Contains tokenized text with [[SR_TYPE_ID]] markers,
    entity counts, and evidence of protection.

    Never exposes raw detected values.
    """

    tokenized_text: str
    policy_id: str
    scope_id: str
    entity_counts: dict[str, int]
    tokens_created: int
    evidence: TokenizationEvidence


@dataclass(frozen=True)
class TokenizationBlocked:
    """
    Blocked tokenization result.

    Returned when input cannot be tokenized due to policy violations,
    scope issues, or detection failures. Contains only safe error codes.
    """

    reason_code: str
    policy_id: str
    scope_id: str | None = None


class _RecognizerError(Exception):
    """Internal: recognizer failure in strict mode."""

    pass


class _RecognizerMissingError(Exception):
    """Internal: required recognizer missing."""

    pass


class _CustomPatternError(Exception):
    """Internal: custom pattern failure."""

    pass


class ReversibleTextPrivacyEngine:
    """
    Reversible text privacy engine.

    Unlike TextPrivacyEngine which produces irreversible [TYPE_REDACTED] markers,
    this engine produces reversible [[SR_TYPE_ID]] tokens with encrypted mappings
    that allow authorized restoration.

    Features:
    - Reuses strict detection from TextPrivacyEngine
    - Generates deterministic tokens within scope
    - Encrypts original values in EphemeralMappingStore
    - Runs residual verification on tokenized output
    - Fail-closed on all error conditions
    """

    def __init__(
        self,
        policy: TextPrivacyPolicy,
        scope: PrivacyScope,
        store: EphemeralMappingStore,
    ) -> None:
        """
        Initialize reversible engine.

        Args:
            policy: Privacy policy configuration.
            scope: Active privacy scope.
            store: Ephemeral mapping store for this scope.

        Raises:
            ValueError: If scope is not active, store scope doesn't match,
                or required recognizers are missing.
        """
        if not scope.is_usable():
            raise ValueError("Scope must be active and not expired")

        if str(scope.scope_id) != store.scope_id:
            raise ValueError("Store scope_id must match scope")

        self._policy = policy
        self._scope = scope
        self._store = store
        self._detection_engine = build_engine()

        # Strict mode: validate required recognizers exist at initialization
        if policy.strict_mode and policy.required_recognizers:
            from sandiraksa.sdk.strict import StrictDetectorValidator

            validator = StrictDetectorValidator(policy.policy_id)
            blocked = validator.validate_required_recognizers(
                self._detection_engine,
                policy.required_recognizers,
            )
            if blocked:
                raise ValueError(f"Required recognizer not available: {blocked.reason_code}")

    def tokenize(self, text: str) -> TokenizedResult | TokenizationBlocked:
        """
        Tokenize text by detecting and replacing PII with tokens.

        Fail-closed: returns TokenizationBlocked on:
        - Scope not active/expired/revoked/closed
        - Oversized input
        - Detector failure
        - Required recognizer failure
        - Invalid spans
        - Residual findings after tokenization
        - Mapping capacity exceeded

        Args:
            text: Input text to tokenize.

        Returns:
            TokenizedResult with tokenized_text and evidence on success,
            TokenizationBlocked with reason_code on failure.
        """
        policy_id = self._policy.policy_id
        scope_id = str(self._scope.scope_id)

        # 0. Check scope is usable
        if not self._scope.is_usable():
            if self._scope.status == PrivacyScopeState.EXPIRED or self._scope.is_expired_by_time():
                return TokenizationBlocked(
                    reason_code=ERROR_SCOPE_EXPIRED,
                    policy_id=policy_id,
                    scope_id=scope_id,
                )
            elif self._scope.status == PrivacyScopeState.REVOKED:
                return TokenizationBlocked(
                    reason_code=ERROR_SCOPE_REVOKED,
                    policy_id=policy_id,
                    scope_id=scope_id,
                )
            elif self._scope.status == PrivacyScopeState.CLOSED:
                return TokenizationBlocked(
                    reason_code=ERROR_SCOPE_CLOSED,
                    policy_id=policy_id,
                    scope_id=scope_id,
                )
            else:
                return TokenizationBlocked(
                    reason_code=ERROR_SCOPE_INVALID,
                    policy_id=policy_id,
                    scope_id=scope_id,
                )

        # 1. Check input size
        input_bytes = len(text.encode("utf-8"))
        if input_bytes > self._policy.max_input_bytes:
            return TokenizationBlocked(
                reason_code=ERROR_INPUT_OVERSIZED,
                policy_id=policy_id,
                scope_id=scope_id,
            )

        try:
            # 2. Run detection
            context = build_context(
                entities=set(self._policy.enabled_entity_types),
                min_confidence=self._policy.min_confidence,
            )

            recognizers_completed: set[str] = set()

            try:
                matches = self._detect_with_tracking(context, text, recognizers_completed)
            except _RecognizerMissingError:
                return TokenizationBlocked(
                    reason_code=ERROR_RECOGNIZER_MISSING,
                    policy_id=policy_id,
                    scope_id=scope_id,
                )
            except _RecognizerError:
                return TokenizationBlocked(
                    reason_code=ERROR_RECOGNIZER_FAILED,
                    policy_id=policy_id,
                    scope_id=scope_id,
                )
            except Exception:
                logger.debug("Detection failed")
                return TokenizationBlocked(
                    reason_code=ERROR_DETECTOR_FAILURE,
                    policy_id=policy_id,
                    scope_id=scope_id,
                )

            # 3. Validate spans
            validation_error = self._validate_spans(matches, len(text))
            if validation_error:
                return TokenizationBlocked(
                    reason_code=validation_error,
                    policy_id=policy_id,
                    scope_id=scope_id,
                )

            # 4. Normalize overlapping findings
            findings = self._matches_to_findings(matches)
            findings = normalize_findings(findings)

            # 5. Generate tokens and store mappings (BEFORE any text modification)
            try:
                token_replacements = self._generate_tokens(findings)
            except ValueError as e:
                if ERROR_MAPPING_CAPACITY_EXCEEDED in str(e):
                    return TokenizationBlocked(
                        reason_code=ERROR_MAPPING_CAPACITY_EXCEEDED,
                        policy_id=policy_id,
                        scope_id=scope_id,
                    )
                raise

            # 6. Apply tokenization (replace detected values with tokens)
            tokenized_text = self._apply_tokenization(text, findings, token_replacements)

            # 7. Check output size
            output_bytes = len(tokenized_text.encode("utf-8"))
            if output_bytes > self._policy.max_output_bytes:
                return TokenizationBlocked(
                    reason_code=ERROR_OUTPUT_OVERSIZED,
                    policy_id=policy_id,
                    scope_id=scope_id,
                )

            # 8. Residual verification - rescan tokenized output
            original_values = {m.text for m in matches if m.text}
            has_residual = self._verify_residual(
                tokenized_text, context, original_values, recognizers_completed
            )

            if has_residual:
                return TokenizationBlocked(
                    reason_code=ERROR_RESIDUAL_FINDINGS,
                    policy_id=policy_id,
                    scope_id=scope_id,
                )

            # 9. Build entity counts
            entity_counts: dict[str, int] = {}
            for f in findings:
                entity_counts[f.entity_type] = entity_counts.get(f.entity_type, 0) + 1

            # 10. Create evidence
            evidence = TokenizationEvidence.create(
                policy_id=policy_id,
                policy_version=self._policy.policy_version,
                scope_id=scope_id,
                recognizers_completed=frozenset(recognizers_completed),
                residual_verified=True,
                tokens_created=len(token_replacements),
                tokenized_text=tokenized_text,
            )

            return TokenizedResult(
                tokenized_text=tokenized_text,
                policy_id=policy_id,
                scope_id=scope_id,
                entity_counts=entity_counts,
                tokens_created=len(token_replacements),
                evidence=evidence,
            )

        except Exception:
            logger.debug("Tokenization failed with internal error")
            return TokenizationBlocked(
                reason_code=ERROR_INTERNAL,
                policy_id=policy_id,
                scope_id=scope_id,
            )

    def _detect_with_tracking(
        self,
        context,
        text: str,
        recognizers_completed: set[str],
    ) -> list[DetectionMatch]:
        """
        Run detection with recognizer tracking.

        Uses strict mode detection from the existing SDK pattern.
        """
        from sandiraksa.detection.shared_scan import DetectionMatch

        if not text.strip():
            return []

        matches: list[DetectionMatch] = []
        entities = list(self._policy.enabled_entity_types)
        recognizers = self._detection_engine.registry.get_for_entities(entities)

        # Strict mode: validate required recognizers exist
        if self._policy.strict_mode and not self._policy.required_recognizers.issubset(
            recognizer.name for recognizer in recognizers
        ):
            raise _RecognizerMissingError()

        for recognizer in recognizers:
            try:
                recognizer_entities = [e for e in entities if e in recognizer.supported_entities]
                if not recognizer_entities:
                    continue

                results = recognizer.analyze(text, recognizer_entities)

                for result in results:
                    matches.append(
                        DetectionMatch(
                            entity_type=result.entity_type,
                            text=result.text,
                            start=result.start,
                            end=result.end,
                            score=result.score,
                        )
                    )

                recognizers_completed.add(recognizer.name)

            except Exception:
                if self._policy.strict_mode:
                    logger.debug("Recognizer failed in strict mode")
                    raise _RecognizerError() from None
                continue

        # Verify required recognizers completed in strict mode
        if self._policy.strict_mode:
            if not verify_all_recognizers_completed(
                recognizers_completed,
                self._policy.required_recognizers,
            ):
                raise _RecognizerError()

            # Process custom patterns in strict mode
            try:
                from sandiraksa.detection.custom_patterns import find_custom_matches

                matches.extend(
                    DetectionMatch(cm.label, cm.value, cm.start, cm.end, 0.95)
                    for cm in find_custom_matches(text, strict=True)
                )
            except Exception:
                raise _CustomPatternError() from None

        return matches

    def _validate_spans(self, matches: list[DetectionMatch], text_len: int) -> str | None:
        """Validate detection spans are valid."""
        for m in matches:
            if m.start < 0 or m.end < 0:
                return ERROR_INVALID_SPANS
            if m.start >= m.end:
                return ERROR_INVALID_SPANS
            if m.end > text_len:
                return ERROR_INVALID_SPANS
        return None

    def _matches_to_findings(self, matches: list[DetectionMatch]) -> list[Finding]:
        """Convert DetectionMatch to Finding objects."""
        return [
            Finding(
                entity_type=m.entity_type,
                start=m.start,
                end=m.end,
                score=m.score,
                severity="medium",
                text=m.text,
            )
            for m in matches
        ]

    def _generate_tokens(self, findings: list[Finding]) -> dict[str, str]:
        """
        Generate tokens for all findings and store mappings.

        Returns:
            Dict mapping original_value to token string.
        """
        token_map: dict[str, str] = {}

        for finding in findings:
            if not finding.text:
                continue

            # Store or get existing token
            token_id, _is_new = self._store.store_or_get(
                entity_type=finding.entity_type,
                original_value=finding.text,
            )

            # Build token string: [[SR_TYPE_ID]]
            token_str = f"[[SR_{finding.entity_type}_{token_id}]]"
            token_map[finding.text] = token_str

        return token_map

    def _apply_tokenization(
        self,
        text: str,
        findings: list[Finding],
        token_map: dict[str, str],
    ) -> str:
        """
        Replace detected values with tokens.

        Processes findings in reverse order to preserve offsets.
        """
        # Sort by start position descending to process from end
        sorted_findings = sorted(findings, key=lambda f: f.start, reverse=True)

        result = text
        for finding in sorted_findings:
            if finding.text and finding.text in token_map:
                token = token_map[finding.text]
                result = result[: finding.start] + token + result[finding.end :]

        return result

    def _verify_residual(
        self,
        tokenized_text: str,
        context,
        original_values: set[str],
        recognizers_completed: set[str],
    ) -> bool:
        """
        Verify no residual sensitive data in tokenized output.

        Returns True if residual found (failure), False if clean.
        """
        # Re-run detection on tokenized output
        try:
            residual_matches = detect(self._detection_engine, context, tokenized_text)

            # Filter out token patterns from matches
            for match in residual_matches:
                if not self._is_token_marker(match.text):
                    return True  # Found residual

            # Also check for original values (case-insensitive)
            folded_output = tokenized_text.casefold()
            for value in original_values:
                if value and value.casefold() in folded_output:
                    # But exclude if it's part of a token
                    if not self._value_in_token(value, tokenized_text):
                        return True

        except Exception:
            # Rescan failure is treated as finding residual
            logger.debug("Residual verification failed")
            return True

        return False

    def _is_token_marker(self, text: str) -> bool:
        """Check if text is a reversible token marker."""
        return REVERSIBLE_TOKEN_PATTERN.fullmatch(text) is not None

    def _value_in_token(self, value: str, text: str) -> bool:
        """Check if value only appears within token markers."""
        # Remove all tokens and check if value still present
        text_without_tokens = REVERSIBLE_TOKEN_PATTERN.sub("", text)
        return value.casefold() not in text_without_tokens.casefold()


__all__ = [
    "ERROR_SCOPE_CLOSED",
    "ERROR_SCOPE_EXPIRED",
    "ERROR_SCOPE_INVALID",
    "ERROR_SCOPE_REVOKED",
    "REVERSIBLE_TOKEN_PATTERN",
    "ReversibleTextPrivacyEngine",
    "TokenizationBlocked",
    "TokenizationEvidence",
    "TokenizedResult",
]
