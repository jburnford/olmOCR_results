# olmOCR Archive

This repository tracks the raw and post-processed outputs produced by the
**Open Language Model OCR (olmOCR)** pipeline released by the AllenAI team
(see <https://github.com/allenai/olmocr>). We are curating the runs that feed
the India Office / Colonial Office chunking project so downstream researchers
can inspect the full OCR payloads alongside our chunking artefacts.

## Layout

- `olmocr_runs/` — original `output_*.jsonl` drops, grouped by run date.
- `extracted_json_runs/` — per-run expansions where each JSON line becomes its
  own JSON file, named by the record id (useful for spot checking).
- `organized_json/` — canonical single-copy JSON files aggregated across runs;
  each filename mirrors the source PDF stem so it is easy to join with chunking
  results.
- `manifests/` — CSV/JSON manifests summarising token counts, file sizes, and
  extraction statistics.
- `scripts/manage_results.py` — helper CLI for organising raw drops, generating
  manifests, extracting per-run JSON files, and building the single-copy
  catalogue.

## Workflow

1. Drop new `output_*.jsonl` files into a temporary directory.
2. Run `python scripts/manage_results.py organize <new-drop-dir>` to move them
   into `olmocr_runs/<run-date>` (the script derives the date from the metadata).
3. Refresh the manifests and extracted copies:
   ```bash
   python scripts/manage_results.py manifest
   python scripts/manage_results.py extract --naming id
   ```
4. Update the single-copy catalogue for downstream tools:
   ```bash
   python scripts/manage_results.py catalog
   ```

Adjust the command-line flags (see `--help`) if you need different naming
conventions or to point at alternative roots.

## Notes

- The JSON files are committed for now to support demos; when the archive grows
  too large we can revisit storage (e.g., Git LFS, object storage, or trimmed
  history).
- Keep an eye on repository size when adding new runs. The manifests list token
  counts and file sizes to help monitor growth.
