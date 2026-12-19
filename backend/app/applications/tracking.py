"""Public application tracking references.

The value is shown to the borrower. It is not the database primary key and
it is not chosen by the client.
"""

import secrets

ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
PREFIX = "HL-"
LENGTH = 10


def new_public_reference() -> str:
    """Return a non-sequential tracking reference."""
    body = "".join(secrets.choice(ALPHABET) for _ in range(LENGTH))
    return PREFIX + body
