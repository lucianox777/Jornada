#!/usr/bin/env bash
# Reconstruct only the literal complete-link guard keys. Never build a new candidate graph.
set -euo pipefail
profile=$1 size=$2 seed=$3 root=$4
dotnet run --no-build -c Release --project src/Jornada.Linkage.SyntheticCorpus.Parametrized -- generate \
    --reference-root "$PWD/data/reference/ibge-nomes-2022" --population-profile "$profile" \
    --birth-daily-source "$PWD/data/reference/synthetic-birth-sp/birth_daily_sp_projection2024_2026.json" \
    --error-profile clean --calibrator-config config/calibration/v9-synthetic-sampling.json \
    --train-percent 0 --validation-percent 100 --test-percent 0 \
    --people "$size" --seed "$seed" --out "$root"
