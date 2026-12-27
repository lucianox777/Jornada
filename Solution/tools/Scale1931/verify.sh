#!/usr/bin/env bash
# Run from Solution. Only archived evidence, never the closed TEST corpus.
set -euo pipefail
root=${1:?archived evidence directory}
bin=tools/Scale1931/bin/Release/net10.0/Scale1931.dll
test "$(git rev-parse HEAD:Solution/src/Jornada.Linkage.Core)" = f43e2777c535b0e2c8bbb949fcddf3e28b14ece9
test "$(git rev-parse HEAD:Solution/src/Jornada.Contracts)" = 8ac81d1a8db21be4de242fc5e02d733382508595
test "$(git rev-parse HEAD:Solution/src/Jornada.Linkage.Parameters.Worker)" = 0744da0b624a0013d5b27e783f65f2cbe6048427
git diff --exit-code HEAD -- src/Jornada.{Contracts,Linkage.Core,Linkage.Parameters.Worker}
echo '270fd1bd6d5bc500e44200022e2bb7cb133d795402d47353720870ea3a4a7e51  tests/lower38/ExperimentalG4.cs' | sha256sum -c
dotnet "$bin" archive-proof "$root"
dotnet "$bin" validation "$root"
