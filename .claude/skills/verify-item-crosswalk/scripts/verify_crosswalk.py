"""Propose only unique complete matches against a tire item master."""

import argparse
from collections import defaultdict
import csv
import json
from pathlib import Path
import sys


FIELDS = (
    "brand", "model", "size", "load_index", "speed_rating", "load_range",
    "service_type", "sidewall",
)
UNKNOWN = {"", "unknown", "n/a", "?"}


def normalize(field, value):
    words = value.casefold().split()
    return "".join(words) if field == "size" else " ".join(words)


def read_rows(path, key):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.reader(stream, strict=True)
        header = [field.strip() for field in next(reader, [])]
        columns = (key, *FIELDS)
        if len(header) != len(set(header)) or not set(columns) <= set(header) or "" in header:
            raise ValueError(f"{path.name}: invalid header or missing comparison column")
        positions = [header.index(field) for field in columns]
        seen = set()
        for number, values in enumerate(reader, start=2):
            if not any(value.strip() for value in values):
                continue
            if len(values) != len(header):
                raise ValueError(f"{path.name}: record {number} has an unexpected column count")
            item, *cells = [values[i].strip() for i in positions]
            if not item or item in seen:
                raise ValueError(f"{path.name}: record {number} has a blank or duplicate {key}")
            seen.add(item)
            signature = tuple(normalize(field, cell) for field, cell in zip(FIELDS, cells))
            yield number, item, signature


def missing(signature):
    return [field for field, value in zip(FIELDS, signature) if value in UNKNOWN]


def verify(master_path, inbound_path):
    exact = defaultdict(list)
    families = defaultdict(list)
    for number, item, signature in read_rows(master_path, "item_id"):
        absent = missing(signature)
        if absent:
            raise ValueError(f"{master_path.name}: record {number} requires {', '.join(absent)}")
        exact[signature].append({"item_id": item, "master_record": number})
        families[signature[:3]].append((signature, item, number))
    if not exact:
        raise ValueError("item master has no records")

    results = []
    for number, line, signature in read_rows(inbound_path, "line_id"):
        result = {"inbound_record": number, "line_id": line, "item_id": None}
        absent = missing(signature)
        match = exact.get(signature, [])
        if absent:
            result.update(status="MISSING_SPEC", missing_fields=absent)
        elif len(match) == 1:
            result.update(status="MATCHED", **match[0])
        elif len(match) > 1:
            result.update(status="AMBIGUOUS", candidates=match)
        else:
            candidates = []
            for other, item, record in families.get(signature[:3], []):
                differences = [
                    field for field, actual, expected in zip(FIELDS, signature, other)
                    if actual != expected
                ]
                candidates.append({"item_id": item, "master_record": record,
                                   "different_fields": differences})
            candidates.sort(key=lambda entry: (len(entry["different_fields"]), entry["item_id"]))
            result.update(status="NO_EXACT_MATCH", candidates=candidates[:8],
                          nearby_count=len(candidates))
        results.append(result)
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("master", type=Path)
    parser.add_argument("inbound", type=Path)
    args = parser.parse_args()
    try:
        answers = verify(args.master, args.inbound)
    except (OSError, ValueError, csv.Error) as error:
        print(f"crosswalk: {error}", file=sys.stderr)
        return 2
    print(json.dumps({"lines": answers}, indent=2))
    return int(any(row["status"] != "MATCHED" for row in answers))


if __name__ == "__main__":
    raise SystemExit(main())
