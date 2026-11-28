import json

import boto3
import pytest
import responses
from moto import mock_aws

from extract.indicators import API_URL, bronze_key, extract_to_bronze

BUCKET = "test-bronze"
DS = "2026-11-27"
URL = API_URL.format(indicator="dolar", year=2026)


@pytest.fixture
def s3(monkeypatch):
    monkeypatch.setenv("AWS_DEFAULT_REGION", "us-east-2")
    monkeypatch.setenv("AWS_ACCESS_KEY_ID", "testing")
    monkeypatch.setenv("AWS_SECRET_ACCESS_KEY", "testing")
    with mock_aws():
        client = boto3.client("s3", region_name="us-east-2")
        client.create_bucket(
            Bucket=BUCKET, CreateBucketConfiguration={"LocationConstraint": "us-east-2"}
        )
        yield client


def _payload(serie):
    return {
        "codigo": "dolar",
        "nombre": "Dólar observado",
        "unidad_medida": "Pesos",
        "serie": serie,
    }


def _keys(client):
    return [o["Key"] for o in client.list_objects_v2(Bucket=BUCKET).get("Contents", [])]


@responses.activate
def test_valid_payload_lands_in_bronze(s3):
    body = _payload([{"fecha": "2026-11-27T03:00:00.000Z", "valor": 948.12}])
    responses.get(URL, json=body)

    key = extract_to_bronze("dolar", DS, bucket=BUCKET, s3_client=s3)

    assert key == "bronze/indicator=dolar/year=2026/dt=2026-11-27.json"
    stored = json.loads(s3.get_object(Bucket=BUCKET, Key=key)["Body"].read())
    assert stored == body


@responses.activate
def test_empty_series_is_rejected(s3):
    responses.get(URL, json=_payload([]))

    with pytest.raises(ValueError, match="1 error"):
        extract_to_bronze("dolar", DS, bucket=BUCKET, s3_client=s3)
    assert _keys(s3) == []


@responses.activate
def test_negative_value_is_rejected(s3):
    responses.get(URL, json=_payload([{"fecha": "2026-11-27T03:00:00.000Z", "valor": -1.0}]))

    with pytest.raises(ValueError, match="failed validation"):
        extract_to_bronze("dolar", DS, bucket=BUCKET, s3_client=s3)
    assert _keys(s3) == []


@responses.activate
def test_http_500_fails_the_task(s3):
    responses.get(URL, status=500)

    with pytest.raises(Exception, match="500"):
        extract_to_bronze("dolar", DS, bucket=BUCKET, s3_client=s3)
    assert _keys(s3) == []


def test_bronze_key_partitions_by_year():
    assert bronze_key("uf", "2025-01-02") == "bronze/indicator=uf/year=2025/dt=2025-01-02.json"
