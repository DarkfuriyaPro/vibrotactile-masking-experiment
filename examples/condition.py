"""Describe the target interval from one experiment_parameters_<i>.csv."""
import argparse
import csv
from decimal import Decimal
from pathlib import Path

import sstim


def condition(row, base, seconds=1.0, width=Decimal("0.1")):
    enabled = row["play_masker"].strip().lower()
    if enabled not in {"true", "false"}:
        raise ValueError("Expected True or False for play_masker")
    hz = Decimal(row["maskee_frequency"])
    if not hz.is_finite() or hz <= 0 or not 0 < width < 1:
        raise ValueError("Use a positive maskee frequency and a width between 0 and 1")

    record = sstim.Stimulus(
        base, label="Vibrotactile masking condition",
        description="Nominal target interval only. Adaptive levels remain in the trial CSV.",
    )

    def vibration(label, signal):
        record.channel(
            label, signal=signal, seconds=seconds, modality="tactile",
            medium="mechanical-vibration", placement="hands",
            parameter="vibration-intensity", mechanism="direct-presentation",
        )

    vibration("Maskee", record.signal(hz=float(hz), shape="sine"))
    summary = f"Maskee {hz} Hz"
    if enabled == "true":
        center = Decimal(row["masker_frequency"])
        if not center.is_finite() or center <= 0:
            raise ValueError("Enabled masker needs a positive center frequency")
        low, high = center * (1 - width), center * (1 + width)
        vibration("Masker", record.signal(hz_min=float(low), hz_max=float(high), shape="noise"))
        summary += f", noise filter {low:g} to {high:g} Hz"
    else:
        summary += ", unmasked"
    return record, summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("parameters", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--base", required=True)
    parser.add_argument("--seconds", type=float, default=1.0)
    parser.add_argument("--width", type=Decimal, default=Decimal("0.1"))
    args = parser.parse_args()
    with args.parameters.open(encoding="utf-8-sig", newline="") as stream:
        rows = list(csv.DictReader(stream))
    if len(rows) != 1:
        parser.error("Expected one condition row in an experiment_parameters CSV")
    stimulus, summary = condition(rows[0], args.base, args.seconds, args.width)
    report = stimulus.validate(version="0.22.0")
    if not report.ok:
        parser.error(str(report))
    with args.output.open("x", encoding="utf-8") as output:
        output.write(stimulus.graph().serialize(format="turtle"))
    print(summary)
