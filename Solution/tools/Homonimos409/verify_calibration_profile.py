"""Verify already materialized synthetic panels only. No model or linkage."""
import argparse
import hashlib
import json
from pathlib import Path


def verify(primary: Path, decades: Path) -> None:
    for folder, profile, seed, population, people, observations in (
        (primary, "DEMOGRAPHIC_PRIMARY_V1", 42, 100000,
         "81a2f559f7a1d9b42fb693b708958f0ff1b320da062898a83366768e6c238ec0",
         "6a2cb2ffd48d14b705faeb14ec4dd517bef94ced730e20a062e0dd5403c832b1"),
        (decades, "SP_DECADE_TWINS_V1", 41709, 40000,
         "91a174ce1f1052d06b02a2b37c4185c2fc3fa1f6dd075fa273326c0e2321b4e3",
         "874b682464eb55d33da030ac97e7c1b09d52c32daf1a57925ada7f9e8304f9f9"),
    ):
        record = json.loads((folder / "generation-manifest.json").read_bytes())
        if (record["population_profile"], record["seed"], record["synthetic_population"],
                record["error_profile"]) != (profile, seed, population, "clean"):
            raise ValueError("Unexpected population")
        for file, digest in (("pessoas_verdade.csv", people), ("observacoes.csv", observations)):
            if hashlib.sha256((folder / file).read_bytes()).hexdigest() != digest:
                raise ValueError(f"{profile} drift in {file}")
    truth = json.loads((decades / "gabarito.json").read_bytes())
    ledger = ("\n".join(truth["twin_second_ids"]) + "\n").encode()
    if (truth["twin_deliveries"] != 509 or len(truth["twin_second_ids"]) != 509
            or hashlib.sha256(ledger).hexdigest() != "b19aba11c69ab9728e3934cb85f556d5ef9481aacbba7613c0ece110bfc26a70"):
        raise ValueError("Twin ledger mismatch")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("primary", type=Path)
    parser.add_argument("decades", type=Path)
    args = parser.parse_args()
    verify(args.primary, args.decades)
    print("PRIMARY_AND_DECADE_FIXTURES_PASS")
