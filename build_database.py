#!/usr/bin/env python3
"""Build cms_medicare_geography.duckdb from the CMS Medicare Geographic
Variation by National, State & County Public Use File (2014-2024 edition).

Source dataset (data.cms.gov, dataset id 6219697b-8f6c-4164-bed4-cd9317c58ebc):
https://data.cms.gov/summary-statistics-on-use-and-payments/medicare-geographic-comparisons/medicare-geographic-variation-by-national-state-county

Commands:
    python build_database.py download   # fetch + verify the pinned CSV
    python build_database.py build      # build the database + run all gates
    python build_database.py validate   # re-run gates on an existing database

The build is pinned to the exact published bytes (SHA-256) of the 2026-04
edition of the "2014-2024 Original Medicare Geographic Variation Public Use
File.csv". Geography is BENEFICIARY RESIDENCE, not practice location. Rows at
different BENE_GEO_LVL (National / State / County) and BENE_AGE_LVL (All /
<65 / >=65) overlap by construction and must never be summed across levels.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SCRATCH = Path(os.environ.get(
    "CMS_GEO_SCRATCH", "/home/inason/datapond-scratch/run-20261222-fable/cms-geo"))
CSV_PATH = SCRATCH / "downloads/geo/geo_variation_2014_2024.csv"
DB_PATH = SCRATCH / "db/cms_medicare_geography.duckdb"

SOURCE = {
    "component": "geo_variation_puf",
    "url": ("https://data.cms.gov/sites/default/files/2026-04/"
            "cc600d1e-d475-4b0e-80dc-1f64c01ca68c/"
            "2014-2024%20Original%20Medicare%20Geographic%20Variation%20Public%20Use%20File.csv"),
    "sha256": "10c8304012da34da3ecfe4caf4548927095f693383814d0e79ce6711b6806fad",
    "bytes": 57865948,
    "http_last_modified": "Wed, 29 Apr 2026 14:14:34 GMT",
    "retrieved_utc": "2026-12-22T18:30:04Z",
}
LANDING = ("https://data.cms.gov/summary-statistics-on-use-and-payments/"
           "medicare-geographic-comparisons/"
           "medicare-geographic-variation-by-national-state-county")
DATASET_UUID = "6219697b-8f6c-4164-bed4-cd9317c58ebc"
API_BASE = f"https://data.cms.gov/data-api/v1/dataset/{DATASET_UUID}/data"

DOC_SOURCES = [
    {"component": "data_dictionary_pdf", "file": "geo-data-dictionary.pdf",
     "url": ("https://data.cms.gov/sites/default/files/2026-05/"
             "267755af-8e26-4bcd-a3ea-fef41c96b7fc/"
             "2014-2024%20Original%20Medicare%20Geographic%20Variation%20Data%20Dictionary.pdf"),
     "note": "official data dictionary for the 2014-2024 edition (parsed into the codebook table)"},
    {"component": "methods_paper_pdf", "file": "geo-methods-paper.pdf",
     "url": ("https://data.cms.gov/sites/default/files/2026-05/"
             "Original%20Medicare%20Geographic%20Variation%20Public%20Use%20File%20Methods%20Paper.pdf"),
     "note": "official methods paper (payment standardization, denominators)"},
    {"component": "catalog_entry", "file": "geo-catalog-entry.json",
     "url": "https://data.cms.gov/data.json",
     "note": "data.cms.gov catalog entry for dataset " + DATASET_UUID},
    {"component": "portal_row_stats", "file": "geo-portal-stats.json",
     "url": API_BASE + "/stats",
     "note": "portal row count at retrieval: total_rows 36994"},
    {"component": "api_control_national_2024", "file": "geo-api-national-2024.json",
     "url": API_BASE + "?filter[YEAR]=2024&filter[BENE_GEO_LVL]=National",
     "note": "portal API control rows (compared field-by-field in GATE H)"},
    {"component": "api_control_autauga_2024", "file": "geo-api-autauga-2024.json",
     "url": API_BASE + "?filter[YEAR]=2024&filter[BENE_GEO_CD]=01001",
     "note": "portal API control row, Autauga County AL (compared field-by-field in GATE H)"},
    {"component": "api_control_ct_2024", "file": "geo-api-ct-2024.json",
     "url": API_BASE + "?filter[YEAR]=2024&filter[BENE_GEO_LVL]=State&filter[BENE_GEO_DESC]=CT",
     "note": "portal API control rows, Connecticut 2024 (compared field-by-field in GATE H)"},
]

ID_COLS = ["YEAR", "BENE_GEO_LVL", "BENE_GEO_DESC", "BENE_GEO_CD", "BENE_AGE_LVL"]
MARKERS = ("*", "NA")

# Pinned structural facts of the published file (verified by the gates).
EXPECTED = {
    "rows": 36994,
    "n_cols": 246,
    "years": {str(y): n for y, n in zip(
        range(2014, 2025),
        [3362, 3363, 3362, 3362, 3362, 3362, 3362, 3364, 3365, 3365, 3365])},
    "levels": {"National": 33, "State": 1815, "County": 35146},
    "ages": {"All": 35762, "<65": 616, ">=65": 616},
    "star_cells": 686853,
    "na_cells": 806938,
}

TABLE_DESCRIPTIONS = {
    "geo_variation": (
        "Medicare Geographic Variation PUF, 2014-2024, one row per YEAR x "
        "geography x age level (national, 50 states + DC + PR + VI + "
        "'Territory' + 'ZZ' unknown, and county of BENEFICIARY RESIDENCE). "
        "All 241 published measures, typed; NULL means the published cell was "
        "a suppression/availability marker ('*' or 'NA'), preserved verbatim "
        "in marker_cells. Never sum across geography or age levels: levels "
        "overlap by construction. Rates and percentages are published as "
        "fractions of 1, not percent. County rows exist only for "
        "BENE_AGE_LVL='All'; the under-65/65-plus split exists only at "
        "National and State level."),
    "marker_cells": (
        "Verbatim non-numeric cells of the published CSV, one row per "
        "(row key, column): marker '*' = suppressed (beneficiary or user "
        "count under 11, per the CMS dictionary); marker 'NA' = not "
        "available/applicable (age-split PQI measures on 'All'-age rows, and "
        "Population-Based Payment Reduction columns before 2017). A cell is "
        "NULL in geo_variation exactly when it appears here; the published "
        "file has no empty cells."),
    "codebook": (
        "Official per-column definitions parsed from the CMS 2014-2024 data "
        "dictionary PDF (term name, definition, dictionary footnotes), plus "
        "the stored type and marker counts per column."),
    "sources": (
        "Pinned identity of the published source CSV and captured "
        "documentation (URL, SHA-256, bytes, retrieval time)."),
}

JOIN_HINTS = {
    "geo_variation.BENE_GEO_CD": "FIPS code as TEXT (keep leading zeros); county codes change meaning by vintage (CT uses planning regions from 2022)",
    "marker_cells.column_name": "geo_variation column of the suppressed cell",
    "codebook.variable_name": "geo_variation column name",
}


def sha256_path(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def download() -> None:
    import requests
    CSV_PATH.parent.mkdir(parents=True, exist_ok=True)
    if CSV_PATH.exists() and sha256_path(CSV_PATH) == SOURCE["sha256"]:
        print(f"already have {CSV_PATH} (sha256 verified)")
        return
    print(f"downloading {SOURCE['url']}")
    with requests.get(SOURCE["url"], stream=True, timeout=120) as r:
        r.raise_for_status()
        tmp = CSV_PATH.with_suffix(".part")
        with open(tmp, "wb") as f:
            for chunk in r.iter_content(1 << 20):
                f.write(chunk)
        os.replace(tmp, CSV_PATH)
    got = sha256_path(CSV_PATH)
    if got != SOURCE["sha256"] or CSV_PATH.stat().st_size != SOURCE["bytes"]:
        raise SystemExit(f"source drift: sha256 {got}, bytes {CSV_PATH.stat().st_size} "
                         f"(expected {SOURCE['sha256']}, {SOURCE['bytes']})")
    print("sha256 + bytes verified")


# ---------------------------------------------------------------------------
# dictionary PDF parsing (layout-mode text committed in evidence/docs)
# ---------------------------------------------------------------------------
PDF_VARNAME_ALIASES = {"ASC_EVENTS_PER_1000_BENES": "ASC_EVNTS_PER_1000_BENES"}  # PDF typo

def parse_codebook(layout_text: str, cols: list[str]) -> tuple[dict, str]:
    colset = set(cols)
    body = layout_text.split("Notes:")[0]
    notes = ""
    if "Notes:" in layout_text:
        notes = layout_text.split("Notes:")[1].split("List of Acronyms:")[0].strip()
    entries, order = {}, []
    term_frags: list[str] = []
    def_frags: list[str] = []
    for raw in body.splitlines():
        line = raw.replace("\f", "")
        if not line.strip():
            continue
        if re.match(r"\s*Term Name\s+Variable Name\s+Definition", line):
            continue
        if "Data Dictionary" in line and "2014-2024" in line:
            continue
        segs = [(m.start(), m.group(0))
                for m in re.finditer(r"\S(?:.*?\S)?(?=\s{3,}|\s*$)", line)]
        var = None
        for pos, seg in segs:
            toks = seg.split()
            hit = next(((i, t) for i, t in enumerate(toks)
                        if PDF_VARNAME_ALIASES.get(t, t) in colset), None)
            if hit is not None:
                i, t = hit
                var = PDF_VARNAME_ALIASES.get(t, t)
                left, right = " ".join(toks[:i]), " ".join(toks[i + 1:])
                if left:
                    term_frags.append(left)
                if right:
                    def_frags.append(right)
            elif pos < 60:
                term_frags.append(seg)
            else:
                def_frags.append(seg)
        if var:
            if var in entries:
                raise SystemExit(f"codebook parse: duplicate variable {var}")
            entries[var] = {"term": " ".join(term_frags),
                            "definition": " ".join(def_frags)}
            order.append(var)
            term_frags, def_frags = [], []
    if term_frags or def_frags:
        raise SystemExit(f"codebook parse: trailing fragments {term_frags} {def_frags}")
    if order != cols:
        missing = [c for c in cols if c not in entries]
        raise SystemExit(f"codebook parse: order mismatch / missing {missing}")
    tidy = lambda s: re.sub(r"(\d)- (\d)", r"\1-\2", re.sub(r"\s+", " ", s)).strip()
    for v in order:
        entries[v] = {"term": tidy(entries[v]["term"]),
                      "definition": tidy(entries[v]["definition"])}
        if not entries[v]["definition"]:
            raise SystemExit(f"codebook parse: empty definition for {v}")
    return entries, re.sub(r"\s+", " ", notes)


FOOTNOTES = {
    "*": ("Original Medicare (OM) refers to the traditional Medicare "
          "Fee-for-Service (FFS) program covering Part A and Part B."),
    "**": "Data is suppressed for Puerto Rico, the Virgin Islands, and all other U.S. territories.",
    "***": "Data is only available for 2017-2024.",
}


def build() -> None:
    import duckdb
    from datapond_build import connect
    from datapond_build.metadata import (build_columns_table, ensure_metadata,
                                         export_dictionary)
    from datapond_build.publish import detect_build_provenance

    if sha256_path(CSV_PATH) != SOURCE["sha256"]:
        raise SystemExit("GATE A FAILED: source CSV sha256 mismatch - re-run download")
    print("GATE A source identity: sha256 + bytes match pins")

    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    con = connect(DB_PATH, fresh=True, memory_limit="3GB", threads=2)

    con.execute(f"""
        CREATE TEMP TABLE raw AS
        SELECT * FROM read_csv('{CSV_PATH}', all_varchar=true, header=true,
                               sample_size=-1, strict_mode=true)
    """)
    cols = [r[0] for r in con.execute("DESCRIBE raw").fetchall()]
    measure_cols = [c for c in cols if c not in ID_COLS]
    assert cols[:5] == ID_COLS, cols[:5]
    if len(cols) != EXPECTED["n_cols"]:
        raise SystemExit(f"GATE B FAILED: {len(cols)} columns, expected {EXPECTED['n_cols']}")
    print(f"GATE B structure: {len(cols)} columns, id columns verbatim")

    results: dict = {}

    # ---- long view of measure cells (for markers + typing) -------------------
    con.execute(f"""
        CREATE TEMP TABLE long AS
        SELECT YEAR, BENE_GEO_LVL, BENE_GEO_DESC, BENE_GEO_CD, BENE_AGE_LVL, name, value
        FROM (UNPIVOT raw ON {", ".join(measure_cols)} INTO NAME name VALUE value)
    """)
    n_null_raw = con.execute("SELECT COUNT(*) FROM long WHERE value IS NULL OR value=''").fetchone()[0]
    if n_null_raw:
        raise SystemExit(f"GATE F FAILED: {n_null_raw} empty measure cells (expected none)")
    bad = con.execute("SELECT COUNT(*) FROM long WHERE value NOT IN ('*','NA') "
                      "AND TRY_CAST(value AS DOUBLE) IS NULL").fetchone()[0]
    if bad:
        raise SystemExit(f"GATE F FAILED: {bad} non-marker cells do not parse as numbers")
    stars, nas = con.execute("SELECT COUNT(*) FILTER (WHERE value='*'), "
                             "COUNT(*) FILTER (WHERE value='NA') FROM long").fetchone()
    if (stars, nas) != (EXPECTED["star_cells"], EXPECTED["na_cells"]):
        raise SystemExit(f"GATE F FAILED: markers {stars}/{nas} != pinned "
                         f"{EXPECTED['star_cells']}/{EXPECTED['na_cells']}")
    maxfrac = con.execute("SELECT MAX(LENGTH(split_part(value,'.',2))) FROM long "
                          "WHERE value NOT IN ('*','NA') AND value LIKE '%.%'").fetchone()[0]
    maxint = con.execute("SELECT MAX(LENGTH(split_part(value,'.',1))) FROM long "
                         "WHERE value NOT IN ('*','NA')").fetchone()[0]
    negs = con.execute("SELECT COUNT(*) FROM long WHERE value LIKE '-%'").fetchone()[0]
    if maxfrac > 4 or maxint > 12 or negs:
        raise SystemExit(f"GATE F FAILED: scale drift frac={maxfrac} int={maxint} neg={negs}")
    print(f"GATE F cells: no empties; all non-marker numeric; '*'={stars:,} 'NA'={nas:,}; "
          f"max scale {maxint}+{maxfrac}, no negatives")
    results["F_cells"] = {"star": stars, "na": nas, "max_int_digits": maxint,
                          "max_frac_digits": maxfrac}

    # integer-only columns -> BIGINT, others -> DECIMAL(18,4)
    col_kind = {name: ("BIGINT" if ok else "DECIMAL(18,4)") for name, ok in con.execute("""
        SELECT name, bool_and(value NOT LIKE '%.%') FROM long
        WHERE value NOT IN ('*','NA') GROUP BY name
    """).fetchall()}
    for c in measure_cols:  # a column that is marker-everywhere would be absent
        col_kind.setdefault(c, "DECIMAL(18,4)")

    # ---- geo_variation --------------------------------------------------------
    typed = ",\n            ".join(
        f'CASE WHEN "{c}" IN (\'*\',\'NA\') THEN NULL ELSE CAST("{c}" AS {col_kind[c]}) END AS "{c}"'
        for c in measure_cols)
    con.execute(f"""
        CREATE TABLE geo_variation AS
        SELECT CAST(YEAR AS INTEGER) AS YEAR, BENE_GEO_LVL, BENE_GEO_DESC,
               BENE_GEO_CD, BENE_AGE_LVL,
            {typed}
        FROM raw
    """)

    # ---- marker_cells ---------------------------------------------------------
    con.execute("""
        CREATE TABLE marker_cells AS
        SELECT CAST(YEAR AS INTEGER) AS YEAR, BENE_GEO_LVL, BENE_GEO_DESC,
               BENE_GEO_CD, BENE_AGE_LVL, name AS column_name, value AS marker
        FROM long WHERE value IN ('*','NA')
        ORDER BY YEAR, BENE_GEO_LVL, BENE_GEO_DESC, BENE_AGE_LVL, column_name
    """)

    # ---- gates C/D/E ----------------------------------------------------------
    n = con.execute("SELECT COUNT(*) FROM geo_variation").fetchone()[0]
    if n != EXPECTED["rows"]:
        raise SystemExit(f"GATE C FAILED: {n} rows != {EXPECTED['rows']}")
    years = dict(con.execute("SELECT CAST(YEAR AS VARCHAR), COUNT(*) FROM geo_variation GROUP BY 1").fetchall())
    levels = dict(con.execute("SELECT BENE_GEO_LVL, COUNT(*) FROM geo_variation GROUP BY 1").fetchall())
    ages = dict(con.execute("SELECT BENE_AGE_LVL, COUNT(*) FROM geo_variation GROUP BY 1").fetchall())
    if years != EXPECTED["years"] or levels != EXPECTED["levels"] or ages != EXPECTED["ages"]:
        raise SystemExit(f"GATE C FAILED: distributions drifted {years} {levels} {ages}")
    print(f"GATE C rows: {n:,} == portal total_rows; years 2014-2024 all present")
    results["C_rows"] = {"rows": n, "years": years, "levels": levels, "ages": ages}

    dups_full = con.execute("""
        SELECT COUNT(*) FROM (SELECT 1 FROM geo_variation
        GROUP BY YEAR, BENE_GEO_LVL, BENE_GEO_DESC, BENE_GEO_CD, BENE_AGE_LVL
        HAVING COUNT(*) > 1)""").fetchone()[0]
    dup4 = con.execute("""
        SELECT COUNT(*), COALESCE(bool_and(cd_null), true) FROM (
          SELECT bool_and(BENE_GEO_CD IS NULL) AS cd_null FROM geo_variation
          GROUP BY YEAR, BENE_GEO_LVL, BENE_GEO_CD, BENE_AGE_LVL HAVING COUNT(*) > 1)""").fetchone()
    nullcd = con.execute("""SELECT BENE_GEO_LVL, BENE_GEO_DESC, COUNT(*) FROM geo_variation
        WHERE BENE_GEO_CD IS NULL GROUP BY 1,2 ORDER BY 1,2""").fetchall()
    if dups_full != 0:
        raise SystemExit("GATE D FAILED: 5-part key not unique")
    if dup4[0] != 33 or not dup4[1]:
        raise SystemExit(f"GATE D FAILED: 4-part key dup groups {dup4} (expected 33, all NULL-code)")
    if sorted(nullcd) != sorted([("National", "National", 33), ("State", "Territory", 33), ("State", "ZZ", 33)]):
        raise SystemExit(f"GATE D FAILED: unexpected NULL-code rows {nullcd}")
    print("GATE D key: (YEAR, lvl, desc, cd, age) unique; 4-part key unique except "
          "the 33 NULL-code groups (National + State 'Territory'/'ZZ')")
    results["D_key"] = {"five_part_dup_groups": 0, "four_part_dup_groups": dup4[0],
                        "null_code_rows": [list(r) for r in nullcd]}

    typed_nulls = con.execute("SELECT " + " + ".join(
        f'COUNT(*) FILTER (WHERE "{c}" IS NULL)' for c in measure_cols) +
        " FROM geo_variation").fetchone()[0]
    mk = con.execute("SELECT COUNT(*) FROM marker_cells").fetchone()[0]
    if typed_nulls != mk or mk != stars + nas:
        raise SystemExit(f"GATE E FAILED: typed NULLs {typed_nulls} != marker rows {mk}")
    print(f"GATE E NULL<->marker bijection: {typed_nulls:,} typed NULLs == {mk:,} marker rows")
    results["E_bijection"] = {"typed_nulls": typed_nulls, "marker_rows": mk}

    # ---- GATE G: published ratios at documented precision (4 dp, fractions) ---
    # half-ulp of the published 4-decimal rounding (5e-5) plus publisher
    # rounding slack: the observed maximum is 5.005e-5 on payment shares,
    # consistent with CMS rounding from unrounded intermediates.
    tol = 0.000052
    checks = []
    mx = con.execute("""
        SELECT MAX(ABS(MA_PRTCPTN_RATE - CAST(BENES_MA_CNT AS DOUBLE)/BENES_WTH_PTAPTB_CNT)), COUNT(*)
        FROM geo_variation WHERE MA_PRTCPTN_RATE IS NOT NULL
          AND BENES_MA_CNT IS NOT NULL AND BENES_WTH_PTAPTB_CNT IS NOT NULL""").fetchone()
    checks.append(("MA_PRTCPTN_RATE = BENES_MA_CNT / BENES_WTH_PTAPTB_CNT", *mx))
    if mx[0] is None or mx[0] > tol:
        raise SystemExit(f"GATE G FAILED: MA rate recompute max err {mx}")
    pct_pairs = [(c, c.replace("_PCT", "_AMT")) for c in measure_cols
                 if c.endswith("_PYMT_PCT") and c.replace("_PCT", "_AMT") in col_kind]
    tot_for = lambda a: "TOT_MDCR_STDZD_PYMT_AMT" if "_STDZD_" in a else "TOT_MDCR_PYMT_AMT"
    for pct, amt in pct_pairs:
        mx = con.execute(f"""
            SELECT MAX(ABS("{pct}" - CAST("{amt}" AS DOUBLE)/"{tot_for(amt)}")), COUNT(*)
            FROM geo_variation WHERE "{pct}" IS NOT NULL AND "{amt}" IS NOT NULL
              AND "{tot_for(amt)}" IS NOT NULL""").fetchone()
        checks.append((f"{pct} = {amt} / {tot_for(amt)}", *mx))
        if mx[0] is None or mx[0] > tol:
            raise SystemExit(f"GATE G FAILED: {pct} recompute max err {mx}")
    mx = con.execute("""
        SELECT MAX(ABS(BENES_IP_PCT - CAST(BENES_IP_CVRD_STAY_CNT AS DOUBLE)/BENES_OM_CNT)), COUNT(*)
        FROM geo_variation WHERE BENES_IP_PCT IS NOT NULL
          AND BENES_IP_CVRD_STAY_CNT IS NOT NULL AND BENES_OM_CNT IS NOT NULL""").fetchone()
    checks.append(("BENES_IP_PCT = BENES_IP_CVRD_STAY_CNT / BENES_OM_CNT", *mx))
    if mx[0] is None or mx[0] > tol:
        raise SystemExit(f"GATE G FAILED: BENES_IP_PCT recompute {mx}")
    mx = con.execute("""
        SELECT MIN(BENE_FEML_PCT + BENE_MALE_PCT), MAX(BENE_FEML_PCT + BENE_MALE_PCT)
        FROM geo_variation WHERE BENE_FEML_PCT IS NOT NULL AND BENE_MALE_PCT IS NOT NULL""").fetchone()
    checks.append(("BENE_FEML_PCT + BENE_MALE_PCT in [0.9990, 1.0010]", float(mx[0]), float(mx[1])))
    if not (0.999 <= float(mx[0]) and float(mx[1]) <= 1.001):
        raise SystemExit(f"GATE G FAILED: sex shares {mx}")
    print(f"GATE G ratios: {len(checks)} recomputations hold at published 4-dp precision "
          "(per-capita / per-user / per-1000 figures use person-year or unrounded "
          "numerators and are NOT recomputable from published columns - documented)")
    results["G_ratios"] = [{"check": c[0], "max_abs_err_or_min": c[1], "n_or_max": c[2]} for c in checks]

    # ---- GATE H: portal API control rows, field by field ----------------------
    def api_rows(fname: str) -> list[dict]:
        return json.loads((HERE / "evidence/docs" / fname).read_text())
    api_checked = 0
    for fname in ["geo-api-national-2024.json", "geo-api-autauga-2024.json", "geo-api-ct-2024.json"]:
        for row in api_rows(fname):
            got = con.execute("""
                SELECT * FROM raw WHERE YEAR=? AND BENE_GEO_LVL=? AND BENE_AGE_LVL=?
                  AND BENE_GEO_DESC=?""",
                [row["YEAR"], row["BENE_GEO_LVL"], row["BENE_AGE_LVL"], row["BENE_GEO_DESC"]]).fetchall()
            if len(got) != 1:
                raise SystemExit(f"GATE H FAILED: control row not unique for {fname}")
            mine = dict(zip(cols, got[0]))
            for k, v in row.items():
                ours = mine.get(k)
                ours = "" if ours is None else ours
                if str(ours) != str(v):
                    raise SystemExit(f"GATE H FAILED: {fname} field {k}: csv={ours!r} api={v!r}")
            api_checked += 1
    print(f"GATE H portal controls: {api_checked} API rows (national 2024 x3 ages, "
          "Autauga County AL 2024, CT state 2024 x3 ages) equal the CSV field-by-field")
    results["H_portal_controls"] = {"rows_compared": api_checked, "fields_per_row": len(cols)}

    # ---- GATE I: semantic traps (pinned literals) ------------------------------
    nat = con.execute("""SELECT BENES_TOTAL_CNT, BENES_MA_CNT, BENES_WTH_PTAPTB_CNT,
        MA_PRTCPTN_RATE, TOT_MDCR_STDZD_PYMT_PC FROM geo_variation
        WHERE YEAR=2024 AND BENE_GEO_LVL='National' AND BENE_AGE_LVL='All'""").fetchone()
    aut = con.execute("""SELECT BENES_TOTAL_CNT, MA_PRTCPTN_RATE FROM geo_variation
        WHERE YEAR=2024 AND BENE_GEO_CD='01001' AND BENE_AGE_LVL='All'""").fetchone()
    traps = {
        "national_2024_benes_total": (int(nat[0]), 71035683),
        "national_2024_ma_share": (float(nat[3]), 0.5484),
        "national_2024_stdzd_pymt_pc": (float(nat[4]), 12553.26),
        "autauga_al_2024_benes_total": (int(aut[0]), 12573),
        "autauga_al_2024_ma_share": (float(aut[1]), 0.6381),
    }
    for k, (got, want) in traps.items():
        if got != want:
            raise SystemExit(f"GATE I FAILED: {k} = {got}, expected {want}")
    print("GATE I semantic traps: US total 71,035,683; Autauga AL 12,573; "
          "national MA share 0.5484 (of A+B enrollees, a fraction not a percent)")
    results["I_traps"] = {k: v[0] for k, v in traps.items()}

    # ---- GATE J: geography/age structure + county-code vintages ---------------
    co_age = con.execute("SELECT DISTINCT BENE_AGE_LVL FROM geo_variation "
                         "WHERE BENE_GEO_LVL='County'").fetchall()
    if co_age != [("All",)]:
        raise SystemExit(f"GATE J FAILED: county age levels {co_age}")
    ct21 = [r[0] for r in con.execute("""SELECT DISTINCT BENE_GEO_CD FROM geo_variation
        WHERE BENE_GEO_LVL='County' AND BENE_GEO_CD LIKE '09%' AND YEAR=2021 ORDER BY 1""").fetchall()]
    ct24 = [r[0] for r in con.execute("""SELECT DISTINCT BENE_GEO_CD FROM geo_variation
        WHERE BENE_GEO_LVL='County' AND BENE_GEO_CD LIKE '09%' AND YEAR=2024 ORDER BY 1""").fetchall()]
    ct_switch = con.execute("""SELECT YEAR, MIN(BENE_GEO_CD), MAX(BENE_GEO_CD) FROM geo_variation
        WHERE BENE_GEO_LVL='County' AND BENE_GEO_CD LIKE '09%' AND BENE_GEO_CD <> '09000'
        GROUP BY 1 ORDER BY 1""").fetchall()
    if "09001" not in ct21 or "09110" not in ct24 or "09001" in ct24:
        raise SystemExit(f"GATE J FAILED: CT vintage expectation {ct21} {ct24}")
    lead0 = con.execute("""SELECT COUNT(*) FROM geo_variation
        WHERE BENE_GEO_LVL='County' AND BENE_GEO_CD LIKE '0%'""").fetchone()[0]
    print(f"GATE J structure: county rows are All-age only; FIPS stored as TEXT "
          f"({lead0:,} county rows keep leading zeros); CT county codes switch from "
          "counties to planning regions within the panel - codes are vintage-specific")
    results["J_structure"] = {"county_age_levels": ["All"], "county_leading_zero_rows": lead0,
                              "ct_codes_by_year": [[r[0], r[1], r[2]] for r in ct_switch]}

    # ---- codebook --------------------------------------------------------------
    layout_txt = (HERE / "evidence/docs/geo-data-dictionary-layout.txt").read_text()
    entries, notes = parse_codebook(layout_txt, cols)
    con.execute("""CREATE TABLE codebook (
        variable_name VARCHAR, term_name VARCHAR, definition VARCHAR,
        stored_type VARCHAR, suppressed_cells BIGINT, na_cells BIGINT,
        footnote VARCHAR, dictionary_note VARCHAR)""")
    percol = {r[0]: (r[1], r[2]) for r in con.execute(
        "SELECT name, COUNT(*) FILTER (WHERE value='*'), COUNT(*) FILTER (WHERE value='NA') "
        "FROM long GROUP BY 1").fetchall()}
    for c in cols:
        term = entries[c]["term"]
        foot = None
        for m in ("***", "**", "*"):
            if term.endswith(m):
                foot = FOOTNOTES[m]
                break
        stored = ("INTEGER" if c == "YEAR" else "VARCHAR") if c in ID_COLS else col_kind[c]
        s, na = percol.get(c, (0, 0))
        con.execute("INSERT INTO codebook VALUES (?,?,?,?,?,?,?,?)", [
            c, term, entries[c]["definition"], stored,
            None if c in ID_COLS else s, None if c in ID_COLS else na,
            foot, notes if c == "BENES_TOTAL_CNT" else None])
    nc = con.execute("SELECT COUNT(*) FROM codebook").fetchone()[0]
    assert nc == len(cols), nc
    print(f"codebook: {nc} columns documented from the official PDF dictionary")

    # ---- sources ---------------------------------------------------------------
    con.execute("""CREATE TABLE sources (
        component VARCHAR, role VARCHAR, url VARCHAR, sha256 VARCHAR, bytes BIGINT,
        retrieved_utc VARCHAR, http_last_modified VARCHAR, note VARCHAR)""")
    con.execute("INSERT INTO sources VALUES (?,?,?,?,?,?,?,?)", [
        SOURCE["component"], "data", SOURCE["url"], SOURCE["sha256"], SOURCE["bytes"],
        SOURCE["retrieved_utc"], SOURCE["http_last_modified"],
        "2014-2024 edition published 2026-04 (catalog 'modified' 2026-05-15); "
        "landing page " + LANDING])
    doc_hashes = {}
    sha_file = HERE / "evidence/docs/docs.sha256"
    if sha_file.exists():
        for ln in sha_file.read_text().splitlines():
            h, _, name = ln.partition("  ")
            doc_hashes[name.strip()] = h
    for d in DOC_SOURCES:
        fp = HERE / "evidence/docs" / d["file"]
        con.execute("INSERT INTO sources VALUES (?,?,?,?,?,?,NULL,?)", [
            d["component"], "documentation", d["url"],
            doc_hashes.get(d["file"]) or (sha256_path(fp) if fp.exists() else None),
            fp.stat().st_size if fp.exists() else None,
            SOURCE["retrieved_utc"], d["note"]])

    # ---- metadata / dictionary / receipt ---------------------------------------
    all_tables = ["geo_variation", "marker_cells", "codebook", "sources"]
    ensure_metadata(con, descriptions=TABLE_DESCRIPTIONS, tables=all_tables,
                    source_url=LANDING,
                    license="Public domain (U.S. government work)", replace=True)
    build_columns_table(con, tables=all_tables, join_hints=JOIN_HINTS)
    export_dictionary(con, HERE / "DICTIONARY.md",
                      title="cms-medicare-geography Data Dictionary",
                      intro=[
        "Source: [Medicare Geographic Variation - by National, State & County]"
        f"({LANDING}) (CMS OEDA), 2014-2024 edition, pinned by SHA-256 in `sources`.",
        "",
        "Geography is **beneficiary residence**, not practice location. National,",
        "State and County rows, and the three age levels (All / <65 / >=65),",
        "overlap by construction: **never sum across levels**. County rows exist",
        "only for the All-ages level; the age split exists only at National and",
        "State level. State-level units include DC, PR, VI, an aggregate",
        "'Territory' row and 'ZZ' (unknown); 'Territory' and 'ZZ' have NULL",
        "BENE_GEO_CD, so the unique key is (YEAR, BENE_GEO_LVL, BENE_GEO_DESC,",
        "BENE_AGE_LVL).",
        "",
        "FIPS codes are TEXT with leading zeros and are **vintage-specific**:",
        "Connecticut switches from counties (09001-09015) to planning regions",
        "(09110-09190) within the panel; every state also has an 'XX-UNKNOWN'",
        "county row (code ending 000 or 999 by vintage). Match counties on",
        "(YEAR, BENE_GEO_CD), never on code alone across years.",
        "",
        "Rates/percentages are fractions of 1 (national 2024 MA participation is",
        "0.5484, i.e. 54.84% of beneficiaries with Part A and Part B).",
        "MA_PRTCPTN_RATE = BENES_MA_CNT / BENES_WTH_PTAPTB_CNT, verified at the",
        "published 4-decimal precision, as are all *_PYMT_PCT payment shares.",
        "Per-capita, per-user and per-1,000 figures are published values whose",
        "denominators (fractional person-years / user counts with unrounded",
        "numerators) do not allow exact recomputation from published columns.",
        "'Observed' (actual) and 'standardized' payments are different measures:",
        "standardized payments remove geographic payment-rate differences and",
        "are generally lower; standardization does NOT adjust for health status",
        "(age grouping is a row dimension; it is not age standardization).",
        "",
        "A NULL measure means the published cell was a marker, preserved",
        "verbatim in `marker_cells`: '*' = suppressed (count under 11),",
        "'NA' = not available/applicable (age-split PQI columns on All-age rows;",
        "Population-Based Payment Reduction columns before 2017).",
        "Beneficiary counts here are full-year-enrollment counts defined by this",
        "PUF's methodology and differ by design from the point-in-time monthly",
        "counts in the Medicare Monthly Enrollment dataset.",
                      ])

    receipt = detect_build_provenance(
        command="python build_database.py download && python build_database.py build")
    (HERE / "evidence").mkdir(exist_ok=True)
    (HERE / "evidence/build-receipt.json").write_text(json.dumps(receipt, indent=2) + "\n")

    counts = {t: con.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0] for t in all_tables}
    results["table_rows"] = counts
    (HERE / "evidence/validation.json").write_text(json.dumps(
        {"dataset": "cms-medicare-geography", "source": SOURCE,
         "quality_results": results, "quality_failures": []},
        indent=2, default=str) + "\n")

    # source manifest for publish
    (HERE / "evidence/source-manifest.json").write_text(json.dumps({
        "dataset": "cms-medicare-geography",
        "edition": "2014-2024 PUF (published 2026-04, catalog modified 2026-05-15)",
        "landing_page": LANDING,
        "dataset_uuid": DATASET_UUID,
        "files": [SOURCE],
        "documentation": [{"component": d["component"], "url": d["url"],
                           "sha256": doc_hashes.get(d["file"]), "note": d["note"]}
                          for d in DOC_SOURCES],
    }, indent=2) + "\n")

    con.close()
    print("tables:", counts)
    print(f"built {DB_PATH} ({DB_PATH.stat().st_size:,} bytes)")


def validate() -> None:
    """Light re-validation of an existing database file."""
    import duckdb
    con = duckdb.connect(str(DB_PATH), read_only=True)
    n = con.execute("SELECT COUNT(*) FROM geo_variation").fetchone()[0]
    mk = con.execute("SELECT COUNT(*) FROM marker_cells").fetchone()[0]
    assert n == EXPECTED["rows"] and mk == EXPECTED["star_cells"] + EXPECTED["na_cells"], (n, mk)
    nat = con.execute("""SELECT BENES_TOTAL_CNT, MA_PRTCPTN_RATE FROM geo_variation
        WHERE YEAR=2024 AND BENE_GEO_LVL='National' AND BENE_AGE_LVL='All'""").fetchone()
    assert int(nat[0]) == 71035683 and float(nat[1]) == 0.5484, nat
    print(f"validate OK: {n:,} rows, {mk:,} marker cells, national traps hold")


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "download":
        download()
    elif cmd == "build":
        build()
    elif cmd == "validate":
        validate()
    else:
        raise SystemExit(__doc__)
