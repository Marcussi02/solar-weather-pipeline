# Solar Weather Pipeline (AWS Serverless)

[![CI](https://github.com/Marcussi02/solar-weather-pipeline/actions/workflows/ci.yml/badge.svg)](https://github.com/Marcussi02/solar-weather-pipeline/actions/workflows/ci.yml)

A serverless data pipeline on AWS that collects daily solar irradiance for five Malaysian cities, stores the raw data in an S3 data lake and writes solar-performance metrics to DynamoDB.

Built with **Python 3.12, AWS Lambda, EventBridge Scheduler, S3, DynamoDB, CloudWatch and AWS SAM**.

## Architecture

```
EventBridge Scheduler (daily 09:00 MYT)
          │
          ▼
   AWS Lambda (Python) ──► Open-Meteo API (free, no key)
          │
          ├──► S3   raw/date=YYYY-MM-DD/site=<id>.json   (raw data lake, Athena-ready)
          └──► DynamoDB  site_id + date → solar metrics
          │
   CloudWatch Logs + Error alarm
```

## What it calculates

| Metric | Meaning |
|---|---|
| `peak_sun_hours` | Daily irradiation in kWh/m², i.e. hours of "full sun" at 1 kW/m² |
| `est_yield_kwh_per_kwp` | Expected energy per kWp of installed PV (peak sun hours × 0.8 performance ratio) |
| `sunshine_hours`, `temp_max_c`, `precipitation_mm` | Weather context affecting output |

Sites: Kuala Lumpur, George Town (Penang), Johor Bahru, Kota Kinabalu, Kuching.

## Design choices

- **Serverless and pay-per-use.** Runs once a day for a few seconds, so it costs close to nothing.
- **Least-privilege IAM.** The function can only write to its own bucket and table.
- **Partial-failure tolerant.** One failing site doesn't stop the others, and the run only fails if every site fails.
- **Hive-style S3 partitions.** The layout (`date=.../site=...`) lets Athena or Glue query it directly.
- **Backfill support.** Invoke with `{"date": "2026-09-01"}` to reprocess any day.
- **No runtime dependencies.** It uses only the standard library plus boto3, which Lambda already provides.

## Run tests locally

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
pytest -v        # AWS is mocked with moto, no account needed
ruff check .
```

## Deploy to your AWS account

Prerequisites: an AWS account, the [AWS CLI](https://docs.aws.amazon.com/cli/) configured, and the [SAM CLI](https://docs.aws.amazon.com/serverless-application-model/latest/developerguide/install-sam-cli.html).

```bash
sam build
sam deploy --guided                       # first time; pick a region, e.g. ap-southeast-5 (Malaysia)
sam remote invoke IngestFunction --event '{"date": "2026-09-23"}'
```

Check the results in the DynamoDB console, or with:

```bash
aws dynamodb query --table-name <TableName> \
  --key-condition-expression "site_id = :s" \
  --expression-attribute-values '{":s":{"S":"kul"}}'
```

Tear it all down with `sam delete`.

## Roadmap

- [ ] Query the S3 data lake with Athena and a Glue crawler
- [ ] QuickSight or Grafana dashboard
- [ ] REST API (API Gateway + Lambda) to serve metrics
- [ ] Deploy through GitHub Actions using OIDC (no stored AWS keys)

## Data source

Weather data from [Open-Meteo](https://open-meteo.com/) (CC BY 4.0).

## License

[MIT](LICENSE) © 2026 Marcus Mah
