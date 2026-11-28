import boto3
import pytest
from moto import mock_aws

from load.s3_to_stage import stage_relative, sync_bronze

BUCKET = "test-bronze"
STAGE = "FX.RAW.BRONZE_STAGE"


class FakeCursor:
    def __init__(self, listed):
        self.listed = listed
        self.sql: list[str] = []

    def execute(self, sql):
        self.sql.append(sql)

    def fetchall(self):
        return [(name,) for name in self.listed]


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
        for ind in ("uf", "dolar"):
            key = f"bronze/indicator={ind}/year=2026/dt=2026-11-27.json"
            client.put_object(Bucket=BUCKET, Key=key, Body=b"{}")
        yield client


def test_only_new_files_are_put(s3):
    cur = FakeCursor(listed=["bronze_stage/indicator=uf/year=2026/dt=2026-11-27.json"])

    uploaded = sync_bronze(s3, cur, BUCKET, STAGE)

    assert uploaded == ["indicator=dolar/year=2026/dt=2026-11-27.json"]
    puts = [s for s in cur.sql if s.startswith("PUT")]
    assert len(puts) == 1
    assert f"@{STAGE}/indicator=dolar/year=2026/ " in puts[0]
    assert "AUTO_COMPRESS=FALSE" in puts[0]


def test_nothing_to_do_when_stage_is_current(s3):
    cur = FakeCursor(
        listed=[
            "bronze_stage/indicator=uf/year=2026/dt=2026-11-27.json",
            "bronze_stage/indicator=dolar/year=2026/dt=2026-11-27.json",
        ]
    )
    assert sync_bronze(s3, cur, BUCKET, STAGE) == []
    assert cur.sql == [f"LIST @{STAGE}"]


def test_stage_relative_strips_stage_name():
    assert stage_relative("bronze_stage/indicator=uf/x.json") == "indicator=uf/x.json"
