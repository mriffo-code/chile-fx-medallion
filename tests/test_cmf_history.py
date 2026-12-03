import json

import boto3
import pytest
import responses
from moto import mock_aws

from extract.cmf_history import CMF_URL, backfill_to_bronze, fetch_cmf, parse_valor

BUCKET = "test-bronze"
KEY = "fake-key-123"
URL = CMF_URL.format(resource="dolar", year=2024)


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


def test_parse_valor_chilean_format():
    assert parse_valor("38.416,69") == 38416.69
    assert parse_valor(" 937,41 ") == 937.41


@responses.activate
def test_valid_year_lands_mindicador_shaped_payload(s3):
    responses.get(
        URL,
        json={
            "Dolares": [
                {"Valor": "877,12", "Fecha": "2024-01-02"},
                {"Valor": "1.020,50", "Fecha": "2024-12-30"},
            ]
        },
    )
    key = backfill_to_bronze("dolar", 2024, api_key=KEY, bucket=BUCKET, s3_client=s3)
    assert key == "bronze/indicator=dolar/year=2024/dt=2024-12-31.json"
    body = json.loads(s3.get_object(Bucket=BUCKET, Key=key)["Body"].read())
    assert body["codigo"] == "dolar" and body["nombre"] == "Dólar observado"
    assert body["serie"] == [
        {"fecha": "2024-01-02", "valor": 877.12},
        {"fecha": "2024-12-30", "valor": 1020.5},
    ]


@responses.activate
def test_negative_value_is_rejected_by_gate(s3):
    responses.get(URL, json={"Dolares": [{"Valor": "-1,00", "Fecha": "2024-01-02"}]})
    with pytest.raises(ValueError, match="failed validation"):
        backfill_to_bronze("dolar", 2024, api_key=KEY, bucket=BUCKET, s3_client=s3)
    assert "Contents" not in s3.list_objects_v2(Bucket=BUCKET)


@responses.activate
def test_api_error_message_never_contains_key():
    responses.get(URL, status=500)
    with pytest.raises(RuntimeError) as exc:
        fetch_cmf("dolar", 2024, KEY)
    assert KEY not in str(exc.value) and "HTTP 500" in str(exc.value)


@responses.activate
def test_invalid_key_response_is_reported():
    responses.get(URL, json={"CodigoHTTP": 401, "Mensaje": "API Key no valida"})
    with pytest.raises(RuntimeError, match="API Key no valida"):
        fetch_cmf("dolar", 2024, KEY)


def test_tpm_is_not_available():
    with pytest.raises(ValueError, match="does not publish"):
        backfill_to_bronze("tpm", 2024, api_key=KEY, bucket=BUCKET, s3_client=object())
