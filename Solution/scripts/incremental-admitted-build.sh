#!/usr/bin/env bash
set -euo pipefail
test "$(git rev-parse HEAD:Solution/src)" = 2767e4ce2da2fd00c163ed7c2682ce79e67b1be2
python3 -m unittest discover -s tests/scripts -p 'test_*incremental*.py'
if [[ "$JORNADA_PAIRED_2011" == true ]]; then
  bash scripts/incremental-paired-build.sh 1
  exit 0
fi
dotnet build Jornada.sln -c Release --no-restore
dotnet build tests/Jornada.Integration.Tests/Jornada.Integration.Tests.csproj -c Release --no-restore --no-dependencies -p:IncrementalRankProbe=true
