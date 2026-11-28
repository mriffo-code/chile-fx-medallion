"""Load step, part 1: copy new bronze files from S3 into a Snowflake internal stage.

Why: the AWS Free plan applies a resource control policy that denies s3:* and sts:*
to principals outside the AWS organization, so Snowflake cannot read the bucket
through a storage integration. This step runs with OUR AWS session instead and
PUTs the raw files unchanged. Part 2 is the dbt macro `copy_into_raw` (pure COPY).
No business logic here; files are never modified.
"""

from __future__ import annotations

import logging
import os
import tempfile
from pathlib import Path
from typing import Any, Protocol

import boto3

BRONZE_PREFIX = "bronze/"
log = logging.getLogger(__name__)


class Cursor(Protocol):
    def execute(self, sql: str) -> Any: ...
    def fetchall(self) -> list[tuple]: ...


def stage_relative(listed_name: str) -> str:
    """'bronze_stage/indicator=uf/year=2026/dt=x.json' -> 'indicator=uf/year=2026/dt=x.json'."""
    return listed_name.split("/", 1)[1] if "/" in listed_name else listed_name


def s3_bronze_keys(s3: Any, bucket: str) -> list[str]:
    """Return keys under bronze/, relative to that prefix."""
    keys: list[str] = []
    for page in s3.get_paginator("list_objects_v2").paginate(Bucket=bucket, Prefix=BRONZE_PREFIX):
        keys += [o["Key"][len(BRONZE_PREFIX) :] for o in page.get("Contents", [])]
    return [k for k in keys if k.endswith(".json")]


def staged_files(cur: Cursor, stage: str) -> set[str]:
    cur.execute(f"LIST @{stage}")
    return {stage_relative(row[0]) for row in cur.fetchall()}


def sync_bronze(s3: Any, cur: Cursor, bucket: str, stage: str) -> list[str]:
    """PUT every bronze file not yet in the stage. Returns the relative paths uploaded."""
    pending = sorted(set(s3_bronze_keys(s3, bucket)) - staged_files(cur, stage))
    with tempfile.TemporaryDirectory() as tmp:
        for rel in pending:
            local = Path(tmp) / rel
            local.parent.mkdir(parents=True, exist_ok=True)
            s3.download_file(bucket, BRONZE_PREFIX + rel, str(local))
            target = f"@{stage}/{Path(rel).parent.as_posix()}/"
            cur.execute(
                f"PUT 'file://{local.as_posix()}' {target} AUTO_COMPRESS=FALSE OVERWRITE=FALSE"
            )
            log.info("staged %s", rel)
    return pending


def snowflake_cursor() -> Any:
    """Key-pair connection as DBT_USER; every value comes from the environment."""
    import snowflake.connector  # imported lazily so unit tests don't need it

    conn = snowflake.connector.connect(
        account=os.environ["SNOWFLAKE_ACCOUNT"],
        user=os.environ["SNOWFLAKE_USER"],
        private_key_file=os.environ["SNOWFLAKE_PRIVATE_KEY_PATH"],
        role=os.environ.get("SNOWFLAKE_ROLE", "TRANSFORMER"),
        warehouse=os.environ.get("SNOWFLAKE_WAREHOUSE", "WH_XS"),
        database=os.environ.get("SNOWFLAKE_DATABASE", "FX"),
    )
    return conn.cursor()


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    db = os.environ.get("SNOWFLAKE_DATABASE", "FX")
    uploaded = sync_bronze(
        boto3.client("s3"), snowflake_cursor(), os.environ["S3_BUCKET"], f"{db}.RAW.BRONZE_STAGE"
    )
    print(f"staged {len(uploaded)} new file(s)")


if __name__ == "__main__":
    main()
