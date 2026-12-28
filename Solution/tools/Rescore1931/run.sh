#!/usr/bin/env bash
# Called from Solution. The only network input is one pinned synthetic release ZIP.
set -euo pipefail
i=$1
[[ "$i" =~ ^[0-9]$ ]]
size=$((25000 << (i / 2)))
seed=202612270$i
name=batch-$size-$seed.zip
tool=$PWD/tools/Rescore1931
bin=$tool/bin/Release/net10.0/Rescore1931.dll
work=$RUNNER_TEMP/input
out=$RUNNER_TEMP/results
mkdir "$work" "$out"
(
  cd "$work"
  curl --fail --silent --show-error --location --retry 3 --output "$name" \
    "https://github.com/lucianox777/Jornada/releases/download/dados-sinteticos-52206547812/$name"
  grep -F "  $name" "$tool/inputs.sha256" | sha256sum --check -
  unzip -q "$name"
  sha256sum --check SHA256SUMS
)
profile=SP_DECADE_TWINS_V1
bash "$tool/observations.sh" "$profile" "$size" "$seed" "$work/literals" > "$work/generation.log"
cd "$out"
echo "sha=$GITHUB_SHA run=$GITHUB_RUN_ID attempt=$GITHUB_RUN_ATTEMPT seed=$seed" > identity.txt
cp "$tool/inputs.sha256" .
args=("$work/$profile" "$work/literals/observacoes.csv")
if [[ "$i" == 8 ]]; then
  dotnet "$bin" select "${args[@]}"
else
  cd "$RUNNER_TEMP/selection"
  sha256sum --check SHA256SUMS
  grep -Fx "sha=$GITHUB_SHA run=$GITHUB_RUN_ID attempt=1 seed=2026122708" identity.txt
  cd "$out"
  dotnet "$bin" evaluate "${args[@]}" "$RUNNER_TEMP/selection/frozen.json"
fi
sha256sum -- * > "$work/output.sha256"
mv "$work/output.sha256" SHA256SUMS
