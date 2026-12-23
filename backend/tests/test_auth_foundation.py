from datetime import UTC, datetime, timedelta

import pytest

from apps.users.tokens import calculate_token_expiry


def test_expiry_caps_and_rounds_down():
    now = datetime(2026, 1, 1, tzinfo=UTC)
    sliding = now + timedelta(seconds=40, microseconds=500000)
    absolute = now + timedelta(days=30)
    access, refresh = calculate_token_expiry(now, sliding, absolute)
    assert access == int(sliding.timestamp())
    assert refresh == int((now + timedelta(days=7)).timestamp())


@pytest.mark.parametrize("offset", [0, -1])
def test_expiry_rejects_terminal_session(offset):
    now = datetime(2026, 1, 1, tzinfo=UTC)
    with pytest.raises(ValueError):
        calculate_token_expiry(
            now, now + timedelta(seconds=offset), now + timedelta(days=30)
        )


def test_normal_lifetimes():
    now = datetime(2026, 1, 1, tzinfo=UTC)
    access, refresh = calculate_token_expiry(
        now, now + timedelta(days=7), now + timedelta(days=30)
    )
    assert access == int((now + timedelta(minutes=15)).timestamp())
    assert refresh == int((now + timedelta(days=7)).timestamp())


def test_absolute_deadline_caps_both_tokens():
    now = datetime(2026, 1, 1, tzinfo=UTC)
    cutoff = now + timedelta(seconds=30, microseconds=999999)
    assert calculate_token_expiry(now, now + timedelta(days=7), cutoff) == (
        int(cutoff.timestamp()),
        int(cutoff.timestamp()),
    )


def test_rejects_naive_time():
    now = datetime(2026, 1, 1, tzinfo=UTC)
    with pytest.raises(ValueError, match="Aware"):
        calculate_token_expiry(now.replace(tzinfo=None), now, now)


def test_rejects_rounding_to_expired_at_issuance():
    now = datetime(2026, 1, 1, microsecond=500000, tzinfo=UTC)
    with pytest.raises(ValueError, match="Insufficient"):
        calculate_token_expiry(
            now, now + timedelta(microseconds=100000), now + timedelta(days=30)
        )
