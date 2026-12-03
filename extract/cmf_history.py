"""Backfill past years from the CMF Bancos API (api.cmfchile.cl) into S3 bronze.

mindicador.cl's full-year endpoints for past years proved unreliable (HTTP 500s, timeouts and
dropped connections on every attempt), so history comes from the regulator's API instead.
Each payload is reshaped into the mindicador format, so data quality gate #1 (Pydantic),
the bronze layout, the load and every dbt model stay unchanged. TPM is not published by CMF.

The API key is read from the CMF_API_KEY environment variable and never logged.
"""

from __future__ import annotations

import argparse
import json
import logging
import os
from typing import Any

import boto3
import requests

from extract.indicators import bronze_key, validate

CMF_URL = "https://api.cmfchile.cl/api-sbifv3/recursos_api/{resource}/{year}"
TIMEOUT_S = 60
# indicator -> (CMF resource, JSON list key, display name as published by mindicador.cl)
RESOURCES: dict[str, tuple[str, str, str]] = {
    "uf": ("uf", "UFs", "Unidad de fomento (UF)"),
    "dolar": ("dolar", "Dolares", "Dólar observado"),
    "euro": ("euro", "Euros", "Euro"),
    "utm": ("utm", "UTMs", "Unidad Tributaria Mensual (UTM)"),
}

log = logging.getLogger(__name__)


def parse_valor(text: str) -> float:
    """CMF publishes Chilean number formatting: '38.416,69' -> 38416.69."""
    return float(text.strip().replace(".", "").replace(",", "."))


def fetch_cmf(indicator: str, year: int, api_key: str) -> dict[str, Any]:
    """GET one indicator-year from CMF and reshape it into a mindicador-style payload."""
    resource, list_key, name = RESOURCES[indicator]
    resp = requests.get(
        CMF_URL.format(resource=resource, year=year),
        params={"apikey": api_key, "formato": "json"},
        timeout=TIMEOUT_S,
    )
    if resp.status_code != 200:
        # raise_for_status() would put the full URL (with the API key) in the message
        raise RuntimeError(f"CMF {resource}/{year}: HTTP {resp.status_code}")
    body = resp.json()
    if list_key not in body:
        raise RuntimeError(f"CMF {resource}/{year}: {body.get('Mensaje', 'unexpected response')}")
    return {
        "codigo": indicator,
        "nombre": name,
        "unidad_medida": "Pesos",
        "fuente": "api.cmfchile.cl",
        "serie": [{"fecha": p["Fecha"], "valor": parse_valor(p["Valor"])} for p in body[list_key]],
    }


def backfill_to_bronze(
    indicator: str,
    year: int,
    api_key: str | None = None,
    bucket: str | None = None,
    s3_client: Any | None = None,
) -> str:
    """Fetch, validate (gate #1) and land one past indicator-year. Returns the S3 key."""
    if indicator not in RESOURCES:
        raise ValueError(f"CMF does not publish {indicator}")
    api_key = api_key or os.environ["CMF_API_KEY"]
    bucket = bucket or os.environ["S3_BUCKET"]
    s3 = s3_client or boto3.client("s3")

    raw = fetch_cmf(indicator, year, api_key)
    payload = validate(indicator, raw)

    key = bronze_key(indicator, f"{year}-12-31")
    s3.put_object(
        Bucket=bucket,
        Key=key,
        Body=json.dumps(raw, ensure_ascii=False).encode("utf-8"),
        ContentType="application/json",
    )
    log.info(
        "landed %s CMF points for %s %s at s3://%s/%s",
        len(payload.serie),
        indicator,
        year,
        bucket,
        key,
    )
    return key


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Backfill past years from the CMF API to S3 bronze."
    )
    parser.add_argument("--year", type=int, action="append", required=True)
    parser.add_argument("--indicator", choices=sorted(RESOURCES), action="append")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    for year in args.year:
        for ind in args.indicator or list(RESOURCES):
            print(backfill_to_bronze(ind, year))


if __name__ == "__main__":
    main()
