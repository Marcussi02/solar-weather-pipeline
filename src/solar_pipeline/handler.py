"""AWS Lambda entry point.

Runs daily (EventBridge schedule). For each site it:
  1. fetches yesterday's weather from Open-Meteo,
  2. stores the raw JSON in S3 (partitioned by date, ready for Athena),
  3. writes a solar summary row to DynamoDB.

Invoke manually with {"date": "YYYY-MM-DD"} to backfill a specific day.
"""

import json
import logging
import os
from datetime import date, datetime, timedelta, timezone

import boto3

from .metrics import summarise
from .sites import SITES, Site
from .weather import fetch_daily

logger = logging.getLogger()
logger.setLevel(logging.INFO)

MYT = timezone(timedelta(hours=8))


def target_date(event: dict | None) -> date:
    if event and event.get("date"):
        return date.fromisoformat(event["date"])
    return datetime.now(MYT).date() - timedelta(days=1)


def process_site(site: Site, day: date, s3, table, bucket: str) -> dict:
    payload = fetch_daily(site, day)

    key = f"raw/date={day.isoformat()}/site={site.site_id}.json"
    s3.put_object(
        Bucket=bucket,
        Key=key,
        Body=json.dumps(payload).encode(),
        ContentType="application/json",
    )

    summary = summarise(payload)
    item = {
        "site_id": site.site_id,
        "date": day.isoformat(),
        "site_name": site.name,
        "raw_s3_key": key,
        **{k: v for k, v in summary.items() if v is not None and k != "date"},
    }
    table.put_item(Item=item)
    return item


def lambda_handler(event, context):
    bucket = os.environ["BUCKET_NAME"]
    table = boto3.resource("dynamodb").Table(os.environ["TABLE_NAME"])
    s3 = boto3.client("s3")
    day = target_date(event)

    succeeded, failed = [], []
    for site in SITES:
        try:
            item = process_site(site, day, s3, table, bucket)
            succeeded.append(site.site_id)
            logger.info("stored %s %s psh=%s", site.site_id, day, item.get("peak_sun_hours"))
        except Exception:
            # One bad site should not stop the others.
            logger.exception("failed %s %s", site.site_id, day)
            failed.append(site.site_id)

    result = {"date": day.isoformat(), "succeeded": succeeded, "failed": failed}
    logger.info(json.dumps(result))
    if failed and not succeeded:
        raise RuntimeError(f"all sites failed for {day}")
    return result
