import logging
from dataclasses import replace

import pytest

from sandiraksa.sdk import (
    EphemeralMappingStore,
    PrivacyScope,
    RestorationDenied,
    ReversibleTextPrivacyEngine,
    TextPrivacyPolicy,
    TokenizationBlocked,
    restore,
)


@pytest.fixture
def pair():
    s = PrivacyScope.create(
        principal_id="p", mission_id="m", run_id="r", policy_id="test", policy_version="1.0.0"
    )
    return s, EphemeralMappingStore.create(s.scope_id)


def engine(s, t, **kw):
    return ReversibleTextPrivacyEngine(
        replace(
            TextPrivacyPolicy.strict(
                policy_id="test", policy_version="1.0.0", required_recognizers=frozenset({"regex"})
            ),
            **kw,
        ),
        s,
        t,
    )


def test_identity(pair, monkeypatch):
    _, t = pair
    a = t.store_or_get("EMAIL", " x ")[0]
    assert a != t.store_or_get("EMAIL", "x")[0]
    monkeypatch.setattr(t, "_compute_token_id", lambda *_: a)
    for kind in ("EMAIL", "PHONE"):
        with pytest.raises(ValueError):
            t.store_or_get(kind, "other")
    assert t.retrieve(a, "EMAIL") == " x "


@pytest.mark.parametrize("failure", ["capacity", "output", "residual", "cancel", "internal"])
def test_atomic(pair, monkeypatch, failure):
    s, t = pair
    t.store_or_get("EMAIL", "old")
    e = engine(s, t, max_output_bytes=30 if failure == "output" else 10000)
    if failure == "capacity":
        t.max_mappings = 2
    if failure == "cancel":
        monkeypatch.setattr(TextPrivacyPolicy, "is_cancelled", lambda self: t.count > 1)
    if failure in ("residual", "internal"):
        rec = next(
            r
            for r in e._detection_engine.registry.get_for_entities(["EMAIL_ADDRESS"])
            if r.name == "regex"
        )
        original = rec.analyze
        calls = []

        def analyze(*args, **kwargs):
            calls.append(1)
            if len(calls) == 2:
                raise RuntimeError("secret")
            return original(*args, **kwargs)

        monkeypatch.setattr(rec, "analyze", analyze)
        if failure == "internal":
            monkeypatch.setattr(e, "_validate_spans", lambda *_: 1 / 0 if t.count > 1 else None)
    result = e.tokenize("a@example.com b@example.com")
    assert isinstance(result, TokenizationBlocked)
    assert t.count == 1
    if failure == "residual":
        assert len(calls) == 2


def test_terminal(pair):
    s, t = pair
    e = engine(s, t)
    s.close()
    assert not s.is_usable()
    assert isinstance(e.tokenize("a@example.com"), TokenizationBlocked)
    with pytest.raises(ValueError):
        t.store_or_get("EMAIL", "new")


def test_parse_and_log(pair, caplog):
    s, t = pair
    token = "[[SR_EMAIL_" + t.store_or_get("EMAIL", "private")[0] + "]]"
    result = restore(token, s, t)
    logging.warning("%r %r", result, t)
    for value in ("private", result.evidence.payload_sha256, repr(t._scope_key), "encrypted_value"):
        assert value not in caplog.text
    assert isinstance(restore(token + " [[SR_BAD]]", s, t), RestorationDenied)
    assert isinstance(engine(s, t).tokenize(token), TokenizationBlocked)


@pytest.mark.parametrize("ttl", [0, -1, float("nan"), float("inf"), 86401])
def test_bad_ttl(ttl):
    with pytest.raises(ValueError):
        PrivacyScope.create(
            principal_id="p",
            mission_id="m",
            run_id="r",
            policy_id="test",
            policy_version="1.0.0",
            ttl_seconds=ttl,
        )


@pytest.mark.parametrize("action", ["expire", "revoke", "close"])
def test_retained_store(pair, action):
    s, t = pair
    e = engine(s, t)
    key = t.store_or_get("EMAIL", "private")[0]
    getattr(s, action)()
    assert t.retrieve(key, "EMAIL") is None and t.count == 0 and t._scope_key is None
    assert isinstance(e.tokenize("a@example.com"), TokenizationBlocked)
