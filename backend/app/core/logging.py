import logging
import re

# Defense-in-depth redaction in case an upstream library emits a key-like token.
_KEY_PATTERN = re.compile(r"(AIza[0-9A-Za-z_\-]{10,}|Bearer\s+[0-9A-Za-z._\-]+)")


class RedactingFilter(logging.Filter):
    def filter(self, record: logging.LogRecord) -> bool:
        if isinstance(record.msg, str):
            record.msg = _KEY_PATTERN.sub("[REDACTED]", record.msg)
        if record.args:
            redacted = []
            for arg in record.args if isinstance(record.args, tuple) else (record.args,):
                if isinstance(arg, str):
                    redacted.append(_KEY_PATTERN.sub("[REDACTED]", arg))
                else:
                    redacted.append(arg)
            record.args = tuple(redacted)
        return True


def configure_logging() -> None:
    root = logging.getLogger()
    if not root.handlers:
        logging.basicConfig(
            level=logging.INFO,
            format="%(asctime)s %(levelname)s %(name)s: %(message)s",
        )
    redactor = RedactingFilter()
    for handler in root.handlers:
        handler.addFilter(redactor)
    # Prevent verbose HTTP payload logging from leaking project text or secrets.
    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.getLogger("httpcore").setLevel(logging.WARNING)
