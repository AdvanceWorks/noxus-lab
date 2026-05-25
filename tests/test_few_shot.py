"""Tests for `noxuslab.few_shot`."""

from __future__ import annotations

from noxuslab.few_shot import FewShotExample, pick_examples


def _pool(n: int) -> tuple[FewShotExample, ...]:
    return tuple(FewShotExample(text=f"t{i}", label=f"l{i}") for i in range(n))


def test_empty_pool_returns_empty() -> None:
    assert pick_examples((), seed="x", k=3) == ()


def test_k_zero_or_negative_returns_empty() -> None:
    pool = _pool(5)
    assert pick_examples(pool, seed="x", k=0) == ()
    assert pick_examples(pool, seed="x", k=-1) == ()


def test_deterministic_same_seed() -> None:
    pool = _pool(8)
    a = pick_examples(pool, seed="ticket-42", k=3)
    b = pick_examples(pool, seed="ticket-42", k=3)
    assert a == b
    assert len(a) == 3


def test_different_seed_can_change_pick() -> None:
    pool = _pool(8)
    a = pick_examples(pool, seed="ticket-1", k=3)
    b = pick_examples(pool, seed="ticket-2", k=3)
    # Not asserting "different" hard — collisions exist — but across
    # 8 items and a 64-bit hash they should disagree on at least one
    # of these seed pairs.
    differs_at_least_once = False
    for s1, s2 in [("ticket-1", "ticket-2"), ("a", "b"), ("foo", "bar")]:
        if pick_examples(pool, seed=s1, k=3) != pick_examples(pool, seed=s2, k=3):
            differs_at_least_once = True
            break
    assert differs_at_least_once
    # The fixed pair above is harmless either way; assertion is on
    # the loop result.
    _ = (a, b)


def test_k_ge_len_returns_full_pool_rotated() -> None:
    pool = _pool(4)
    out = pick_examples(pool, seed="z", k=10)
    assert len(out) == 4
    assert set(out) == set(pool)


def test_result_is_subset_in_pool_order_metric() -> None:
    pool = _pool(6)
    out = pick_examples(pool, seed="rotation", k=3)
    assert len(out) == 3
    # All picked elements come from the pool.
    for ex in out:
        assert ex in pool


def test_frozen_example_is_hashable() -> None:
    ex = FewShotExample(text="t", label="l")
    assert hash(ex) == hash(FewShotExample(text="t", label="l"))


def test_pure_stdlib_no_random_import() -> None:
    # The picker must not depend on `random` so it runs in sandboxes
    # that block it. Import the module fresh and inspect its globals.
    import importlib

    mod = importlib.import_module("noxuslab.few_shot")
    assert "random" not in mod.__dict__
