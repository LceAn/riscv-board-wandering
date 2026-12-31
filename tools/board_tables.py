"""Offline validation and inventory lookup for this fork's Markdown snapshot."""
import argparse
from dataclasses import asdict, dataclass
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]


@dataclass(frozen=True)
class Stock:
    dock: str
    model: str
    config: str
    available: int | None
    total: int | None


def cells(line):
    """A leading pipe is required in these ledgers, a trailing one is optional."""
    fields, field, escaped = [], [], False
    for char in line.strip()[1:]:
        if char == "|" and not escaped:
            fields.append("".join(field).strip())
            field = []
        else:
            if char == "|" and escaped:
                field.pop()
            field.append(char)
        escaped = char == "\\" and not escaped
    if field:
        fields.append("".join(field).strip())
    return fields


def tables(text, name):
    lines = text.splitlines()
    heading = ""
    i = 0
    while i < len(lines):
        line = lines[i].strip()
        i += 1
        if line.startswith("## "):
            heading = line[3:].strip()
        if not line.startswith("|"):
            continue
        header = cells(line)
        if i >= len(lines) or not lines[i].strip().startswith("|"):
            raise ValueError(f"{name}:{i} missing table separator")
        sep = cells(lines[i])
        if not header or len(sep) != len(header) or not all(re.fullmatch(r":?-+:?", s) for s in sep):
            raise ValueError(f"{name}:{i + 1} invalid table separator")
        i += 1
        rows = []
        while i < len(lines) and lines[i].strip().startswith("|"):
            values = cells(lines[i])
            i += 1
            if len(values) != len(header):
                raise ValueError(f"{name}:{i} expected {len(header)} cells, got {len(values)}")
            rows.append((i, values))
        yield heading, header, rows


def stock_from(text):
    result = []
    for name, header, rows in tables(text, "boards.md"):
        if header[0] == "Points":
            continue
        if not name or len(header) != 5 or header[2:4] != ["Available Num", "Total"]:
            raise ValueError("boards.md unexpected inventory columns or missing dock name")
        for line, (model, config, available, total, _) in rows:
            if available == total == "-":
                result.append(Stock(name, model, config, None, None))
                continue
            if not re.fullmatch(r"[0-9]+", available) or not re.fullmatch(r"[0-9]+", total):
                raise ValueError(f"boards.md:{line} expected numbers or paired dashes")
            if int(available) > int(total):
                raise ValueError(f"boards.md:{line} available exceeds total")
            result.append(Stock(name, model, config, int(available), int(total)))
    if not result:
        raise ValueError("boards.md missing inventory")
    return result


def applications(text):
    notes = re.findall(r"^###\s+(SN[0-9]+)[ \t]*$", text, re.I | re.M)
    ids = {x.lower() for x in notes}
    if len(ids) != len(notes):
        raise ValueError("applications.md duplicate note heading")
    serials, links = set(), set()
    for _, header, rows in tables(text, "applications.md"):
        if len(header) != 7 or header[0] != "SN":
            raise ValueError("applications.md unexpected columns")
        for line, row in rows:
            number = row[0]
            if not re.fullmatch(r"[0-9]+", number) or int(number) in serials:
                raise ValueError(f"applications.md:{line} invalid or repeated SN")
            serials.add(int(number))
            # A duplicate application can intentionally reference an earlier SN.
            for target in re.findall(r"\]\(#([^)]+)\)", " ".join(row)):
                if target.lower() not in ids:
                    raise ValueError(f"applications.md:{line} unknown detail anchor")
                links.add(target.lower())
    if not serials or ids - links or any(int(key[2:]) not in serials for key in ids):
        raise ValueError("applications.md missing records or unlinked details")
    return len(serials), len(ids)


def load_snapshot(root):
    def read(name):
        return (root / name).read_text(encoding="utf-8-sig")
    for file, width in [("points.md", 4), ("dockbases.md", 6)]:
        parsed = list(tables(read(file), file))
        if not parsed or any(len(header) != width or not rows for _, header, rows in parsed):
            raise ValueError(f"{file} unexpected table structure")
    total, notes = applications(read("applications.md"))
    return stock_from(read("boards.md")), total, notes


def summary(rows):
    numeric = [r for r in rows if r.total is not None]
    return {
        "rows": len(rows),
        "docks": len({r.dock for r in rows}),
        "unknown_rows": len(rows) - len(numeric),
        "known_available": sum(r.available for r in numeric),
        "known_total": sum(r.total for r in numeric),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--find", metavar="TERM", help="substring of model, configuration or dock")
    parser.add_argument("--json", action="store_true", help="return aggregate counts and optional inventory matches")
    args = parser.parse_args()
    try:
        rows, count, notes = load_snapshot(ROOT)
    except (OSError, ValueError) as exc:
        print(exc, file=sys.stderr)
        return 1
    result = {"applications": count, "notes": notes}
    if args.find is not None:
        query = args.find.strip().casefold()
        if not query:
            parser.error("enter a non-empty search term")
        rows = [r for r in rows if any(query in field.casefold() for field in (r.dock, r.model, r.config))]
        result["matches"] = [asdict(r) for r in rows]
    result.update(summary(rows))
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0
    print(f"本地表格共 {count} 条申请、{notes} 段补充说明。")
    print(f"库存范围覆盖 {result['docks']} 个基地、{len(rows)} 条记录。"
          f"有数字的记录合计可用 {result['known_available']} / 总数 {result['known_total']}，"
          f"另有 {result['unknown_rows']} 条数量未填写。")
    if args.find is not None:
        for item in rows:
            stock = "未填写" if item.total is None else f"{item.available} / {item.total}"
            print(f"{item.dock} | {item.model} | {item.config} | {stock}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
