# Evidências agregadas do microperfil #38 — 13/12/2026

Documentação estática de engenharia B. [Recibo exato autenticado](Microperfil_38_Recibo_Hospedado_20261213.txt); [resultado e limitações](Microperfil_Snapshot_38_20261213.md). Sem dados privados ou execução científica.

## Autenticação do recibo

```json
{
  "runId": 49079245118,
  "runAttempt": 1,
  "sourceSha": "f563e3e9437118a357114d0ffa7974931f182cda",
  "artifactId": 16661766164,
  "envelopeSha256": "0a86cddef136ed496bffe463621344a7650b9dc36a02143d01c0ea15e01bc0da",
  "receiptSha256": "a15b289bef18625334cfb2d11a868a2488ba92aae7746ba9d3c2382f54ddda68",
  "instrumentSha256": "243774c93440266c1cd8adabdd0fa5a0e6e59961aeb44d97ffe6dbfccad98bd0",
  "closedSchemaVerified": true,
  "privateSnapshotAccessed": false,
  "runnerHosted": true,
  "attemptRunnerSeconds": 10,
  "reservationClosedSeconds": 900,
  "unusedReservationReleasedSeconds": 890,
  "measurementAP5Seconds": 0,
  "diagnosticsRunId": 49077194469,
  "diagnosticsArtifactId": 16659854040,
  "diagnosticsEnvelopeSha256": "24f30c5ca9eebef2c7b0aaec96a746f82b5e6e885a68160d85eee1566fc17e0b"
}
```

## Tempos finais do job (resolução de um segundo)

```json
{
  "runId": 49079245118,
  "attempt": 1,
  "sourceSha": "f563e3e9437118a357114d0ffa7974931f182cda",
  "jobSeconds": 10,
  "steps": [
    {
      "number": 1,
      "name": "Set up job",
      "conclusion": "success",
      "seconds": 1.0
    },
    {
      "number": 2,
      "name": "Checkout protected source",
      "conclusion": "success",
      "seconds": 5.0
    },
    {
      "number": 3,
      "name": "Record actual job start and unique global deadline",
      "conclusion": "failure",
      "seconds": 0.0
    },
    {
      "number": 4,
      "name": "Validate snapshots only under private custody",
      "conclusion": "skipped",
      "seconds": null
    },
    {
      "number": 5,
      "name": "Independent bounded cleanup fallback",
      "conclusion": "success",
      "seconds": 1.0
    },
    {
      "number": 6,
      "name": "Verify the closed public receipt before upload",
      "conclusion": "success",
      "seconds": 0.0
    },
    {
      "number": 7,
      "name": "Upload closed metadata receipt only",
      "conclusion": "success",
      "seconds": 1.0
    },
    {
      "number": 14,
      "name": "Post Checkout protected source",
      "conclusion": "success",
      "seconds": 0.0
    },
    {
      "number": 15,
      "name": "Complete job",
      "conclusion": "success",
      "seconds": 0.0
    }
  ],
  "timingResolutionSeconds": 1
}
```

## Contraprovas locais, sem acesso à custódia

```json
{
  "tests": [
    {
      "case": "checkout-missing",
      "expectedCode": "AUTHENTICATION_FAILED",
      "observedCode": "AUTHENTICATION_FAILED",
      "testPassed": true,
      "scope": "LOCAL_MOCKED_JOB_METADATA_NO_CUSTODY",
      "inference": "Reproduces possible code paths; does not identify the actual transient API response."
    },
    {
      "case": "checkout-dates-missing",
      "expectedCode": "AUTHENTICATION_FAILED",
      "observedCode": "AUTHENTICATION_FAILED",
      "testPassed": true,
      "scope": "LOCAL_MOCKED_JOB_METADATA_NO_CUSTODY",
      "inference": "Reproduces possible code paths; does not identify the actual transient API response."
    },
    {
      "case": "complete-metadata",
      "expectedCode": null,
      "observedCode": null,
      "testPassed": true,
      "scope": "LOCAL_MOCKED_JOB_METADATA_NO_CUSTODY",
      "inference": "Reproduces possible code paths; does not identify the actual transient API response."
    }
  ],
  "total": 3,
  "passed": 3,
  "scientificExecution": false
}
```

## Inventário paginado de preparo/CI, parcial ao histórico global

```json
{
  "scope": "PREPARATION_CI_B_ONLY",
  "windowStartUtc": "2026-12-13T05:26:17Z",
  "observedUtc": "2026-12-13T06:56:55.501411+00:00",
  "partialHistoricalInventory": true,
  "excludedScheduledWatchdogs": true,
  "runnerSeconds": 18640,
  "capSeconds": 21600,
  "remainingSeconds": 2960,
  "separateSingleMicroprofileReservationSeconds": 900,
  "measurementAP5Seconds": 0,
  "runs": [
    {
      "id": 49077194590,
      "name": "jornada-ci-watchdog",
      "head_sha": "f563e3e9437118a357114d0ffa7974931f182cda",
      "event": "workflow_run",
      "run_attempt": 1,
      "status": "completed",
      "conclusion": "skipped",
      "seconds": 0
    },
    {
      "id": 49077194469,
      "name": "jornada-ci-diagnostics",
      "head_sha": "f563e3e9437118a357114d0ffa7974931f182cda",
      "event": "workflow_run",
      "run_attempt": 1,
      "status": "completed",
      "conclusion": "success",
      "seconds": 13.0
    },
    {
      "id": 49076105424,
      "name": "jornada-pr-required-fast",
      "head_sha": "f563e3e9437118a357114d0ffa7974931f182cda",
      "event": "push",
      "run_attempt": 1,
      "status": "completed",
      "conclusion": "success",
      "seconds": 208.0
    },
    {
      "id": 49076105413,
      "name": "v9-mu-seed42-technical-regression",
      "head_sha": "f563e3e9437118a357114d0ffa7974931f182cda",
      "event": "push",
      "run_attempt": 1,
      "status": "completed",
      "conclusion": "success",
      "seconds": 345.0
    },
    {
      "id": 49076105378,
      "name": "v9-v3-direct-physical",
      "head_sha": "f563e3e9437118a357114d0ffa7974931f182cda",
      "event": "push",
      "run_attempt": 1,
      "status": "completed",
      "conclusion": "success",
      "seconds": 384.0
    },
    {
      "id": 49076105326,
      "name": "v9-mu-tf0-controlled-same-frame",
      "head_sha": "f563e3e9437118a357114d0ffa7974931f182cda",
      "event": "push",
      "run_attempt": 1,
      "status": "completed",
      "conclusion": "success",
      "seconds": 379.0
    },
    {
      "id": 49076105383,
      "name": "v9-physical-seed42-probe",
      "head_sha": "f563e3e9437118a357114d0ffa7974931f182cda",
      "event": "push",
      "run_attempt": 1,
      "status": "completed",
      "conclusion": "success",
      "seconds": 450.0
    },
    {
      "id": 49076105331,
      "name": "v9-v3-broad-train-regression",
      "head_sha": "f563e3e9437118a357114d0ffa7974931f182cda",
      "event": "push",
      "run_attempt": 1,
      "status": "completed",
      "conclusion": "success",
      "seconds": 5881.0
    },
    {
      "id": 49076105375,
      "name": "v9-v3-surname-dependence-plan",
      "head_sha": "f563e3e9437118a357114d0ffa7974931f182cda",
      "event": "push",
      "run_attempt": 1,
      "status": "completed",
      "conclusion": "success",
      "seconds": 1063.0
    },
    {
      "id": 49076105454,
      "name": "jornada-ci",
      "head_sha": "f563e3e9437118a357114d0ffa7974931f182cda",
      "event": "push",
      "run_attempt": 1,
      "status": "completed",
      "conclusion": "success",
      "seconds": 2665.0
    },
    {
      "id": 49076020374,
      "name": "jornada-ci-diagnostics",
      "head_sha": "b0c91a8089b4756d1d5afd6af22cc03f4a848134",
      "event": "workflow_run",
      "run_attempt": 1,
      "status": "completed",
      "conclusion": "success",
      "seconds": 10.0
    },
    {
      "id": 49076020363,
      "name": "jornada-ci-watchdog",
      "head_sha": "b0c91a8089b4756d1d5afd6af22cc03f4a848134",
      "event": "workflow_run",
      "run_attempt": 1,
      "status": "completed",
      "conclusion": "skipped",
      "seconds": 0
    },
    {
      "id": 49074966698,
      "name": "jornada-ci-diagnostics",
      "head_sha": "b0c91a8089b4756d1d5afd6af22cc03f4a848134",
      "event": "workflow_run",
      "run_attempt": 1,
      "status": "completed",
      "conclusion": "success",
      "seconds": 13.0
    },
    {
      "id": 49074966685,
      "name": "jornada-ci-watchdog",
      "head_sha": "b0c91a8089b4756d1d5afd6af22cc03f4a848134",
      "event": "workflow_run",
      "run_attempt": 1,
      "status": "completed",
      "conclusion": "skipped",
      "seconds": 0
    },
    {
      "id": 49074553399,
      "name": "V9 winner 38 custody renewal",
      "head_sha": "e39b40b99c1cead637988de0dd2691ec8d6a60d5",
      "event": "pull_request",
      "run_attempt": 1,
      "status": "completed",
      "conclusion": "skipped",
      "seconds": 0
    },
    {
      "id": 49074553295,
      "name": "jornada-pr-required-fast",
      "head_sha": "e39b40b99c1cead637988de0dd2691ec8d6a60d5",
      "event": "pull_request",
      "run_attempt": 1,
      "status": "completed",
      "conclusion": "success",
      "seconds": 246.0
    },
    {
      "id": 49074184906,
      "name": "jornada-ci",
      "head_sha": "7d5e908d0c2e9f7c136296c3fd41bf178d5b501e",
      "event": "workflow_dispatch",
      "run_attempt": 1,
      "status": "completed",
      "conclusion": "success",
      "seconds": 3267.0
    },
    {
      "id": 49074135750,
      "name": "V9 winner 38 custody renewal",
      "head_sha": "7d5e908d0c2e9f7c136296c3fd41bf178d5b501e",
      "event": "pull_request",
      "run_attempt": 1,
      "status": "completed",
      "conclusion": "skipped",
      "seconds": 0
    },
    {
      "id": 49074135710,
      "name": "jornada-pr-required-fast",
      "head_sha": "7d5e908d0c2e9f7c136296c3fd41bf178d5b501e",
      "event": "pull_request",
      "run_attempt": 1,
      "status": "completed",
      "conclusion": "success",
      "seconds": 234.0
    },
    {
      "id": 49073915661,
      "name": "V9 winner 38 custody renewal",
      "head_sha": "a6768cf02d7a7e86450a2878b7aedf684adf9fc1",
      "event": "pull_request",
      "run_attempt": 1,
      "status": "completed",
      "conclusion": "skipped",
      "seconds": 0
    },
    {
      "id": 49073915646,
      "name": "jornada-pr-required-fast",
      "head_sha": "a6768cf02d7a7e86450a2878b7aedf684adf9fc1",
      "event": "pull_request",
      "run_attempt": 1,
      "status": "completed",
      "conclusion": "failure",
      "seconds": 229.0
    },
    {
      "id": 49073913853,
      "name": "jornada-ci",
      "head_sha": "a6768cf02d7a7e86450a2878b7aedf684adf9fc1",
      "event": "workflow_dispatch",
      "run_attempt": 1,
      "status": "completed",
      "conclusion": "success",
      "seconds": 3253.0
    }
  ]
}
```
