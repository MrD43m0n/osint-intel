from datetime import datetime, timezone


def test_utcnow_returns_datetime():
    from app.utils.time_utils import utcnow
    result = utcnow()
    assert isinstance(result, datetime)


def test_utcnow_is_naive():
    from app.utils.time_utils import utcnow
    result = utcnow()
    assert result.tzinfo is None


def test_utcnow_is_recent():
    from app.utils.time_utils import utcnow
    before = datetime.now(timezone.utc).replace(tzinfo=None)
    result = utcnow()
    after = datetime.now(timezone.utc).replace(tzinfo=None)
    assert before <= result <= after


def test_utcnow_is_in_utc():
    from app.utils.time_utils import utcnow
    now_utc = datetime.now(timezone.utc).replace(tzinfo=None)
    result = utcnow()
    diff = abs((result - now_utc).total_seconds())
    assert diff < 2
