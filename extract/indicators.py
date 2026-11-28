"""Extract Chilean indicators from mindicador.cl into S3 bronze.

Data quality gate #1: every payload is validated with Pydantic before it lands.
Invalid data raises and fails the task -- junk never reaches bronze.
This module knows nothing about the warehouse.
"""

from __future__ import annotations

import argparse
import json
import logging
import os
from datetime import date
from typing import Any

import boto3
import requests
from pydantic import BaseModel, Field, ValidationError

API_URL = "https://mindicador.cl/api/{indicator}/{year}"
INDICATORS: tuple[str, ...] = ("uf", "dolar", "euro", "utm", "tpm")
TIMEOUT_S = 30

log = logging.getLogger(__name__)


class Point(BaseModel):
    fecha: str
    valor: float = Field(gt=0)


class Payload(BaseModel):
    codigo: str
    nombre: str | None = None
    unidad_medida: str | None = None
    serie: list[Point] = Field(min_length=1)


def fetch(indicator: str, year: int) -> dict[str, Any]:
    """GET one indicator-year from the API. Raises on HTTP errors."""
    resp = requests.get(API_URL.format(indicator=indicator, year=year), timeout=TIMEOUT_S)
    resp.raise_for_status()
    return resp.json()


def validate(indicator: str, raw: dict[str, Any]) -> Payload:
    """Quality gate: raise ValueError (with the error count) if the payload is invalid."""
    try:
        return Payload.model_validate(raw)
    except ValidationError as exc:
        raise ValueError(
            f"{indicator}: payload failed validation with {exc.error_count()} error(s)"
        ) from exc


def bronze_key(indicator: str, ds: str) -> str:
    year = date.fromisoformat(ds).year
    return f"bronze/indicator={indicator}/year={year}/dt={ds}.json"


def extract_to_bronze(
    indicator: str,
    ds: str,
    bucket: str | None = None,
    s3_client: Any | None = None,
) -> str:
    """Fetch, validate and land one indicator for the year of `ds`. Returns the S3 key."""
    if indicator not in INDICATORS:
        raise ValueError(f"unknown indicator: {indicator}")
    bucket = bucket or os.environ["S3_BUCKET"]
    s3 = s3_client or boto3.client("s3")

    raw = fetch(indicator, date.fromisoformat(ds).year)
    payload = validate(indicator, raw)

    key = bronze_key(indicator, ds)
    s3.put_object(
        Bucket=bucket,
        Key=key,
        Body=json.dumps(raw, ensure_ascii=False).encode("utf-8"),
        ContentType="application/json",
    )
    log.info("landed %s points for %s at s3://%s/%s", len(payload.serie), indicator, bucket, key)
    return key


def main() -> None:
    parser = argparse.ArgumentParser(description="Extract indicators to S3 bronze.")
    parser.add_argument("--ds", default=date.today().isoformat(), help="YYYY-MM-DD")
    parser.add_argument("--indicator", choices=INDICATORS, action="append")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    for ind in args.indicator or INDICATORS:
        print(extract_to_bronze(ind, args.ds))


if __name__ == "__main__":
    main()
