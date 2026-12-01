"""The STEP header normalization used by the signed asset ledger."""

import re


def normalized_step(raw):
    header, separator, data = raw.partition(b"\nDATA;")
    if not separator:
        raise ValueError("STEP DATA section is missing")
    pattern = rb"(FILE_NAME\s*\(\s*'(?:[^']|'')*'\s*,\s*)'[^']*'"
    header, count = re.subn(pattern, rb"\1'2000-01-01T00:00:00'", header)
    if count != 1:
        raise ValueError("Expected exactly one STEP FILE_NAME header")
    return header + separator + data
