"""Generate RSA key pairs for the Snowflake service users (DBT_USER, PBI_USER).

Writes into .secrets/ (git-ignored):
  <user>_rsa_key.p8   private key, PKCS#8 PEM (used by dbt / Power BI)
  <user>_rsa_key.pub  public key, PEM
  set_rsa_keys.sql    ALTER USER statements to paste into Snowsight
Never overwrites existing keys. Prints only file paths, never key material.
"""

from __future__ import annotations

from pathlib import Path

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa

SECRETS = Path(__file__).resolve().parent.parent / ".secrets"
USERS = ("dbt_user", "pbi_user")


def make_keys(user: str) -> str:
    """Create the key pair for `user` (if missing) and return the public key body."""
    priv_path = SECRETS / f"{user}_rsa_key.p8"
    pub_path = SECRETS / f"{user}_rsa_key.pub"
    if not priv_path.exists():
        key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
        priv_path.write_bytes(
            key.private_bytes(
                serialization.Encoding.PEM,
                serialization.PrivateFormat.PKCS8,
                serialization.NoEncryption(),
            )
        )
        pub_path.write_bytes(
            key.public_key().public_bytes(
                serialization.Encoding.PEM,
                serialization.PublicFormat.SubjectPublicKeyInfo,
            )
        )
        print(f"created {priv_path}")
    else:
        print(f"kept existing {priv_path}")
    lines = pub_path.read_text().strip().splitlines()
    return "".join(line for line in lines if not line.startswith("-----"))


def main() -> None:
    SECRETS.mkdir(exist_ok=True)
    stmts = ["USE ROLE ACCOUNTADMIN;"]
    for user in USERS:
        body = make_keys(user)
        stmts.append(f"ALTER USER {user.upper()} SET RSA_PUBLIC_KEY = '{body}';")
    sql_path = SECRETS / "set_rsa_keys.sql"
    sql_path.write_text("\n".join(stmts) + "\n")
    print(f"wrote {sql_path} -> run it in Snowsight")


if __name__ == "__main__":
    main()
