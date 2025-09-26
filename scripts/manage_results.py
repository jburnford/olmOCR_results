#!/usr/bin/env python3
"""Utilities for organizing OCR result batches and generating metadata manifests."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import shutil
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, Iterable, Iterator, List, Optional, Tuple

CHUNK_SIZE = 1 << 20  # 1 MiB


def compute_sha1(path: Path) -> str:
    """Return the SHA1 hex digest for *path* using a streaming read."""
    digest = hashlib.sha1()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(CHUNK_SIZE), b""):
            digest.update(block)
    return digest.hexdigest()


def iter_result_files(directories: Iterable[Path]) -> Iterator[Path]:
    """Yield every `output_*.jsonl` inside the given directories."""
    seen = set()
    for directory in directories:
        for path in directory.glob("output_*.jsonl"):
            if path in seen:
                continue
            seen.add(path)
            yield path


@dataclass
class ResultMetadata:
    path: Path
    sha1: str
    size_bytes: int
    line_count: int
    added: Optional[str]
    source: Optional[str]
    source_file: Optional[str]
    olmocr_version: Optional[str]
    total_input_tokens: Optional[int]
    total_output_tokens: Optional[int]
    total_fallback_pages: Optional[int]

    @property
    def run_label(self) -> str:
        return self.added or "unknown"


def extract_first_record(path: Path) -> Dict[str, object]:
    """Load and return the first JSON line from *path*."""
    with path.open("r", encoding="utf-8") as handle:
        first_line = handle.readline()
    if not first_line:
        raise ValueError(f"{path} is empty")
    return json.loads(first_line)


def gather_metadata(path: Path) -> ResultMetadata:
    """Collect metadata for a result file."""
    record = extract_first_record(path)
    meta = record.get("metadata") or {}
    # Count lines with a streaming read to avoid loading entire files
    with path.open("r", encoding="utf-8") as handle:
        line_count = sum(1 for _ in handle)
    stat = path.stat()
    return ResultMetadata(
        path=path,
        sha1=compute_sha1(path),
        size_bytes=stat.st_size,
        line_count=line_count,
        added=record.get("added"),
        source=record.get("source"),
        source_file=meta.get("Source-File"),
        olmocr_version=meta.get("olmocr-version"),
        total_input_tokens=_safe_int(meta.get("total-input-tokens")),
        total_output_tokens=_safe_int(meta.get("total-output-tokens")),
        total_fallback_pages=_safe_int(meta.get("total-fallback-pages")),
    )


def _safe_int(value: object) -> Optional[int]:
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def organize_results(args: argparse.Namespace) -> None:
    root = Path(args.root).resolve()
    target_root = root / "olmocr_runs"
    target_root.mkdir(parents=True, exist_ok=True)

    sources = [Path(path).resolve() for path in args.sources]

    for source in sources:
        for path in iter_result_files([source]):
            metadata = gather_metadata(path)
            run_dir = target_root / metadata.run_label
            run_dir.mkdir(parents=True, exist_ok=True)
            destination = run_dir / path.name
            if destination == path:
                continue
            if destination.exists():
                existing_sha = compute_sha1(destination)
                if existing_sha == metadata.sha1:
                    if args.remove_duplicates:
                        path.unlink()
                    continue
                raise FileExistsError(
                    f"{destination} already exists with a different digest"
                )
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.move(str(path), str(destination))

    if args.clean_empty:
        for source in sources:
            try:
                next(source.iterdir())
            except StopIteration:
                source.rmdir()
            except FileNotFoundError:
                pass


def iter_jsonl_records(path: Path) -> Iterator[Tuple[int, Dict[str, object]]]:
    """Yield ``(line_number, record)`` pairs for each JSON object in *path*."""

    with path.open("r", encoding="utf-8") as handle:
        for line_number, line in enumerate(handle, 1):
            payload = line.strip()
            if not payload:
                continue
            try:
                yield line_number, json.loads(payload)
            except json.JSONDecodeError as exc:
                raise ValueError(
                    f"{path}: invalid JSON on line {line_number}: {exc}"
                ) from exc


def _sanitize_filename(candidate: str) -> str:
    allowed = set("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789._-")
    cleaned = "".join(ch if ch in allowed else "_" for ch in candidate)
    cleaned = cleaned.strip("._")
    return cleaned or "record"


def _record_source_key(record: Dict[str, object]) -> Optional[str]:
    metadata = record.get("metadata") or {}
    source_file = metadata.get("Source-File") or metadata.get("source_file")
    if source_file:
        stem = Path(str(source_file)).stem
        if stem:
            return _sanitize_filename(stem)
    return None


def _record_basename(record: Dict[str, object], fallback: str, naming: str) -> str:
    record_id = record.get("id") if isinstance(record.get("id"), str) else None
    source_stem = _record_source_key(record)

    if naming == "id" and record_id:
        return _sanitize_filename(record_id)

    if naming == "source-id":
        parts: List[str] = []
        if source_stem:
            parts.append(source_stem)
        if record_id:
            parts.append(_sanitize_filename(record_id))
        if parts:
            return "__".join(parts)

    if naming == "source" and source_stem:
        return source_stem

    # Fallbacks if preferred naming data is missing
    for candidate_key in ("id", "identifier", "name", "title"):
        value = record.get(candidate_key)
        if isinstance(value, str) and value.strip():
            return _sanitize_filename(value.strip())

    if source_stem:
        return source_stem

    return _sanitize_filename(fallback)


def extract_results(args: argparse.Namespace) -> None:
    root = Path(args.root).resolve()
    runs_dir = root / "olmocr_runs"
    if not runs_dir.exists():
        raise SystemExit("olmocr_runs/ not found. Run the organize command first.")

    if args.runs:
        run_labels = args.runs
    else:
        run_labels = sorted(p.name for p in runs_dir.iterdir() if p.is_dir())

    if not run_labels:
        raise SystemExit("No run directories found under olmocr_runs/.")

    output_root = Path(args.output)
    if not output_root.is_absolute():
        output_root = root / output_root
    output_root.mkdir(parents=True, exist_ok=True)

    summary: Dict[str, Dict[str, int]] = {}

    for run in run_labels:
        run_dir = runs_dir / run
        if not run_dir.is_dir():
            print(f"Skipping missing run directory: {run}")
            continue

        run_output = output_root / run
        run_output.mkdir(parents=True, exist_ok=True)

        stats = {
            "jsonl_files": 0,
            "extracted_records": 0,
            "duplicate_records": 0,
            "collisions": 0,
        }

        for jsonl_path in sorted(run_dir.glob("output_*.jsonl")):
            stats["jsonl_files"] += 1
            for line_number, record in iter_jsonl_records(jsonl_path):
                basename = _record_basename(
                    record,
                    f"{jsonl_path.stem}_line{line_number}",
                    args.naming,
                )
                filename = (
                    f"{basename}.json" if not basename.endswith(".json") else basename
                )
                destination = run_output / filename

                serialized = json.dumps(record, ensure_ascii=False, indent=2)
                digest = hashlib.sha1(serialized.encode("utf-8")).hexdigest()

                if destination.exists():
                    existing_digest = compute_sha1(destination)
                    if existing_digest == digest:
                        stats["duplicate_records"] += 1
                        if args.keep_duplicates:
                            alt_base = f"{Path(filename).stem}__dup"
                            counter = 1
                            alt_path = run_output / f"{alt_base}.json"
                            while alt_path.exists():
                                counter += 1
                                alt_path = run_output / f"{alt_base}_{counter}.json"
                            destination = alt_path
                        else:
                            continue
                    else:
                        stats["collisions"] += 1
                        alt_base = f"{Path(filename).stem}__{jsonl_path.stem}"
                        counter = 1
                        alt_path = run_output / f"{alt_base}.json"
                        while alt_path.exists():
                            counter += 1
                            alt_path = run_output / f"{alt_base}_{counter}.json"
                        destination = alt_path

                with destination.open("w", encoding="utf-8") as handle:
                    handle.write(serialized)
                stats["extracted_records"] += 1

        summary[run] = stats
        print(
            f"Run {run}: {stats['jsonl_files']} files, "
            f"{stats['extracted_records']} records, "
            f"{stats['duplicate_records']} duplicates, {stats['collisions']} collisions"
        )

    if args.summary:
        summary_path = Path(args.summary)
        if not summary_path.is_absolute():
            summary_path = root / summary_path
        summary_path.parent.mkdir(parents=True, exist_ok=True)
        with summary_path.open("w", encoding="utf-8") as handle:
            json.dump(summary, handle, indent=2, sort_keys=True)
        print(f"Wrote summary to {summary_path}")


def catalog_results(args: argparse.Namespace) -> None:
    root = Path(args.root).resolve()
    runs_dir = root / "olmocr_runs"
    if not runs_dir.exists():
        raise SystemExit("olmocr_runs/ not found. Run the organize command first.")

    if args.runs:
        run_labels = args.runs
    else:
        run_labels = sorted(p.name for p in runs_dir.iterdir() if p.is_dir())

    if not run_labels:
        raise SystemExit("No run directories found under olmocr_runs/.")

    if args.order == "newest":
        run_labels = sorted(run_labels)
    else:
        run_labels = sorted(run_labels, reverse=True)

    output_dir = Path(args.output)
    if not output_dir.is_absolute():
        output_dir = root / output_dir
    output_dir.mkdir(parents=True, exist_ok=True)

    stats = {
        "written": 0,
        "replaced": 0,
        "unchanged": 0,
        "missing_source": 0,
        "processed_runs": len(run_labels),
    }

    for run in run_labels:
        run_dir = runs_dir / run
        if not run_dir.is_dir():
            continue
        for jsonl_path in sorted(run_dir.glob("output_*.jsonl")):
            for line_number, record in iter_jsonl_records(jsonl_path):
                key = _record_source_key(record)
                if not key:
                    key = _record_basename(
                        record,
                        f"{jsonl_path.stem}_line{line_number}",
                        args.naming,
                    )
                    stats["missing_source"] += 1

                filename = (
                    f"{key}.json" if not key.endswith(".json") else key
                )
                destination = output_dir / filename

                serialized = json.dumps(record, ensure_ascii=False, indent=2)
                digest = hashlib.sha1(serialized.encode("utf-8")).hexdigest()

                if destination.exists():
                    existing_digest = compute_sha1(destination)
                    if existing_digest == digest:
                        stats["unchanged"] += 1
                        continue
                    if args.order == "newest":
                        with destination.open("w", encoding="utf-8") as handle:
                            handle.write(serialized)
                        stats["replaced"] += 1
                    else:
                        stats["unchanged"] += 1
                    continue

                with destination.open("w", encoding="utf-8") as handle:
                    handle.write(serialized)
                stats["written"] += 1

    if args.summary:
        summary_path = Path(args.summary)
        if not summary_path.is_absolute():
            summary_path = root / summary_path
        summary_path.parent.mkdir(parents=True, exist_ok=True)
        with summary_path.open("w", encoding="utf-8") as handle:
            json.dump(stats, handle, indent=2, sort_keys=True)
        print(f"Wrote catalog summary to {summary_path}")

    print(
        "Catalog complete: "
        f"wrote {stats['written']} files, replaced {stats['replaced']}, "
        f"unchanged {stats['unchanged']}, missing source {stats['missing_source']}"
    )


def build_manifest(args: argparse.Namespace) -> None:
    root = Path(args.root).resolve()
    directories = [root / "olmocr_runs"]
    if not directories[0].exists():
        raise SystemExit("No organized runs found. Run the organize command first.")

    rows: List[ResultMetadata] = []
    for path in sorted(directories[0].rglob("output_*.jsonl")):
        rows.append(gather_metadata(path))

    if not rows:
        raise SystemExit("No result files found under olmocr_runs.")

    # Build canonical mapping to flag duplicates by digest
    digest_map: Dict[str, ResultMetadata] = {}
    for row in rows:
        digest_map.setdefault(row.sha1, row)

    output_path = Path(args.output).resolve()
    output_path.parent.mkdir(parents=True, exist_ok=True)

    with output_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(
            [
                "file_path",
                "run_label",
                "sha1",
                "size_bytes",
                "line_count",
                "added",
                "source",
                "source_file",
                "olmocr_version",
                "total_input_tokens",
                "total_output_tokens",
                "total_fallback_pages",
                "is_duplicate",
                "canonical_path",
            ]
        )
        for row in rows:
            canonical = digest_map[row.sha1]
            writer.writerow(
                [
                    row.path.relative_to(root),
                    row.run_label,
                    row.sha1,
                    row.size_bytes,
                    row.line_count,
                    row.added,
                    row.source,
                    row.source_file,
                    row.olmocr_version,
                    row.total_input_tokens,
                    row.total_output_tokens,
                    row.total_fallback_pages,
                    bool(canonical.path != row.path),
                    canonical.path.relative_to(root),
                ]
            )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    subparsers = parser.add_subparsers(dest="command", required=True)

    organize_parser = subparsers.add_parser(
        "organize", help="Move raw output files into run-specific directories"
    )
    organize_parser.add_argument(
        "--root",
        default=Path.cwd(),
        type=Path,
        help="Repository root that should receive the organized runs.",
    )
    organize_parser.add_argument(
        "sources",
        nargs="+",
        help="Directories that currently contain output_*.jsonl files",
    )
    organize_parser.add_argument(
        "--remove-duplicates",
        action="store_true",
        help="Delete the source file if the destination already exists with the same digest.",
    )
    organize_parser.add_argument(
        "--clean-empty",
        action="store_true",
        help="Remove any source directories left empty after organizing.",
    )
    organize_parser.set_defaults(func=organize_results)

    manifest_parser = subparsers.add_parser(
        "manifest", help="Generate a CSV manifest covering all organized runs"
    )
    manifest_parser.add_argument(
        "--root",
        default=Path.cwd(),
        type=Path,
        help="Repository root where olmocr_runs/ is located.",
    )
    manifest_parser.add_argument(
        "--output",
        default=Path("manifests/results_manifest.csv"),
        type=Path,
        help="File path for the generated manifest.",
    )
    manifest_parser.set_defaults(func=build_manifest)

    extract_parser = subparsers.add_parser(
        "extract", help="Extract per-PDF JSON files from organized runs"
    )
    extract_parser.add_argument(
        "--root",
        default=Path.cwd(),
        type=Path,
        help="Repository root containing olmocr_runs/.",
    )
    extract_parser.add_argument(
        "--runs",
        nargs="*",
        help="Optional list of run labels to process (defaults to all).",
    )
    extract_parser.add_argument(
        "--output",
        default=Path("extracted_json_runs"),
        type=Path,
        help="Directory where extracted JSON files should be written.",
    )
    extract_parser.add_argument(
        "--summary",
        type=Path,
        help="Optional path for a JSON summary of extraction statistics.",
    )
    extract_parser.add_argument(
        "--naming",
        choices=("source", "id", "source-id"),
        default="source",
        help="Naming scheme for extracted JSON files (default: source).",
    )
    extract_parser.add_argument(
        "--keep-duplicates",
        action="store_true",
        help="Persist duplicate records instead of skipping when identical content already exists.",
    )
    extract_parser.set_defaults(func=extract_results)

    catalog_parser = subparsers.add_parser(
        "catalog", help="Build a single-copy catalog of OCR JSON files"
    )
    catalog_parser.add_argument(
        "--root",
        default=Path.cwd(),
        type=Path,
        help="Repository root containing olmocr_runs/.",
    )
    catalog_parser.add_argument(
        "--runs",
        nargs="*",
        help="Optional list of run labels to include (defaults to all).",
    )
    catalog_parser.add_argument(
        "--output",
        default=Path("organized_json"),
        type=Path,
        help="Destination directory for single-copy JSON files.",
    )
    catalog_parser.add_argument(
        "--order",
        choices=("newest", "oldest"),
        default="newest",
        help="When duplicates exist, prefer latest (newest) or earliest (oldest) run.",
    )
    catalog_parser.add_argument(
        "--naming",
        choices=("source", "id", "source-id"),
        default="source-id",
        help="Fallback naming scheme when source metadata is missing.",
    )
    catalog_parser.add_argument(
        "--summary",
        type=Path,
        help="Optional path for a JSON summary of catalog statistics.",
    )
    catalog_parser.set_defaults(func=catalog_results)

    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
