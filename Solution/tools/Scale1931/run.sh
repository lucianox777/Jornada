#!/usr/bin/env bash
# One job per (size, seed). One fresh evaluation cohort per profile.
set -euo pipefail
tool=tools/Scale1931
bin="$tool/bin/Release/net10.0/Scale1931.dll"
work="$RUNNER_TEMP/batch-$SIZE-$SEED"
out="$RUNNER_TEMP/results"
mkdir -p "$work" "$out"
model="$JORNADA_V9_E2E_PRIVATE_ROOT/selection/6655a82cdda7f46f95896ce0a9abe26cc17ff290665a8347adb1a13683ec68ee.operational.json"
cp "$JORNADA_V9_E2E_PRIVATE_ROOT/selection/winner-pin-receipt.json" "$out/"
dotnet "$bin" fixture "$model"
measure() {
    local profile=$1
    shift
    local root="$work/$profile"
    echo "$profile generation" >> "$out/stages.txt"
    /usr/bin/time -f 'generation elapsed=%e peakKiB=%M status=%x' -ao "$out/$profile.time" \
      dotnet run --no-build -c Release --project src/Jornada.Linkage.SyntheticCorpus.Parametrized -- generate \
      --reference-root "$PWD/data/reference/ibge-nomes-2022" --population-profile "$profile" \
      --birth-daily-source "$PWD/data/reference/synthetic-birth-sp/birth_daily_sp_projection2024_2026.json" \
      --error-profile clean --calibrator-config config/calibration/v9-synthetic-sampling.json \
      --train-percent 0 --validation-percent 100 --test-percent 0 \
      --people "$SIZE" --seed "$SEED" --out "$root" > "$work/$profile.log" || return 1
    cp "$root/generation-manifest.json" "$out/$profile.manifest.json" || return 1
    echo "$profile evaluation" >> "$out/stages.txt"
    /usr/bin/time -f 'evaluation elapsed=%e peakKiB=%M status=%x' -ao "$out/$profile.time" \
      dotnet "$bin" measure "$model" "$root" "$profile" "$SIZE" "$SEED" "$work/$profile.json" "$@" \
      | tee -a "$out/stages.txt" || return 1
    mv "$work/$profile.candidates.gz" "$work/$profile.sources.gz" "$work/$profile.json" "$out/" || return 1
    echo "$profile complete" >> "$out/stages.txt"
}
status=0
measure SP_DECADE_TWINS_V1 --g4 || status=1
case "$SIZE" in
    25000|100000|400000) measure demographic-primary || status=1 ;;
esac
exit "$status"
