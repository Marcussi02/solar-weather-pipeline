# AGENTS.md

Daily serverless pipeline (AWS SAM): a Lambda pulls Open-Meteo irradiance for five Malaysian
sites, writes raw JSON to S3 (`raw/date=.../site=...`) and solar metrics to DynamoDB.

## Before you start

Restate the task in your own words: the goal, the expected output, what is out of scope, and
open questions. Wait for confirmation if anything is unclear.

## Commands

```bash
pip install -r requirements-dev.txt cfn-lint
ruff check .
pytest -v              # AWS is mocked with moto, no account needed
cfn-lint template.yaml
```

## Done means

- All three checks pass. CI runs the same ones.
- A metric change comes with a test in `tests/test_metrics.py` using a known input and a
  hand-checked expected value.
- Report what passed, what failed and what you did not test.

## Conventions

- Runtime code uses only the standard library and boto3. Do not add runtime dependencies.
- One failing site must not stop the others (see `handler.py`); keep that behaviour tested.
- IAM stays least-privilege: the function writes only to its own bucket and table.

## Needs a human

`sam deploy`, IAM changes and anything that adds AWS cost. Open a pull request; do not merge
it yourself.
