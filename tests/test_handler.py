import json
from datetime import date, datetime, timedelta

import boto3
import pytest
from moto import mock_aws

from solar_pipeline import handler

BUCKET = "test-solar-raw"
TABLE = "test-solar-daily"

FAKE_PAYLOAD = {
    "daily": {
        "time": ["2026-09-23"],
        "shortwave_radiation_sum": [18.0],
        "sunshine_duration": [25200],
        "temperature_2m_max": [33.1],
        "precipitation_sum": [0.0],
    }
}


@pytest.fixture
def aws(monkeypatch):
    monkeypatch.setenv("AWS_DEFAULT_REGION", "ap-southeast-1")
    monkeypatch.setenv("AWS_ACCESS_KEY_ID", "testing")
    monkeypatch.setenv("AWS_SECRET_ACCESS_KEY", "testing")
    monkeypatch.setenv("BUCKET_NAME", BUCKET)
    monkeypatch.setenv("TABLE_NAME", TABLE)
    with mock_aws():
        boto3.client("s3").create_bucket(
            Bucket=BUCKET,
            CreateBucketConfiguration={"LocationConstraint": "ap-southeast-1"},
        )
        boto3.client("dynamodb").create_table(
            TableName=TABLE,
            KeySchema=[
                {"AttributeName": "site_id", "KeyType": "HASH"},
                {"AttributeName": "date", "KeyType": "RANGE"},
            ],
            AttributeDefinitions=[
                {"AttributeName": "site_id", "AttributeType": "S"},
                {"AttributeName": "date", "AttributeType": "S"},
            ],
            BillingMode="PAY_PER_REQUEST",
        )
        yield


def test_stores_raw_and_summary_for_every_site(aws, monkeypatch):
    monkeypatch.setattr(handler, "fetch_daily", lambda site, day: FAKE_PAYLOAD)

    result = handler.lambda_handler({"date": "2026-09-23"}, None)

    assert result["failed"] == []
    assert len(result["succeeded"]) == len(handler.SITES)

    obj = boto3.client("s3").get_object(Bucket=BUCKET, Key="raw/date=2026-09-23/site=kul.json")
    assert json.loads(obj["Body"].read()) == FAKE_PAYLOAD

    row = boto3.resource("dynamodb").Table(TABLE).get_item(
        Key={"site_id": "kul", "date": "2026-09-23"}
    )["Item"]
    assert row["site_name"] == "Kuala Lumpur"
    assert float(row["peak_sun_hours"]) == 5.0
    assert float(row["est_yield_kwh_per_kwp"]) == 4.0


def test_one_failing_site_does_not_stop_others(aws, monkeypatch):
    def flaky(site, day):
        if site.site_id == "pen":
            raise RuntimeError("API down")
        return FAKE_PAYLOAD

    monkeypatch.setattr(handler, "fetch_daily", flaky)
    result = handler.lambda_handler({"date": "2026-09-23"}, None)

    assert result["failed"] == ["pen"]
    assert "kul" in result["succeeded"]


def test_all_sites_failing_raises(aws, monkeypatch):
    def down(site, day):
        raise RuntimeError("API down")

    monkeypatch.setattr(handler, "fetch_daily", down)
    with pytest.raises(RuntimeError, match="all sites failed"):
        handler.lambda_handler({"date": "2026-09-23"}, None)


def test_explicit_date_is_used():
    assert handler.target_date({"date": "2026-01-02"}) == date(2026, 1, 2)


def test_defaults_to_yesterday_in_malaysia_time():
    expected = datetime.now(handler.MYT).date() - timedelta(days=1)
    assert handler.target_date({}) == expected
    assert handler.target_date(None) == expected
