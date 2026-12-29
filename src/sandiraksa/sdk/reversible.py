"""
Reversible text privacy engine.

Provides tokenization-based privacy protection with encrypted
token-to-value mappings for authorized restoration.
"""

from __future__ import annotations

import logging
import re
import time
from dataclasses import dataclass, field, replace
from datetime import UTC, datetime
from hashlib import sha256

from sandiraksa.clipboard.normalize import normalize_findings
from sandiraksa.detection.shared_scan import build_context
from sandiraksa.sdk.engine import (
    TextPrivacyEngine,
    _CustomPatternError,
    _RecognizerError,
    _RecognizerMissingError,
)
from sandiraksa.sdk.protected_store import (
    ERROR_MAPPING_CAPACITY_EXCEEDED,
)
from sandiraksa.sdk.result import (
    ERROR_INPUT_OVERSIZED,
    ERROR_INTERNAL,
    ERROR_INVALID_SPANS,
    ERROR_OUTPUT_OVERSIZED,
    ERROR_RECOGNIZER_FAILED,
    ERROR_RECOGNIZER_MISSING,
    ERROR_RESIDUAL_FINDINGS,
)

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

    required_recognizers: frozenset[str]
    residual_recognizers_completed: frozenset[str]
    protection_mode: str = "reversible"
    payload_format: str = "text"

    @property
    def detector_completion(self):
        return (
            self.required_recognizers <= self.recognizers_completed
            and self.required_recognizers <= self.residual_recognizers_completed
        )


@dataclass(frozen=True)
class TokenizedResult:
    """
    Successful tokenization result.

    Contains tokenized text with [[SR_TYPE_ID]] markers,
    entity counts, and evidence of protection.

    Never exposes raw detected values.
    """

    tokenized_text: str = field(repr=False)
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


RESERVED = re.compile(r"\[\[|\]\]|\[\s*SR|SR_", re.I)


def validate_issued_tokens(text, store):
    """Reject reserved fragments and markers absent from the bound store."""
    if RESERVED.search(REVERSIBLE_TOKEN_PATTERN.sub("", text)):
        return False
    return all(
        store.get_entity_type(m["id"]) == m["type"] for m in REVERSIBLE_TOKEN_PATTERN.finditer(text)
    )


class ReversibleTextPrivacyEngine(TextPrivacyEngine):
    def __init__(self, policy, scope, store):
        if not scope.is_usable():
            raise ValueError("Scope must be active and not expired")
        store.bind(scope)
        if (policy.policy_id, policy.policy_version) != (scope.policy_id, scope.policy_version):
            raise ValueError("policy mismatch")
        super().__init__(replace(policy, strict_mode=True))
        self._scope = scope
        self._store = store

    def tokenize(self, text):
        p = self._policy
        sid = str(self._scope.scope_id)
        deadline = time.monotonic() + p.deadline_seconds

        def block(reason):
            return TokenizationBlocked(reason, p.policy_id, sid)

        def check():
            if not self._scope.is_usable():
                return block("scope_" + self._scope.status.value)
            if p.cancellation_token is not None and p.cancellation_token():
                return block("cancelled")
            if time.monotonic() >= deadline:
                return block("timeout_exceeded")

        try:
            with self._store.transaction() as commit:
                if stop := check():
                    return stop
                if len(text.encode()) > min(p.max_input_bytes, 1048576):
                    return block(ERROR_INPUT_OVERSIZED)
                if RESERVED.search(text):
                    return block("token_malformed")
                ctx = build_context(
                    entities=set(p.enabled_entity_types), min_confidence=p.min_confidence
                )
                initial = set()
                residual = set()
                hits = self._detect_with_tracking(ctx, text, initial)
                if self._validate_spans(hits, len(text)):
                    return block(ERROR_INVALID_SPANS)
                # Preserve every validated hit, including overlapping candidates.
                originals = {text[hit.start : hit.end] for hit in hits}
                findings = normalize_findings(
                    self._matches_to_findings(
                        sorted(hits, key=lambda m: (m.start, -m.end, m.entity_type))
                    )
                )
                parts = []
                counts = {}
                pos = 0
                created = 0
                for f in sorted(findings, key=lambda f: f.start):
                    if stop := check():
                        return stop
                    if f.start < pos:
                        return block(ERROR_INVALID_SPANS)
                    kind = f.entity_type
                    key, new = self._store.store_or_get(kind, text[f.start : f.end])
                    token = f"[[SR_{kind}_{key}]]"
                    if not REVERSIBLE_TOKEN_PATTERN.fullmatch(token):
                        return block(ERROR_INVALID_SPANS)
                    parts.extend([text[pos : f.start], token])
                    pos = f.end
                    counts[kind] = counts.get(kind, 0) + 1
                    created += new
                out = "".join([*parts, text[pos:]])
                if len(out.encode()) > min(p.max_output_bytes, 2097152):
                    return block(ERROR_OUTPUT_OVERSIZED)
                if stop := check():
                    return stop
                if not validate_issued_tokens(out, self._store):
                    return block("token_malformed")
                # Mask only exact, authenticated issued spans before strict rescan.
                scan = REVERSIBLE_TOKEN_PATTERN.sub(lambda m: " " * len(m[0]), out)
                leaks = self._detect_with_tracking(ctx, scan, residual)
                if self._validate_spans(leaks, len(scan)):
                    return block(ERROR_INVALID_SPANS)
                # Search the unmodified gaps independently of detector recall.
                # Mask padding must neither hide whitespace nor create false matches.
                gaps = []
                cursor = 0
                for marker in REVERSIBLE_TOKEN_PATTERN.finditer(out):
                    gaps.append(out[cursor : marker.start()])
                    cursor = marker.end()
                gaps.append(out[cursor:])
                if leaks or any(value in gap for gap in gaps for value in originals):
                    return block(ERROR_RESIDUAL_FINDINGS)
                if stop := check():
                    return stop
                evidence = TokenizationEvidence(
                    p.policy_id,
                    p.policy_version,
                    sid,
                    frozenset(initial),
                    True,
                    created,
                    datetime.now(UTC).isoformat(),
                    sha256(out.encode()).hexdigest(),
                    p.required_recognizers,
                    frozenset(residual),
                )
                result = TokenizedResult(out, p.policy_id, sid, counts, created, evidence)
                commit.append(True)
                return result
        except _RecognizerError:
            return block(ERROR_RECOGNIZER_FAILED)
        except _RecognizerMissingError:
            return block(ERROR_RECOGNIZER_MISSING)
        except _CustomPatternError:
            return block("custom_pattern_failed")
        except ValueError as exc:
            if exc.args == (ERROR_MAPPING_CAPACITY_EXCEEDED,):
                return block(ERROR_MAPPING_CAPACITY_EXCEEDED)
            return block(ERROR_INTERNAL)
        except Exception:
            return block(ERROR_INTERNAL)
