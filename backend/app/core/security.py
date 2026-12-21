"""Local password hashing and opaque session tokens."""

from hashlib import pbkdf2_hmac, sha256
from hmac import compare_digest
from secrets import token_bytes, token_urlsafe


ITERATIONS = 600_000
PASSWORD_MIN_LENGTH = 15
PASSWORD_MAX_LENGTH = 128


def _derive(password: str, salt: bytes) -> bytes:
    return pbkdf2_hmac("sha256", password.encode("utf-8"), salt, ITERATIONS)


def hash_password(password: str) -> str:
    if not PASSWORD_MIN_LENGTH <= len(password) <= PASSWORD_MAX_LENGTH:
        raise ValueError(
            f"Password must contain {PASSWORD_MIN_LENGTH}–{PASSWORD_MAX_LENGTH} characters"
        )
    salt = token_bytes(16)
    return f"pbkdf2_sha256${ITERATIONS}${salt.hex()}${_derive(password, salt).hex()}"


def verify_password(password: str, encoded: str | None) -> bool:
    # Unknown, disabled and legacy accounts incur the same KDF cost.
    salt, expected, usable = bytes(16), bytes(32), False
    if encoded:
        try:
            algorithm, iterations, salt_hex, digest_hex = encoded.split("$")
            parsed_salt, parsed_digest = (
                bytes.fromhex(salt_hex),
                bytes.fromhex(digest_hex),
            )
            if (
                algorithm == "pbkdf2_sha256"
                and iterations == str(ITERATIONS)
                and len(parsed_salt) == 16
                and len(parsed_digest) == 32
            ):
                salt, expected, usable = parsed_salt, parsed_digest, True
        except ValueError:
            pass
    return compare_digest(_derive(password, salt), expected) and usable


def new_token() -> str:
    return token_urlsafe(32)


def token_hash(token: str) -> str:
    return sha256(token.encode("ascii")).hexdigest()
