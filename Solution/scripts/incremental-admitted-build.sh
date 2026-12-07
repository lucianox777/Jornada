#!/usr/bin/env bash
set -euo pipefail
test "$(git rev-parse HEAD:Solution/src)" = cd15cda528ed329f150d79d92cc6aac750ebc265
python3 -m unittest discover -s tests/scripts -p 'test_*incremental*.py'
if [[ "$JORNADA_PAIRED_2011" == true ]]; then
  bash scripts/incremental-paired-build.sh 1
  exit 0
fi
dotnet build Jornada.sln -c Release --no-restore
dotnet build tests/Jornada.Integration.Tests/Jornada.Integration.Tests.csproj -c Release --no-restore --no-dependencies -p:IncrementalRankProbe=true
