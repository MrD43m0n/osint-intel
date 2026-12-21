import logging

from app.core.logging_config import RedactTokenFilter


def _record(msg: str, args: tuple = ()) -> logging.LogRecord:
    return logging.LogRecord("uvicorn.error", logging.INFO, __file__, 0, msg, args, None)


def test_redacts_token_in_format_args():
    record = _record('%s - "WebSocket %s" [accepted]', ("127.0.0.1:5000", "/ws?token=abc.def.ghi&x=1"))

    assert RedactTokenFilter().filter(record) is True

    assert record.getMessage() == '127.0.0.1:5000 - "WebSocket /ws?token=<redacted>&x=1" [accepted]'
    assert "abc.def.ghi" not in record.getMessage()


def test_redacts_token_in_plain_message():
    record = _record("WebSocket /c2/ws?token=secreto123")

    RedactTokenFilter().filter(record)

    assert record.getMessage() == "WebSocket /c2/ws?token=<redacted>"


def test_leaves_messages_without_token_untouched():
    record = _record("GET /health/ready 200", ())

    RedactTokenFilter().filter(record)

    assert record.getMessage() == "GET /health/ready 200"
