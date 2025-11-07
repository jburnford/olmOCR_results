# olmOCR Results Collection Overview

**Generated:** 2025-11-07
**Repository:** olmOCR_results

## Summary

This repository contains OCR-processed results from **274 JSONL files** (with 1,090 individual JSON records) representing historical colonial and agricultural documents. The corpus was processed using the **olmOCR v0.3.4** pipeline across two processing runs in September 2025.

### Quick Statistics

| Metric | Value |
|--------|-------|
| **Total Files** | 274 JSONL files |
| **Total Records** | 1,090 individual JSON documents |
| **Processing Runs** | 2 (September 18 & 24, 2025) |
| **Total Size** | 484.85 MB (485 MB) |
| **Organized Catalog** | 1,090 canonical JSON files |
| **Total Input Tokens** | 158,161,408 (~158.2M) |
| **Total Output Tokens** | 137,682,885 (~137.7M) |
| **Combined Token Usage** | 295,844,293 (~295.8M) |
| **Documents with Fallback Pages** | 28 files |

---

## Processing Runs

### Run 1: 2025-09-18

| Metric | Value |
|--------|-------|
| JSONL Files | 119 |
| Extracted Records | 721 |
| Input Tokens | 80,358,874 (~80.4M) |
| Output Tokens | 98,829,214 (~98.8M) |
| Total Size | 331.63 MB |
| Duplicate Records | 0 |
| Collisions | 0 |

### Run 2: 2025-09-24

| Metric | Value |
|--------|-------|
| JSONL Files | 155 |
| Extracted Records | 369 |
| Input Tokens | 77,802,534 (~77.8M) |
| Output Tokens | 38,853,671 (~38.9M) |
| Total Size | 153.22 MB |
| Duplicate Records | 0 |
| Collisions | 0 |

**Note:** Run 2025-09-24 has fewer extracted records despite more JSONL files, likely indicating processing of smaller documents or different extraction strategies.

---

## Document Series Breakdown

The collection includes several distinct document series:

| Series | Count | Description |
|--------|-------|-------------|
| **iacsl** | 43 | India & Ceylon Agricultural Society (periodicals) |
| **Volume [N]** | 23 | Multi-volume encyclopedia/reference works |
| **tropical** | 20 | Tropical Agriculturist journals (Ceylon) |
| **il_** | 13 | India List series |
| **lbg** | 10 | Library cataloged items |
| **iliol** | 4 | India Office Intelligence Lists |

### Notable Document Examples

- **Encyclopedia Volumes**: Multi-volume reference works spanning topics from "A-AME" through "SUI-ZYM"
- **Agricultural Journals**: Tropical Agriculturist volumes from various years (1880s-1918)
- **Colonial Administrative Records**: India & Ceylon Agricultural Society journals spanning 1870s-1890s
- **Historical Periodicals**: Various India Office Lists and supplementary publications

---

## Technical Metrics

### File Size Distribution

| Size Range | Number of Files |
|------------|-----------------|
| 0-1 MB | 76 |
| 1-2 MB | 117 |
| 2-3 MB | 50 |
| 3-4 MB | 2 |
| 4-5 MB | 6 |
| 5-6 MB | 17 |
| 6-7 MB | 2 |
| 7-8 MB | 4 |

**File Size Statistics:**
- Minimum: 34.5 KB
- Maximum: 7.91 MB
- Average: 1.86 MB

### Token Usage Analysis

- **Average Input Tokens per File**: ~577,229 tokens
- **Average Output Tokens per File**: ~502,482 tokens
- **Output/Input Ratio**: Varies by document complexity
- **Fallback Pages**: 28 files required fallback OCR processing (10.2% of collection)

The high token counts reflect the extensive nature of these historical documents, with encyclopedia volumes and multi-year journal compilations requiring substantial processing resources.

---

## Repository Structure

```
olmOCR_results/
├── extracted_json_runs/          # Per-run extracted JSON files
│   ├── 2025-09-18/              # 721 individual JSON records
│   └── 2025-09-24/              # 369 individual JSON records
├── organized_json/               # 1,090 canonical single-copy files
│   └── [filename].json          # Named by source PDF stem
├── manifests/                    # Metadata and summaries
│   ├── catalog_summary.json     # Catalog generation stats
│   ├── extraction_summary.json  # Per-run extraction metrics
│   └── results_manifest.csv     # Complete metadata catalog
└── scripts/
    └── manage_results.py        # Management utilities
```

### Storage Notes

- All JSON files are tracked using **Git LFS** (Large File Storage)
- Files are committed for demo purposes; may migrate to object storage as collection grows
- Canonical files in `organized_json/` are deduplicated across runs
- Original JSONL files from `olmocr_runs/` directories are not included in this snapshot

---

## Data Quality

### Completeness
- **Zero duplicates** detected across runs
- **Zero collisions** during cataloging
- **No missing source files** in canonical catalog
- **1,090 files written** successfully to organized catalog

### Processing Success
- All files processed with **olmOCR v0.3.4**
- 28 files (10.2%) required fallback page processing
- No failed extractions reported
- Consistent metadata across all records

---

## Historical Context

This collection represents a significant corpus of **British colonial administrative and agricultural documentation** from the late 19th and early 20th centuries, including:

1. **Agricultural Research**: Ceylon (Sri Lanka) Tropical Agriculturist journals documenting colonial agricultural experiments and commodity production
2. **Administrative Records**: India & Ceylon Agricultural Society proceedings tracking colonial governance and land management
3. **Reference Works**: Multi-volume encyclopedias likely used by colonial administrators
4. **Intelligence Reports**: India Office Lists tracking personnel and administrative structures

The temporal range spans roughly **1870-1918**, covering a critical period of British imperial expansion and agricultural modernization in South Asia.

---

## Usage Notes

### Accessing the Data

The OCR results are stored as structured JSON documents containing:
- Full text extraction from source PDFs
- Page-level metadata and structure
- Token usage statistics
- Processing metadata (olmOCR version, timestamps, etc.)

### Manifest Files

The `manifests/results_manifest.csv` provides comprehensive metadata including:
- File paths and SHA1 checksums
- File sizes and line counts
- Source PDF paths
- Token counts (input/output)
- Fallback page indicators
- Duplicate detection flags

### Regenerating Manifests

Use the management script to update manifests after adding new runs:

```bash
python scripts/manage_results.py manifest
python scripts/manage_results.py extract --naming id
python scripts/manage_results.py catalog
```

---

## Future Considerations

- **Storage Migration**: Consider Git LFS alternatives or object storage as collection grows beyond current 485 MB
- **Additional Runs**: Framework supports incremental additions with automatic deduplication
- **Chunking Integration**: These results feed downstream India Office/Colonial Office chunking project
- **Metadata Enrichment**: Consider adding temporal, geographic, or subject metadata for enhanced discoverability

---

## Questions or Issues

For questions about the olmOCR pipeline, see the [original olmOCR repository](https://github.com/allenai/olmocr).

For questions about this specific collection and its organization, refer to the repository README.md and scripts documentation.
