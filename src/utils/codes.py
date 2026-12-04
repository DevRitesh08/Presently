import secrets

# Exclude 0, O, 1, I, and L so codes stay readable when spoken or typed.
_CODE_ALPHABET = "ABCDEFGHJKMNPQRSTUVWXYZ23456789"


def generate_join_code(length: int = 6) -> str:
    """Generate an uppercase alphanumeric join code without look-alike characters."""
    if length <= 0:
        raise ValueError("length must be positive")
    return "".join(secrets.choice(_CODE_ALPHABET) for _ in range(length))
