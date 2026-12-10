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
