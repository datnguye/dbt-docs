#!/usr/bin/env bash
# Rebuild tests/fixtures/tuva: the dbt 2.0 info schema of The Tuva Project
# (https://github.com/tuva-health/tuva, Apache-2.0) plus its standalone packages,
# built for real on DuckDB. It feeds the large-project demo (docs/site/tuva-demo.yml).
#
# Needs dbt Fusion on PATH (or DBT=/path/to/dbt), network access to Tuva's public
# seed bucket, ~2 GB of disk and ~6 minutes. WORK=<dir> keeps the checkout.
set -euo pipefail

REPO=$(cd "$(dirname "$0")/../../../.." && pwd)
DBT=${DBT:-$(command -v dbt)}
WORK=${WORK:-$(mktemp -d)}
TUVA_REF=871625a
OUT=$REPO/tests/fixtures/tuva

if [ ! -d "$WORK/tuva/.git" ]; then
  git clone -q https://github.com/tuva-health/tuva.git "$WORK/tuva"
fi
git -C "$WORK/tuva" checkout -q "$TUVA_REF"
cd "$WORK/tuva/integration_tests"

export DBT_PROFILES_DIR=$PWD/profiles/duckdb TUVA_DUCKDB_PATH=$WORK/tuva.duckdb DBT_LOG_FORMAT=text
"$DBT" deps

# Strict static analysis rejects DuckDB's implicit date/timestamp mixing: keep
# day-or-coarser date arithmetic a date, and cast the one union that disagrees.
cat > macros/duckdb__dateadd.sql <<'SQL'
{% macro duckdb__dateadd(datepart, interval, from_date_or_timestamp) %}
    cast({{ from_date_or_timestamp }} + ((interval '1 {{ datepart }}') * ({{ interval }})) as {{ 'date' if datepart | lower in ['day', 'week', 'month', 'quarter', 'year'] else 'timestamp' }})
{% endmacro %}
SQL
find dbt_packages/quality_measures/ -name quality_measures__int_cqm438_denominator_criteria2.sql -exec \
  perl -pi -e 's/cholesterol_(conditions|procedures|labs)\.evidence_date/cast(cholesterol_$1.evidence_date as date) as evidence_date/' {} +

"$DBT" seed --threads 4
"$DBT" build --generate-info-schema --static-analysis strict --threads 6 \
  --exclude resource_type:seed resource_type:unit_test

rm -r "$OUT/info_schema" 2>/dev/null || true
mkdir -p "$OUT"
cp -R target/info_schema "$OUT/info_schema"
cp "$WORK/tuva/LICENSE" "$OUT/LICENSE"
echo "Wrote $OUT ($(du -sh "$OUT" | cut -f1))"
