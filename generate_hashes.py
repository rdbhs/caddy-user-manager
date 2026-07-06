# /// script
# requires-python = ">=3.12"
# dependencies = [
#   "bcrypt",
#   "pyyaml",
# ]
# ///

import argparse
import secrets
import subprocess
from pathlib import Path

import bcrypt
import yaml


def generate_pin() -> str:
    return f"{secrets.randbelow(1_000_000):06d}"


def generate_hash_dev(pin: str, rounds: int = 14) -> str:
    return bcrypt.hashpw(
        pin.encode("utf-8"),
        bcrypt.gensalt(rounds=rounds, prefix=b"2a"),
    ).decode("utf-8")


def generate_hash_prod(pin: str) -> str:
    result = subprocess.run(
        ["caddy", "hash-password", "--plaintext", pin],
        check=True,
        capture_output=True,
        text=True,
    )
    return result.stdout.strip()


def generate_hash(pin: str, mode: str, rounds: int = 14) -> str:
    if mode == "dev":
        return generate_hash_dev(pin, rounds=rounds)

    if mode == "prod":
        return generate_hash_prod(pin)

    raise ValueError(f"Unsupported mode: {mode}")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Generate PINs and Caddy-compatible password hashes."
    )
    parser.add_argument("users_file", type=Path)
    parser.add_argument(
        "--mode",
        choices=["dev", "prod"],
        default="dev",
        help="dev uses Python bcrypt; prod uses caddy hash-password.",
    )
    parser.add_argument(
        "--rounds",
        type=int,
        default=14,
        help="bcrypt cost factor for dev mode.",
    )

    args = parser.parse_args()

    with args.users_file.open("r", encoding="utf-8") as f:
        config = yaml.safe_load(f) or {}

    users = config.setdefault("users", [])

    for user in users:
        username = user.get("username")
        if not username:
            raise ValueError("Each user must define 'username'.")

        pin = user.get("pin")
        if not pin:
            pin = generate_pin()
            user["pin"] = pin

        user["hash"] = generate_hash(str(pin), mode=args.mode, rounds=args.rounds)

    with args.users_file.open("w", encoding="utf-8") as f:
        yaml.safe_dump(config, f, sort_keys=False, allow_unicode=True)

    print(f"Updated {args.users_file} using mode={args.mode}")


if __name__ == "__main__":
    main()
