# cms-medicare-geography

The complete CMS **Medicare Geographic Variation by National, State & County**
Public Use File (2014-2024 edition) as one typed DuckDB database.

* Source: [Medicare Geographic Variation - by National, State & County](https://data.cms.gov/summary-statistics-on-use-and-payments/medicare-geographic-comparisons/medicare-geographic-variation-by-national-state-county)
  (CMS Office of Enterprise Data and Analytics, dataset id
  `6219697b-8f6c-4164-bed4-cd9317c58ebc`), pinned by SHA-256 in the `sources`
  table.
* Published database: https://huggingface.co/datasets/Nason/cms-medicare-geography-database
* Data dictionary: [DICTIONARY.md](DICTIONARY.md)

## What is in it

| table | rows | contents |
|---|---|---|
| `geo_variation` | 36,994 | one row per YEAR (2014-2024) x geography x age level, all 241 published measures, typed |
| `marker_cells` | 1,493,791 | every published non-numeric cell verbatim (`*` suppressed, `NA` not available/applicable) |
| `codebook` | 246 | official term names and definitions from the CMS data dictionary PDF |
| `sources` | 8 | pinned identity of the source CSV and captured documentation |

Geography is **beneficiary residence**, not practice location. National, State
and County rows and the three age levels (`All` / `<65` / `>=65`) overlap by
construction - never sum across levels. County rows exist only at the
All-ages level; the age split exists only at National and State level.
State-level units include DC, PR, VI, an aggregate `Territory` row and `ZZ`
(unknown); `Territory` and `ZZ` have NULL `BENE_GEO_CD`, so the unique key is
`(YEAR, BENE_GEO_LVL, BENE_GEO_DESC, BENE_AGE_LVL)`.

Rates and percentages are **fractions of 1** (2024 national MA participation
is `0.5484`). FIPS codes are TEXT with leading zeros and are
**vintage-specific**: Connecticut switches from counties (09001-09015) to
planning regions (09110-09190) within the panel, and states also carry an
`XX-UNKNOWN` county row (code XX000). A NULL measure means the published cell was a marker,
preserved verbatim in `marker_cells`.

Observed (actual) and standardized payments are different measures:
standardized payments remove geographic differences in Medicare payment rates
and are generally lower. Standardization does not adjust for health status,
and the age levels are a row dimension (age grouping), not age
standardization. Payment/utilization measures describe the **Original
Medicare (fee-for-service)** population; `MA_PRTCPTN_RATE = BENES_MA_CNT /
BENES_WTH_PTAPTB_CNT`.

## Use it

```python
import datapond
con = datapond.connect("cms-medicare-geography")
con.sql("""
    SELECT BENE_GEO_DESC, TOT_MDCR_STDZD_PYMT_PC
    FROM db.geo_variation
    WHERE YEAR = 2024 AND BENE_GEO_LVL = 'State' AND BENE_AGE_LVL = 'All'
    ORDER BY 2 DESC LIMIT 10
""").show()
```

## Build it yourself

```bash
uv sync
uv run python build_database.py download   # fetches + verifies the pinned CSV
uv run python build_database.py build      # builds the db and runs all QA gates
uv run pytest tests/                        # acceptance tests on the built db
```

QA gates (all must pass for the build to complete): pinned source identity
(SHA-256 + bytes); structure (246 columns verbatim); row count equal to the
data.cms.gov portal row count, with pinned year/level/age distributions; key
uniqueness; NULL <-> marker bijection; every non-marker cell numeric with
pinned marker censuses; published-ratio recomputation at 4-decimal precision
(MA participation, every payment share, inpatient user share); field-by-field
equality against captured portal API control rows (national 2024, Autauga
County AL 2024, Connecticut 2024); pinned semantic traps; geography/age
structure and county-code vintage checks. Evidence lands in `evidence/`.

Per-capita, per-user and per-1,000 figures are published values whose exact
denominators (fractional person-years; unrounded numerators) are not in the
file; they are preserved, never recomputed.

## Checking for new editions

CMS updates this PUF annually (a new edition replaces the whole file at a new
URL). Check the landing page or
`https://data.cms.gov/data-api/v1/dataset/6219697b-8f6c-4164-bed4-cd9317c58ebc/data/stats`
against `sources`; a byte or row-count change means a new edition, which gets
a fresh build and a new pinned revision. No scheduler is installed.

## License

The data is a U.S. government work (public domain). Cite: Centers for
Medicare & Medicaid Services, Office of Enterprise Data and Analytics,
"Medicare Geographic Variation - by National, State & County" (2014-2024).
