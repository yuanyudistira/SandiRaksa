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
        e = engine(s, t, cancellation_token=lambda: t.count > 1)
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


def test_store_before_engine(pair):
    s, t = pair
    key = t.store_or_get("EMAIL", "private")[0]
    s.close()
    assert t.retrieve(key, "EMAIL") is None
    assert not t.count


def test_diagnostics_and_safe_error(pair, monkeypatch):
    from dataclasses import asdict

    s, t = pair
    token = "[[SR_EMAIL_" + t.store_or_get("EMAIL", "private")[0] + "]]"
    result = restore(token, s, t)
    with pytest.raises(TypeError):
        asdict(result)
    assert result.diagnostics() == {"tokens_restored": 1}

    def fail(*args):
        raise RuntimeError("sensitive")

    monkeypatch.setattr(t, "retrieve", fail)
    denied = restore(token, s, t)
    assert isinstance(denied, RestorationDenied)
    assert "sensitive" not in repr(denied)


def test_store_limits(pair):
    _, t = pair
    with pytest.raises(ValueError):
        t.store_or_get("EMAIL", "a" * 65537)
    for i in range(63):
        t.store_or_get("EMAIL", str(i).zfill(65536))
    with pytest.raises(ValueError):
        t.store_or_get("EMAIL", "a" * 65536)


def test_missed_repeat_blocks_and_rolls_back(pair, monkeypatch):
    scope, store = pair
    e = engine(scope, store)
    detect = e._detect_with_tracking
    scans = []
    value = "repeat@example.com"

    def miss_repeat(ctx, text, completed):
        hits = detect(ctx, text, completed)
        scans.append(completed)
        if len(scans) == 1:
            return [hit for hit in hits if hit.start == 0]
        assert value in text and store.count == 1
        return []

    monkeypatch.setattr(e, "_detect_with_tracking", miss_repeat)
    result = e.tokenize(f"{value} {value}")
    assert isinstance(result, TokenizationBlocked)
    assert result.reason_code == "residual_findings"
    assert len(scans) == 2 and store.count == 0
