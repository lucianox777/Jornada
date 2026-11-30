param(
    [switch]$AllowSharedDatabaseReset,
    [switch]$VerifyLinkageRunner,
    [switch]$Dt05CpfLate,
    [switch]$Dt05HistoricalReplay,
    [switch]$AllowSyntheticReset
)

$ErrorActionPreference = 'Stop'
$Root = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$DefaultEnvFile = Join-Path $Root '.env'
$EnvFile = if ([string]::IsNullOrWhiteSpace($env:JORNADA_LOCAL_ENV_FILE)) { $DefaultEnvFile } else { [IO.Path]::GetFullPath($env:JORNADA_LOCAL_ENV_FILE) }
$Example = Join-Path $Root '.env.example'
$ApiUrl = if ($env:JORNADA_E2E_API_URL) { $env:JORNADA_E2E_API_URL.TrimEnd('/') } else { 'http://127.0.0.1:5088' }
$Out = Join-Path $Root '.local/e2e'
$ProcessStartupGraceSeconds = if ($env:JORNADA_E2E_PROCESS_STARTUP_GRACE_SECONDS) { [int]$env:JORNADA_E2E_PROCESS_STARTUP_GRACE_SECONDS } else { 5 }
if ($ProcessStartupGraceSeconds -lt 0 -or $ProcessStartupGraceSeconds -gt 60) { throw 'JORNADA_E2E_PROCESS_STARTUP_GRACE_SECONDS deve estar entre 0 e 60.' }

foreach ($cmd in @('docker','dotnet','curl.exe','python')) {
    if (-not (Get-Command $cmd -ErrorAction SilentlyContinue)) { throw "Comando '$cmd' não encontrado no PATH." }
}
if (-not (Test-Path -LiteralPath $EnvFile -PathType Leaf)) {
    if (-not [string]::IsNullOrWhiteSpace($env:JORNADA_LOCAL_ENV_FILE)) { throw "JORNADA_LOCAL_ENV_FILE aponta para arquivo inexistente: $EnvFile" }
    & python (Join-Path $PSScriptRoot 'local_env_bootstrap.py') --check-docker-volume
    if ($LASTEXITCODE -ne 0) { throw 'Bootstrap seguro do .env falhou.' }
}
$vars = @{}
Get-Content $EnvFile | ForEach-Object {
    $line = $_.Trim()
    if ($line -and -not $line.StartsWith('#') -and $line.Contains('=')) {
        $p = $line.Split('=',2); $vars[$p[0].Trim()] = $p[1]
    }
}
$password = $vars['JORNADA_SQL_SA_PASSWORD']; if ([string]::IsNullOrWhiteSpace($password)) { throw 'JORNADA_SQL_SA_PASSWORD não definido.' }
$port = if ($vars['JORNADA_SQL_PORT']) { $vars['JORNADA_SQL_PORT'] } else { '14333' }
$sharedDb = if ($vars['JORNADA_SQL_DATABASE']) { $vars['JORNADA_SQL_DATABASE'] } else { 'JornadaLocal' }
if ($VerifyLinkageRunner -and $AllowSharedDatabaseReset) { throw 'VerifyLinkageRunner exige banco isolado.' }
if ($Dt05HistoricalReplay -and -not $Dt05CpfLate) { throw 'DT-05 replay histórico exige também -Dt05CpfLate para produzir a fonte congelada.' }
if ($Dt05CpfLate -and (-not $VerifyLinkageRunner -or -not $AllowSyntheticReset)) {
    throw 'DT-05 requer -VerifyLinkageRunner e -AllowSyntheticReset explícitos.'
}
if ($AllowSyntheticReset -and -not $Dt05CpfLate) { throw '-AllowSyntheticReset só é válido para -Dt05CpfLate.' }
if ($Dt05CpfLate -and $vars['JORNADA_SQL_DATABASE'] -ne 'JornadaSyntheticDev') {
    throw 'DT-05 exige arquivo .env sintético isolado com JORNADA_SQL_DATABASE=JornadaSyntheticDev.'
}
if ($Dt05CpfLate -and $env:JORNADA_SQL_DATABASE_OVERRIDE -and $env:JORNADA_SQL_DATABASE_OVERRIDE -ne 'JornadaSyntheticDev') {
    throw 'DT-05 recusou JORNADA_SQL_DATABASE_OVERRIDE fora de JornadaSyntheticDev.'
}
$usesIsolatedDatabase = -not $AllowSharedDatabaseReset
$db = if ($Dt05CpfLate) { 'JornadaSyntheticDev' } elseif ($usesIsolatedDatabase) { 'JornadaE2E' } else { $sharedDb }

New-Item -ItemType Directory -Force $Out | Out-Null
foreach ($name in @('bronze','staging','packages')) {
    $path = Join-Path $Out $name
    if (Test-Path $path) { Remove-Item -Recurse -Force $path }
    New-Item -ItemType Directory -Force $path | Out-Null
}

function Get-LogTail([string]$path,[int]$lines=40) {
    if (-not (Test-Path $path)) { return '<sem log>' }
    return ((Get-Content -Encoding UTF8 $path -Tail $lines -ErrorAction SilentlyContinue) -join [Environment]::NewLine)
}

function Write-Utf8NoBom([string]$path,[string]$content) {
    [System.IO.File]::WriteAllText($path, $content, (New-Object System.Text.UTF8Encoding($false)))
}

function Start-BackgroundDotnet {
    param(
        [Parameter(Mandatory = $true)][string[]]$ArgumentList,
        [Parameter(Mandatory = $true)][string]$StdOut,
        [Parameter(Mandatory = $true)][string]$StdErr
    )

    $start = @{
        FilePath = 'dotnet'
        WorkingDirectory = $Root
        ArgumentList = $ArgumentList
        RedirectStandardOutput = $StdOut
        RedirectStandardError = $StdErr
        PassThru = $true
    }
    if ($env:OS -eq 'Windows_NT') {
        $start.WindowStyle = 'Hidden'
    }
    return Start-Process @start
}

if ($usesIsolatedDatabase) {
    Write-Host "E2E usando banco isolado: $db"
    & (Join-Path $PSScriptRoot 'local-db.ps1') -Action reset -NoSyntheticCorpus -DatabaseName $db
}
else {
    Write-Warning "E2E autorizado a resetar o banco compartilhado: $db"
    & (Join-Path $PSScriptRoot 'local-db.ps1') -Action reset -DatabaseName $db
}
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

$conn = "Server=localhost,$port;Database=$db;User Id=sa;Password=$password;TrustServerCertificate=true;Encrypt=false"
$env:ConnectionStrings__Jornada = $conn
$env:ASPNETCORE_ENVIRONMENT = 'Development'
$env:DOTNET_ENVIRONMENT = 'Development'
$env:ASPNETCORE_URLS = $ApiUrl
$env:BronzeStorage__Provider = 'FileSystem'
$env:BronzeStorage__RootPath = (Join-Path $Out 'bronze')
$env:IngestionStaging__RootPath = (Join-Path $Out 'staging')
$env:Processor__PollingMilliseconds = '100'
if ($Dt05HistoricalReplay) { $env:LinkageReplay__CaptureBronzeSources = 'true' }

Push-Location $Root
try {
    dotnet restore Jornada.sln
    if ($LASTEXITCODE -ne 0) { throw 'dotnet restore falhou.' }
    dotnet build Jornada.sln --configuration Release --no-restore -warnaserror
    if ($LASTEXITCODE -ne 0) { throw 'dotnet build falhou.' }
} finally { Pop-Location }

$api = $null; $worker = $null; $stagedSehab = $null
try {
    # Apenas E2E DEV: os schemas SEHAB permanecem como fixtures externas de teste,
    # fora da configuração operacional da Jornada. Disponibilizá-los temporariamente,
    # verificar seus hashes e removê-los após o ensaio.
    $supportContracts = [IO.Path]::GetFullPath(
        (Join-Path $Root 'tests/fixtures/external-contracts/gestores/SEHAB'))
    $targetContracts = Join-Path $Root 'config/contracts/gestores/SEHAB'
    if (-not (Test-Path -LiteralPath $supportContracts -PathType Container)) {
        throw "E2E: contratos externos SEHAB não encontrados na fixture externa de teste: $supportContracts"
    }
    if (Test-Path -LiteralPath $targetContracts) {
        $supportFiles = Get-ChildItem -LiteralPath $supportContracts -File -Recurse
        foreach ($source in $supportFiles) {
            $relative = [IO.Path]::GetRelativePath($supportContracts, $source.FullName)
            $target = Join-Path $targetContracts $relative
            if (-not (Test-Path -LiteralPath $target -PathType Leaf) -or
                (Get-FileHash -LiteralPath $source.FullName -Algorithm SHA256).Hash -ne
                (Get-FileHash -LiteralPath $target -Algorithm SHA256).Hash) {
                throw "E2E: cópia runtime SEHAB diverge da fixture externa: $relative"
            }
        }
    } else {
        $stagedSehab = $targetContracts
        Copy-Item -LiteralPath $supportContracts -Destination $targetContracts -Recurse
    }
    foreach ($relative in @('pessoa/v1/pessoa.schema.json')) {
        $sourceHash = (Get-FileHash -LiteralPath (Join-Path $supportContracts $relative) -Algorithm SHA256).Hash
        $stagedHash = (Get-FileHash -LiteralPath (Join-Path $targetContracts $relative) -Algorithm SHA256).Hash
        if ($sourceHash -ne $stagedHash) {
            throw "E2E: contrato SEHAB externo divergiu do staging temporário: $relative"
        }
    }
    $apiLog = Join-Path $Out 'api.log'
    $apiErrLog = Join-Path $Out 'api.err.log'
    $processorLog = Join-Path $Out 'processor.log'
    $processorErrLog = Join-Path $Out 'processor.err.log'

    Write-Host 'Iniciando API E2E em background sem abrir nova janela...'
    $api = Start-BackgroundDotnet -ArgumentList @('run','--no-build','--configuration','Release','--no-launch-profile','--project','src/Jornada.Api') -StdOut $apiLog -StdErr $apiErrLog

    $ready = $false
    for ($i=0; $i -lt 120; $i++) {
        if ($api.HasExited) {
            throw "API encerrou antes de ficar ready (exit=$($api.ExitCode)).`napi.log:`n$(Get-LogTail $apiLog)`napi.err.log:`n$(Get-LogTail $apiErrLog)"
        }

        $code = ''
        try {
            $code = (& curl.exe -sS -o (Join-Path $Out 'ready.json') -w '%{http_code}' "$ApiUrl/health/ready" 2>$null | Out-String).Trim()
        }
        catch {
            # Connection refused durante o startup é esperado. O runner aguarda até 120 s.
            $code = ''
        }
        if ($code -eq '200') { $ready = $true; break }
        Start-Sleep -Seconds 1
    }
    if (-not $ready) {
        throw "API não ficou ready em 120 s.`napi.log:`n$(Get-LogTail $apiLog)`napi.err.log:`n$(Get-LogTail $apiErrLog)"
    }

    if ($ProcessStartupGraceSeconds -gt 0) {
        Write-Host "API ready; aguardando $ProcessStartupGraceSeconds s antes de iniciar o Processor..."
        Start-Sleep -Seconds $ProcessStartupGraceSeconds
    }

    Write-Host 'Iniciando Processor E2E em background sem abrir nova janela...'
    $worker = Start-BackgroundDotnet -ArgumentList @('run','--no-build','--configuration','Release','--project','src/Jornada.Processor.Worker') -StdOut $processorLog -StdErr $processorErrLog

    if ($ProcessStartupGraceSeconds -gt 0) {
        Write-Host "Aguardando $ProcessStartupGraceSeconds s para estabilização inicial do Processor..."
        Start-Sleep -Seconds $ProcessStartupGraceSeconds
    }
    if ($worker.HasExited) {
        throw "Processor encerrou durante o startup (exit=$($worker.ExitCode)).`nprocessor.log:`n$(Get-LogTail $processorLog)`nprocessor.err.log:`n$(Get-LogTail $processorErrLog)"
    }

    $package = (& python (Join-Path $Root 'scripts/build-ingestion-fixture.py') --fixture (Join-Path $Root 'tests/fixtures/ingestao/AA01_v2') --gestor SEHAB --output-dir (Join-Path $Out 'packages') | Out-String).Trim()
    if (-not (Test-Path $package)) { throw 'Fixture ZIP não foi gerada.' }
    $filename = Split-Path -Leaf $package
    $accessKey = 'KcUBZuLvRCu0lKN6xmXdjGKhPTgluG1Wu0sFB36lvTY'

    function Read-Json([string]$path) { return (Get-Content -Raw -Encoding UTF8 $path | ConvertFrom-Json) }
    function Post-Delivery([string]$idem,[string]$body,[string]$codeFile,[string]$zipPath=$package) {
        $zipName = Split-Path -Leaf $zipPath
        $args = @('-sS','-o',$body,'-w','%{http_code}','-X','POST',"$ApiUrl/api/v1/ingestao/entregas",
            '-H','X-Jornada-Gestor: SEHAB','-H',"X-Jornada-Access-Key: $accessKey",
            '-H',"Idempotency-Key: $idem",'-H','Content-Type: application/zip',
            '-H',"Content-Disposition: attachment; filename=$zipName",'--data-binary',"@$zipPath")
        $code = (& curl.exe @args | Out-String).Trim(); Set-Content -Encoding ascii $codeFile $code
    }
    function Wait-Processed([string]$id,[string]$outFile) {
        for ($i=0; $i -lt 120; $i++) {
            $code = (& curl.exe -sS -o $outFile -w '%{http_code}' "$ApiUrl/api/v1/ingestao/entregas/$id" -H 'X-Jornada-Gestor: SEHAB' -H "X-Jornada-Access-Key: $accessKey" | Out-String).Trim()
            if ($code -ne '200') {
                $body = if (Test-Path $outFile) { Get-Content -Raw -Encoding UTF8 $outFile } else { '<sem corpo>' }
                throw "Consulta de status da Entrega $id retornou HTTP $code. Corpo: $body"
            }
            $status = (Read-Json $outFile).status
            if ($status -eq 'PROCESSADA') { return }
            if ($status -in @('REJEITADA','QUARENTENA')) { throw "Entrega $id terminou $status." }
            Start-Sleep -Seconds 1
        }
        throw "Timeout aguardando Entrega $id."
    }
    function Sql([string]$query) {
        $previousSqlcmdPassword = [Environment]::GetEnvironmentVariable('SQLCMDPASSWORD', 'Process')
        Push-Location $Root
        try {
            $env:SQLCMDPASSWORD = $password
            $lines = & docker compose --env-file $EnvFile exec -T -e SQLCMDPASSWORD sqlserver /opt/mssql-tools18/bin/sqlcmd -S localhost -U sa -C -b -I -d $db -W -h -1 -Q "SET NOCOUNT ON; $query"
            if ($LASTEXITCODE -ne 0) { throw "sqlcmd falhou (exit=$LASTEXITCODE): $(($lines | ForEach-Object { [string]$_ }) -join [Environment]::NewLine)" }
            return @($lines | ForEach-Object { $_.Trim() } | Where-Object { $_ })
        } finally {
            if ($null -eq $previousSqlcmdPassword) {
                Remove-Item Env:\SQLCMDPASSWORD -ErrorAction SilentlyContinue
            } else {
                $env:SQLCMDPASSWORD = $previousSqlcmdPassword
            }
            Pop-Location
        }
    }
    function Scalar([string]$query) { $lines = @(Sql $query); if ($lines.Count -eq 0) { return '' }; return $lines[-1].Replace(' ','') }

    if ($Dt05CpfLate) {
        # Reaproveita Docker/SQL, build, API, Processor e helpers HTTP/SQL deste E2E.
        # A execução especializada usa exclusivamente JornadaSyntheticDev; o finally encerra os processos.
        . (Join-Path $PSScriptRoot 'dt05-cpf-late-wave.ps1')
        return
    }

    $post1 = Join-Path $Out 'post1.json'; $post1Code = Join-Path $Out 'post1.code'
    Post-Delivery 'local-e2e-001' $post1 $post1Code
    if ((Get-Content -Raw $post1Code).Trim() -ne '202') { throw 'POST inicial não retornou 202.' }
    $id1 = (Read-Json $post1).entregaId; Wait-Processed $id1 (Join-Path $Out 'status1.json')

    $postReplay = Join-Path $Out 'post-idempotent.json'; $postReplayCode = Join-Path $Out 'post-idempotent.code'
    Post-Delivery 'local-e2e-001' $postReplay $postReplayCode
    if ((Get-Content -Raw $postReplayCode).Trim() -ne '202') { throw 'Replay da mesma Idempotency-Key não retornou 202.' }
    $idSame = (Read-Json $postReplay).entregaId
    if ($idSame -ne $id1) { throw 'Mesma Idempotency-Key criou outra Entrega.' }
    if ((Scalar "SELECT COUNT(*) FROM ingestao.entrega WHERE idempotency_key='local-e2e-001';") -ne '1') { throw 'Borda idempotente duplicou Entrega.' }

    if ((Scalar "SELECT COUNT(*) FROM bronze.entrega_arquivo WHERE entrega_id='$id1';") -ne '1') { throw 'Bronze não materializada.' }
    if ((Scalar "SELECT COUNT(*) FROM silver.pessoa_observacao po JOIN ingestao.lote l ON l.lote_id=po.lote_id WHERE l.entrega_id='$id1';") -ne '1') { throw 'Silver não materializada.' }
    if ((Scalar "SELECT COUNT(*) FROM gold.pessoa WHERE cpf='70819234532';") -ne '1') { throw 'Gold Pessoa ausente.' }
    if ((Scalar "SELECT COUNT(*) FROM serving.v_beneficios_concedidos_pessoa WHERE codigo_registro_origem='E2E-AA01-2026-000001';") -ne '1') { throw 'Serving factual ausente.' }

    $resolve = Join-Path $Out 'resolve.json'; $resolveCode = Join-Path $Out 'resolve.code'; $resolveRequest = Join-Path $Out 'resolve-request.json'
    Write-Utf8NoBom $resolveRequest '{"cpf":"70819234532"}'
    $resolveArgs = @('-sS','-o',$resolve,'-w','%{http_code}','-X','POST',"$ApiUrl/api/v1/identidade/resolver",
        '-H','Content-Type: application/json','-H','X-Jornada-Gestor: SEHAB','-H',"X-Jornada-Access-Key: $accessKey",
        '--data-binary',"@$resolveRequest")
    $code = (& curl.exe @resolveArgs | Out-String).Trim()
    Set-Content -Encoding ascii $resolveCode $code
    if ($code -ne '200') {
        $body = if (Test-Path $resolve) { Get-Content -Raw -Encoding UTF8 $resolve } else { '<sem corpo>' }
        throw "Resolver API retornou HTTP $code. Corpo: $body"
    }
    $pessoaUuid = (Read-Json $resolve).pessoaUuid; if ([string]::IsNullOrWhiteSpace($pessoaUuid)) { throw 'Resolver não retornou UUID.' }
    $code = (& curl.exe -sS -o (Join-Path $Out 'person.json') -w '%{http_code}' "$ApiUrl/api/v1/pessoas/$pessoaUuid" -H 'X-Jornada-Gestor: SEHAB' -H "X-Jornada-Access-Key: $accessKey" | Out-String).Trim()
    if ($code -ne '200') { throw 'Retorno da Pessoa pela API falhou.' }
    $records = Join-Path $Out 'records.json'
    $code = (& curl.exe -sS -o $records -w '%{http_code}' "$ApiUrl/api/v1/pessoas/$pessoaUuid/registros" -H 'X-Jornada-Gestor: SEHAB' -H "X-Jornada-Access-Key: $accessKey" | Out-String).Trim()
    if ($code -ne '200' -or -not ((Get-Content -Raw $records).Contains('"codigo":"AA01"'))) { throw 'Tipo AA01 esperado não voltou na projeção genérica.' }
    $benefits = Join-Path $Out 'benefits.json'
    $code = (& curl.exe -sS -o $benefits -w '%{http_code}' "$ApiUrl/api/v1/pessoas/$pessoaUuid/beneficios-concedidos" -H 'X-Jornada-Gestor: SEHAB' -H "X-Jornada-Access-Key: $accessKey" | Out-String).Trim()
    if ($code -ne '200' -or -not ((Get-Content -Raw $benefits).Contains('E2E-AA01-2026-000001'))) { throw 'codigoRegistroOrigem esperado não voltou na projeção especializada.' }

    $post2 = Join-Path $Out 'post2.json'; $post2Code = Join-Path $Out 'post2.code'
    $d8 = Join-Path $Out 'post-d8.json'; $d8Code = Join-Path $Out 'post-d8.code'
    Post-Delivery 'local-e2e-002' $d8 $d8Code
    $d8Receipt = Read-Json $d8
    if ((Get-Content -Raw $d8Code).Trim() -ne '202' -or $d8Receipt.entregaId -ne $id1 -or $d8Receipt.status -ne 'PROCESSADA') {
        throw 'O reenvio do mesmo ZIP deve retornar o recibo original com status atual.'
    }
    if ((Scalar "SELECT COUNT(*) FROM ingestao.lote WHERE entrega_id='$id1';") -ne '1') { throw 'Replay D8 duplicou o lote.' }
    $secondZip = (& python (Join-Path $Root 'scripts/e2e-item-retransmission-zip.py') $package | Out-String).Trim()
    if ($LASTEXITCODE -ne 0) { throw 'Falhou a montagem do segundo envelope.' }
    Post-Delivery 'local-e2e-itens' $post2 $post2Code $secondZip
    if ((Get-Content -Raw $post2Code).Trim() -ne '202') { throw 'Segunda Entrega não retornou 202.' }
    $id2 = (Read-Json $post2).entregaId; if ($id2 -eq $id1) { throw 'O segundo envelope com SHA distinto deve criar nova Entrega.' }
    Wait-Processed $id2 (Join-Path $Out 'status2.json')
    $retrans = [int](Scalar "SELECT COUNT(*) FROM ingestao.item_processado ip JOIN ingestao.lote l ON l.lote_id=ip.lote_id WHERE l.entrega_id='$id2' AND ip.resultado='RETRANSMITIDO';")
    $factRetrans = [int](Scalar "SELECT COUNT(*) FROM ingestao.item_processado ip JOIN ingestao.lote l ON l.lote_id=ip.lote_id WHERE l.entrega_id='$id2' AND ip.classe_item='REGISTRO' AND ip.codigo_origem='E2E-AA01-2026-000001' AND ip.resultado='RETRANSMITIDO';")
    if ($factRetrans -ne 1) { throw "Fato com chave persistente não foi reconhecido como retransmissão; fatos=$factRetrans; itens_retransmitidos=$retrans." }
    # A Pessoa do fixture não possui codigoPessoaOrigem. idPessoaEntrega é local à remessa:
    # uma segunda Entrega cria outra observação ancorada pelo mesmo CPF, não uma
    # retransmissão da origem. Somente o REGISTRO tem código de origem persistente.
    if ((Scalar "SELECT COUNT(*) FROM gold.beneficio_concedido WHERE codigo_registro_origem='E2E-AA01-2026-000001' AND status_analitico='VIGENTE';") -ne '1') { throw 'Retransmissão duplicou a versão Gold vigente.' }

    $runnerEvidence = $null
    if ($VerifyLinkageRunner) {
        # Run against the isolated database already populated by the real API
        # and Processor. Never activate this stage for the shared reset mode.
        if (-not $usesIsolatedDatabase) { throw 'DT-05 Runner exige banco E2E isolado.' }
        if ((Scalar "SELECT COUNT(*) FROM identidade.modelo_linkage WHERE status=N'ATIVO';") -lt 1) {
            throw 'DT-05: nenhum modelo ATIVO para executar o Runner.'
        }
        # O modo_carga_inicial foi removido pela migration de 27/09.
        # Preservar o banco isolado, modelo ATIVO e a coordenação do Runner.
        $marker = [Guid]::NewGuid().ToString('N')
        Push-Location $Root
        try {
            dotnet run --no-build --configuration Release --project src/Jornada.Linkage.Runner -- --mode ON_DEMAND --max-records 100 --requested-by DT05_LOCAL_E2E --reason $marker --publish true
            if ($LASTEXITCODE -ne 0) { throw 'DT-05: Runner real falhou.' }
        } finally { Pop-Location }
        $runs = [int](Scalar "SELECT COUNT(*) FROM identidade.linkage_run WHERE solicitado_por=N'DT05_LOCAL_E2E' AND motivo=N'$marker' AND status=N'PUBLICADO';")
        if ($runs -ne 1) { throw "DT-05: esperado um run PUBLICADO, encontrado $runs." }
        $raw = [int](Scalar "SELECT COUNT(*) FROM identidade.linkage_resultado r JOIN identidade.linkage_run l ON l.linkage_run_id=r.linkage_run_id WHERE l.solicitado_por=N'DT05_LOCAL_E2E' AND l.motivo=N'$marker';")
        if ($raw -lt 1) { throw 'DT-05: Runner não preservou resultados brutos.' }
        $runnerEvidence = [ordered]@{ runMarker=$marker; publishedRuns=$runs; rawResults=$raw }
        Write-Host "DT-05: Runner real publicou $raw resultados brutos no banco isolado."
    }

    [ordered]@{
        status='OK'; generatedAtUtc=[DateTimeOffset]::UtcNow.ToString('O'); firstEntregaId=$id1; retransmissionEntregaId=$id2
        pessoaUuid=$pessoaUuid; idempotencyKeyReplaySameEntrega=$true; sameManagerShaReplaySameEntrega=$true; retransmittedItems=$retrans
        layers=@('HTTP','Bronze','Processor','Silver','Gold','Serving','HTTP-return'); linkageRunner=$runnerEvidence
    } | ConvertTo-Json -Depth 4 | Set-Content -Encoding UTF8 (Join-Path $Out 'evidence.json')
    Get-Content (Join-Path $Out 'evidence.json'); Write-Host 'LOCAL E2E: OK'
}
finally {
    if ($worker -and -not $worker.HasExited) { Stop-Process -Id $worker.Id -Force -ErrorAction SilentlyContinue }
    if ($api -and -not $api.HasExited) { Stop-Process -Id $api.Id -Force -ErrorAction SilentlyContinue }
    if ($stagedSehab -and (Test-Path -LiteralPath $stagedSehab)) {
        Remove-Item -LiteralPath $stagedSehab -Recurse -Force
    }
}
