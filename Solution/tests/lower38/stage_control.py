"""Stage a disposable test-only Runner tree; never edit the shipping Runner or SQL."""
import hashlib
import shutil
import uuid
from pathlib import Path

WINNER = "eb07231bad9e5fe065b83541e0d526ba235d3deb5e562ed35e66fd1e5492aa09"
REAL = "6655a82cdda7f46f95896ce0a9abe26cc17ff290665a8347adb1a13683ec68ee"
REPORT = "93bb45f3a68f47f05665ee03ba9158da59c7ae97ccd9db8baf0815bf0d241e3e"


def stage(solution, destination, fixture):
    # Workspace for test builds is owned by this user and outside the checkout.
    if destination.exists() or solution.parent in destination.resolve().parents:
        raise ValueError("ENGINEERING_DESTINATION")
    receipt = solution / "tests/lower38/engineering-threshold-receipt.json"
    if hashlib.sha256(fixture.read_bytes()).hexdigest() != WINNER or hashlib.sha256(receipt.read_bytes()).hexdigest() != REPORT:
        raise ValueError("ENGINEERING_PINS")
    destination.mkdir(mode=0o700)
    # Existing assets are reused locally. Never copy private evaluator inputs.
    shutil.copytree(solution / "src", destination / "src", ignore=shutil.ignore_patterns("bin"))
    for name in ("Directory.Build.props", "Directory.Packages.props", "Directory.Build.targets", ".editorconfig"):
        if (solution / name).is_file():
            shutil.copy2(solution / name, destination / name)
    scripts = destination / "scripts"
    scripts.mkdir()
    shutil.copy2(solution / "scripts/e2e-http-10k-admission.json", scripts)
    runner = destination / "src/Jornada.Linkage.Runner"
    def replace(path, original, replacement, occurrences):
        source = path.read_text()
        if source.count(original) != occurrences:
            raise ValueError("ENGINEERING_SOURCE_CONTRACT")
        path.write_text(source.replace(original, replacement))
    replace(runner / "V9DevRunnerSetup.cs", REAL, WINNER, 1)
    # The ordinary report requires historical scientific receipts. This separately
    # compiled validator admits only the exact non-scientific engineering receipt.
    loader = runner / "V9ConfiguredArtifactLoader.cs"
    source = loader.read_text()
    begin = source.index('        if (bytes.Length is 0 or > 65536')
    end = source.index('        var parameters', begin)
    source = source[:begin] + f'''        if (Convert.ToHexStringLower(approvedDigest) != "{REPORT}"
            || report.GetProperty("scientificValidation").GetBoolean()
            || report.GetProperty("scope").GetString() != "DISPOSABLE_ENGINEERING_B")
            throw new InvalidDataException("ENGINEERING_REPORT_INVALID");
''' + source[end:]
    loader.write_text(source)
    replace(loader, '"V9_CALIBRATOR_THRESHOLDS_V1"', '"JORNADA_ENGINEERING_THRESHOLD_CONTROL_V1"', 1)
    replace(loader, ' ||\n            report.GetProperty("embeddedUpper").GetDecimal() != upper', '', 1)
    sql = destination / "EngineeringGrant.sql"
    shutil.copy2(solution / "database/dev/RunnerThresholdGrant.sql", sql)
    replace(sql, REAL, WINNER, 5)
    replace(sql, str(uuid.UUID(bytes_le=bytes.fromhex(REAL)[:16])),
            str(uuid.UUID(bytes_le=bytes.fromhex(WINNER)[:16])), 1)
    if "THROW 51957" not in sql.read_text():
        raise ValueError("ENGINEERING_BINDING_GUARD")
    return runner


def freeze_consumers(solution, build):
    """Whole-directory pins survive atomic rebuilds of the live checkout.

    A nested file bind under a live directory bind can be bypassed when the
    host atomically replaces its destination inode. Freeze every consumer,
    not just the staged Runner, before starting any engineering trajectory.
    """
    stagebin = build / "Solution/src/Jornada.Linkage.Runner/bin/Release/net10.0"
    target = build / "EngineeringConsumers"
    if target.exists():
        raise ValueError("ENGINEERING_CONSUMERS_ALREADY_SEALED")
    target.mkdir(mode=0o700)
    pins = {}
    for relative in ("tests/Jornada.Integration.Tests", "src/Jornada.Api", "src/Jornada.Processor.Worker"):
        project = Path(relative).name
        destination = target / project
        shutil.copytree(solution / relative / "bin/Release/net10.0", destination)
        for file in ("Jornada.Linkage.Runner.dll", "Jornada.Operational.Sql.dll"):
            if (destination / file).exists():
                shutil.copy2(stagebin / file, destination / file)
        pins[project] = {p.name: hashlib.sha256(p.read_bytes()).hexdigest()
                         for p in sorted(destination.glob("*.dll"))}
    (target / "pins.json").write_text(__import__('json').dumps(pins,indent=2))
    return pins


def stage_stock2099(solution, destination, fixture):
    """Exact public-control counterpart, never installed in the shipping tree.

    Keep every model-binding predicate/constraint; only its pinned PUBLIC
    engineering winner/report replace #38 in this separately compiled fixture.
    """
    runner=stage(solution,destination,fixture)
    path=runner/'V9Stock2097Configuration.cs'
    source=path.read_text();original='091f48097072fd396a9c66f1acce08a5554cfb3e53ab2fb8e9d9706ee7358cb0'
    if source.count(original)!=1:raise ValueError('ENGINEERING_STOCK_RECEIPT_CONTRACT')
    path.write_text(source.replace(original,REPORT))
    shutil.copytree(solution/'database',destination/'database')
    migration=destination/'database/migrations/20261214_V9_Estoque_Indefinida_2097.sql'
    text=migration.read_text();count=text.count(REAL)
    if count!=2:raise ValueError('ENGINEERING_STOCK_SQL_PIN_CONTRACT')
    migration.write_text(text.replace(REAL,WINNER))
    (destination/'engineering-stock2099.json').write_text(__import__('json').dumps(dict(
        scope='PUBLIC_CONTROL_ONLY_NOT_38',parent=WINNER,receipt=REPORT,
        migrationOriginal=hashlib.sha256(text.encode()).hexdigest(),
        migrationStaged=hashlib.sha256(migration.read_bytes()).hexdigest(),pinReplacements=count)))
    return runner
