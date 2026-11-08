"""Build traceable domain intersections from raw backlink CSV exports. No network."""

from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import statistics
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import TypedDict, cast

from domains import SuffixList, host_of


class Export(TypedDict):
    competitor: str
    file: str
    role: str
    completeness: str


class Relation(TypedDict):
    record_id: str
    competitor: str
    role: str
    source_domain: str
    source_host: str
    source_site: str
    source_url: str
    source_title: str
    target_url: str
    anchor: str
    page_ascore: float | None
    external_links: int | None
    internal_links: int | None
    nofollow: str
    sponsored: str
    ugc: str
    sitewide: str
    text_link: str
    image_link: str
    frame_link: str
    form_link: str
    first_seen: str
    last_seen: str
    new_link: str
    lost: str
    eligible: bool
    excluded_reason: str
    original_file: str
    original_row: int


ALIASES = {
    "source_url": ("Source url", "Referring page URL", "source_url"),
    "source_title": ("Source title", "Referring page title", "source_title"),
    "target_url": ("Target url", "Target URL", "target_url"),
    "anchor": ("Anchor", "Anchor text", "anchor"),
    "page_ascore": ("Page ascore", "page_ascore"),
    "external_links": ("External links", "external_links"),
    "internal_links": ("Internal links", "internal_links"),
    "nofollow": ("Nofollow", "nofollow"),
    "sponsored": ("Sponsored", "sponsored"),
    "ugc": ("Ugc", "UGC", "ugc"),
    "sitewide": ("Sitewide", "sitewide"),
    "text_link": ("Text", "text_link"),
    "image_link": ("Image", "image_link"),
    "frame_link": ("Frame", "frame_link"),
    "form_link": ("Form", "form_link"),
    "first_seen": ("First seen", "first_seen"),
    "last_seen": ("Last seen", "last_seen"),
    "new_link": ("New link", "new_link"),
    "lost": ("Lost link", "lost"),
}


def json_object(path: Path) -> dict[str, object]:
    data: object = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError("Manifest must be an object")
    return cast(dict[str, object], data)


def manifest_exports(data: dict[str, object]) -> list[Export]:
    raw = data.get("exports")
    if not isinstance(raw, list) or not raw:
        raise ValueError("exports must be a nonempty list")
    result: list[Export] = []
    for item in raw:
        if not isinstance(item, dict):
            raise ValueError("Each export must be an object")
        competitor, file = item.get("competitor"), item.get("file")
        if not isinstance(competitor, str) or not isinstance(file, str):
            raise ValueError("Each export needs competitor and file strings")
        role = item.get("role", "competitor")
        if role not in {"competitor", "own"}:
            raise ValueError("role must be competitor or own")
        result.append({"competitor": host_of(competitor).removeprefix("www."), "file": file,
                       "role": str(role), "completeness": str(item.get("completeness", "unknown"))})
    own = {x["competitor"] for x in result if x["role"] == "own"}
    competitors = {x["competitor"] for x in result if x["role"] == "competitor"}
    if not competitors or own & competitors or len(own) > 1:
        raise ValueError("Supply competitors and at most one separate own domain")
    return result


def field(row: dict[str, str], name: str) -> str:
    for alias in ALIASES[name]:
        if alias in row:
            return row[alias].strip()
    return ""


def number(value: str) -> float | None:
    if not value or value.lower() in {"n/a", "na", "-"}:
        return None
    parsed = float(value.replace(",", ""))
    if not 0 <= parsed < float("inf"):
        raise ValueError("Expected a finite nonnegative number")
    return parsed


def integer(value: str) -> int | None:
    parsed = number(value)
    if parsed is None:
        return None
    if parsed != int(parsed):
        raise ValueError("Expected an integer link count")
    return int(parsed)


def flag(value: str) -> str:
    if value.lower() in {"true", "1", "yes"}:
        return "true"
    if value.lower() in {"false", "0", "no"}:
        return "false"
    if not value:
        return "unknown"
    raise ValueError(f"Unrecognized flag value: {value!r}")


def load_rows(path: Path) -> tuple[list[dict[str, str]], str, str]:
    raw = path.read_bytes()
    encoding = "utf-16" if raw[:2] in {b"\xff\xfe", b"\xfe\xff"} else "utf-8-sig"
    text = raw.decode(encoding)
    dialect = csv.Sniffer().sniff(text[:32768], delimiters=",\t;")
    # Sniffer may incorrectly disable doubled-quote escaping on a short sample.
    reader = csv.DictReader(io.StringIO(text), delimiter=dialect.delimiter)
    headers = reader.fieldnames or []
    for required in ("source_url", "target_url"):
        if not any(alias in headers for alias in ALIASES[required]):
            raise ValueError(f"Missing {required} column in {path.name}; preserve the original and map columns")
    rows: list[dict[str, str]] = []
    for index, row in enumerate(reader, start=2):
        if None in row or any(value is None for value in row.values()):
            raise ValueError(f"CSV width mismatch in {path.name}, record {index}")
        rows.append(cast(dict[str, str], row))
    return rows, encoding, dialect.delimiter


def relation(row: dict[str, str], export: Export, path: Path, index: int, psl: SuffixList) -> Relation:
    source_url, target_url = field(row, "source_url"), field(row, "target_url")
    source_host = host_of(source_url)
    target_host = host_of(target_url)
    source_domain = psl.registered(source_host)
    source_site = psl.registered(source_host, private=True)
    flags = {name: flag(field(row, name)) for name in
             ("nofollow", "sponsored", "ugc", "sitewide", "text_link", "image_link", "frame_link", "form_link", "new_link", "lost")}
    reasons: list[str] = []
    competitor = export["competitor"]
    if target_host != competitor and not target_host.endswith("." + competitor):
        reasons.append("target_outside_declared_competitor")
    if source_domain == psl.registered(competitor):
        reasons.append("same_registrable_domain")
    if flags["lost"] == "true":
        reasons.append("reported_lost")
    file_id = hashlib.sha256(str(path.resolve()).encode()).hexdigest()[:12]
    return {"record_id": f"{path.name}:{file_id}:{index}", "competitor": competitor, "role": export["role"],
            "source_domain": source_domain, "source_host": source_host, "source_site": source_site,
            "source_url": source_url, "source_title": field(row, "source_title"), "target_url": target_url,
            "anchor": field(row, "anchor"), "page_ascore": number(field(row, "page_ascore")),
            "external_links": integer(field(row, "external_links")),
            "internal_links": integer(field(row, "internal_links")),
            "nofollow": flags["nofollow"], "sponsored": flags["sponsored"], "ugc": flags["ugc"],
            "sitewide": flags["sitewide"], "text_link": flags["text_link"], "image_link": flags["image_link"],
            "frame_link": flags["frame_link"], "form_link": flags["form_link"],
            "first_seen": field(row, "first_seen"), "last_seen": field(row, "last_seen"),
            "new_link": flags["new_link"], "lost": flags["lost"],
            "eligible": not reasons, "excluded_reason": ";".join(reasons),
            "original_file": str(path), "original_row": index}


def write_csv(path: Path, rows: list[dict[str, object]], columns: list[str] | None = None) -> None:
    columns = columns or (list(rows[0]) if rows else [])
    with path.open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=columns)
        writer.writeheader()
        writer.writerows(rows)


def as_object(row: Relation) -> dict[str, object]:
    return {key: value for key, value in row.items()}


def make_matrix(relations: list[Relation], competitors: list[str], key: str,
                *, own_supplied: bool = False) -> list[dict[str, object]]:
    grouped: dict[str, list[Relation]] = defaultdict(list)
    own_keys: set[str] = set()
    has_own = own_supplied or any(r["role"] == "own" for r in relations)
    for row in relations:
        if not row["eligible"]:
            continue
        site = row["source_domain"] if key == "source_domain" else row["source_site"]
        if row["role"] == "own":
            own_keys.add(site)
        else:
            grouped[site].append(row)
    matrix: list[dict[str, object]] = []
    for site, links in grouped.items():
        by_competitor: dict[str, list[Relation]] = defaultdict(list)
        for link in links:
            by_competitor[link["competitor"]].append(link)
        representatives: dict[str, Relation] = {}
        for competitor, items in by_competitor.items():
            representatives[competitor] = sorted(items, key=lambda r: (
                -(r["page_ascore"] if r["page_ascore"] is not None else -1),
                r["source_url"], r["record_id"]))[0]
        scores = [r["page_ascore"] for r in representatives.values() if r["page_ascore"] is not None]
        tenants = {r["source_site"] for r in links}
        flags: list[str] = []
        if any(r["source_site"] != r["source_domain"] for r in links):
            flags.append("hosted_platform_check_site_matrix")
        if scores and max(scores) == 0:
            flags.append("all_representative_page_as_zero")
        if any(r["frame_link"] == "true" or r["form_link"] == "true" for r in links):
            flags.append("contains_frame_or_form_record")
        item: dict[str, object] = {"source_domain": site, "competitor_count": len(by_competitor),
                                  "coverage_ratio": len(by_competitor) / len(competitors)}
        item.update({c: int(c in by_competitor) for c in competitors})
        item.update({"representative_page_as_median": statistics.median(scores) if scores else None,
                     "representative_page_as_max": max(scores) if scores else None,
                     "observed_rows": len(links), "tenant_site_count": len(tenants),
                     "own_status": "observed_in_export" if site in own_keys else
                     "not_observed_in_export" if has_own else "not_supplied",
                     "flags": ";".join(flags)})
        for competitor in competitors:
            chosen = representatives.get(competitor)
            item[f"{competitor} source_url"] = chosen["source_url"] if chosen else ""
            item[f"{competitor} record_id"] = chosen["record_id"] if chosen else ""
        matrix.append(item)
    return sorted(matrix, key=lambda r: (-int(str(r["competitor_count"])),
                  -float(str(r["representative_page_as_median"])) if r["representative_page_as_median"] is not None else 1,
                  str(r["source_domain"])))


def build(manifest: Path, out: Path, minimum: int, psl_path: Path) -> dict[str, object]:
    if minimum < 1:
        raise ValueError("min-competitors must be positive")
    if out.exists():
        raise ValueError("Choose a new output directory; previous research is retained")
    data = json_object(manifest)
    exports = manifest_exports(data)
    competitors = sorted({x["competitor"] for x in exports if x["role"] == "competitor"})
    if minimum > len(competitors):
        raise ValueError("min-competitors must not exceed the number of distinct competitors")
    tenant_suffixes = data.get("tenant_suffixes", [])
    if not isinstance(tenant_suffixes, list) or not all(isinstance(s, str) for s in tenant_suffixes):
        raise ValueError("tenant_suffixes must be a list of independently managed hosting suffixes")
    psl = SuffixList(psl_path, tenant_suffixes=cast(list[str], tenant_suffixes))
    relations: list[Relation] = []
    rejected: list[dict[str, object]] = []
    profiles: list[dict[str, object]] = []
    seen_files: set[Path] = set()
    for export in exports:
        path = (manifest.parent / export["file"]).resolve()
        if path in seen_files:
            raise ValueError(f"Input file supplied more than once: {path.name}")
        seen_files.add(path)
        rows, encoding, delimiter = load_rows(path)
        prepared: list[Relation] = []
        for index, row in enumerate(rows, start=2):
            try:
                prepared.append(relation(row, export, path, index, psl))
            except (ValueError, UnicodeError) as error:
                rejected.append({"file": str(path), "row": index, "error": str(error),
                                 "source_url": field(row, "source_url"), "target_url": field(row, "target_url")})
        relations.extend(prepared)
        profiles.append({**export, "file": str(path), "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
                         "rows": len(rows), "parsed_rows": len(prepared), "encoding": encoding,
                         "delimiter": delimiter, "columns": list(rows[0]) if rows else [],
                         "eligible_rows": sum(r["eligible"] for r in prepared),
                         "unique_source_hosts": len({r["source_host"] for r in prepared}),
                         "unique_registered_domains": len({r["source_domain"] for r in prepared}),
                         "flags": {f: dict(Counter(str(as_object(r)[f]) for r in prepared)) for f in
                                   ("nofollow", "sponsored", "ugc", "lost")},
                         "exclusion_reasons": dict(Counter(r["excluded_reason"] for r in prepared if not r["eligible"]))})
    own_supplied = any(e["role"] == "own" for e in exports)
    matrix = make_matrix(relations, competitors, "source_domain", own_supplied=own_supplied)
    sites = make_matrix(relations, competitors, "source_site", own_supplied=own_supplied)
    queue = [row for row in matrix if int(str(row["competitor_count"])) >= minimum]
    coverage_counts = Counter(int(str(r["competitor_count"])) for r in matrix)
    summary: dict[str, object] = {"schema_version": "0.1.0", "created_at": datetime.now(timezone.utc).isoformat(),
        "scripts_sha256": {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in
                           (Path(__file__), Path(__file__).with_name("domains.py"))},
        "manifest_sha256": hashlib.sha256(manifest.read_bytes()).hexdigest(),
        "psl_sha256": hashlib.sha256(psl_path.read_bytes()).hexdigest(),
        "competitors": competitors, "competitor_total": len(competitors), "min_competitors": minimum, "profiles": profiles,
        "tenant_suffixes": tenant_suffixes, "own_export_supplied": own_supplied,
        "input_rows": sum(int(str(p["rows"])) for p in profiles), "parsed_rows": len(relations),
        "rejected_rows": len(rejected), "eligible_rows": sum(r["eligible"] for r in relations),
        "unique_referring_domains": len(matrix), "qualified_domains": len(queue),
        "coverage_distribution": {str(level): coverage_counts[level] for level in range(len(competitors), 0, -1)},
        "sort": "competitor count descending; median representative Page ascore descending; domain ascending",
        "limits": ["0 means not observed in these exports, not proven absence",
                   "Payment and self-service publication require separate web evidence",
                   "Page ascore belongs to the selected source page, not domain authority",
                   "Platform tenants are also counted separately in site-matrix.csv",
                   "No live-page or acquisition verification is performed by this script"]}
    out.mkdir(parents=True)
    write_csv(out / "domain-matrix.csv", matrix)
    write_csv(out / "site-matrix.csv", sites)
    write_csv(out / "research-queue.csv", queue, list(matrix[0]) if matrix else ["source_domain", "competitor_count"])
    write_csv(out / "relationships.csv", [as_object(r) for r in relations])
    write_csv(out / "rejected-rows.csv", rejected, ["file", "row", "error", "source_url", "target_url"])
    (out / "run.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return summary


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--min-competitors", type=int, default=3)
    parser.add_argument("--psl", type=Path, default=Path(__file__).resolve().parents[1] / "assets/public_suffix_list.dat")
    args = parser.parse_args()
    result = build(args.manifest, args.out, args.min_competitors, args.psl)
    print(json.dumps({k: result[k] for k in ("input_rows", "parsed_rows", "rejected_rows", "unique_referring_domains",
                                            "qualified_domains", "coverage_distribution")}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
