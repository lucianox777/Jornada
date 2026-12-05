#!/usr/bin/env bash
set -euo pipefail
test "$(git rev-parse HEAD:Solution/src)" = 4f0be7fc4c836867921b1966f17ca766514d805e
python3 -m unittest discover -s tests/scripts -p 'test_*incremental*.py'
if [[ "$JORNADA_PAIRED_2011" == true ]]; then
  bash scripts/incremental-paired-build.sh 1
  exit 0
fi
dotnet build Jornada.sln -c Release --no-restore
dotnet build tests/Jornada.Integration.Tests/Jornada.Integration.Tests.csproj -c Release --no-restore --no-dependencies -p:IncrementalRankProbe=true
