#!/usr/bin/env bash
# Use the common instrument with the complete tracked src tree of each admitted variant.
set -euo pipefail
[[ "$JORNADA_PAIRED_2011" == true && "$GITHUB_EVENT_NAME" == workflow_dispatch ]]
if [[ "${JORNADA_PAIRED_PROCESSOR:-false}" == true ]]; then
  case "$1" in
    1) variant=de571d975db03c079e0514f207a1e9d3a5dace9d
       tree=8a04a4ce6c0ba5943344101a5ab0810c401c792e ;;
    2) variant=0ddbd40dcbc45ced38e6e36ec68cd52376e0ae1f
       tree=4f0be7fc4c836867921b1966f17ca766514d805e ;;
    *) exit 2 ;;
  esac
  git diff --exit-code --quiet de571d975db03c079e0514f207a1e9d3a5dace9d HEAD -- database
else
  case "$1" in
    1) variant=82cb7bc0bbf46104029c07f31731c4451c7b9573
       tree=4dea8b8e09a83e3b3c3880d2fc5c4c89f8c4334e ;;
    2) variant=d5ac15e9c9be3f371246f65e2ea441448734d52d
       tree=8a04a4ce6c0ba5943344101a5ab0810c401c792e ;;
    *) exit 2 ;;
  esac
fi
[[ "$(git rev-parse "$variant:Solution/src")" == "$tree" ]]
git merge-base --is-ancestor "$variant" HEAD
git restore --source="$variant" --worktree -- src
git diff --exit-code --quiet "$variant" -- src
dotnet build Jornada.sln -c Release --no-incremental --no-restore
probe=tests/Jornada.Integration.Tests
dotnet build "$probe/Jornada.Integration.Tests.csproj" -c Release --no-restore --no-dependencies -p:IncrementalRankProbe=true
runner="src/Jornada.Linkage.Runner/bin/Release/net10.0/Jornada.Linkage.Runner.dll"
cmp "$runner" "$probe/bin/Release/net10.0/Jornada.Linkage.Runner.dll"
assembly=$(sha256sum "$runner" | cut -d' ' -f1)
store=Jornada.Operational.Sql.dll
cmp "src/Jornada.Processor.Worker/bin/Release/net10.0/$store" "$probe/bin/Release/net10.0/$store"
physical=$(sha256sum "src/Jornada.Processor.Worker/bin/Release/net10.0/$store" | cut -d' ' -f1)
printf '{"commit":"%s","tree":"%s","assembly":"%s","operationalSql":"%s"}\n' "$variant" "$tree" "$assembly" "$physical" > "$JORNADA_V9_E2E_PRIVATE_ROOT/paired-build-$1.json"
