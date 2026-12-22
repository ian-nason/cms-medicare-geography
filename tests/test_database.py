"""Acceptance tests against the built cms_medicare_geography.duckdb."""
import os
from pathlib import Path

import duckdb
import pytest

DB = Path(os.environ.get(
    "CMS_GEO_DB",
    "/home/inason/datapond-scratch/run-20261222-fable/cms-geo/db/cms_medicare_geography.duckdb"))

pytestmark = pytest.mark.skipif(not DB.exists(), reason="database not built")


@pytest.fixture(scope="module")
def con():
    c = duckdb.connect(str(DB), read_only=True)
    yield c
    c.close()


def test_tables_present(con):
    tables = {r[0] for r in con.execute(
        "SELECT table_name FROM information_schema.tables").fetchall()}
    assert {"geo_variation", "marker_cells", "codebook", "sources",
            "_metadata", "_columns"} <= tables


def test_row_counts(con):
    assert con.execute("SELECT COUNT(*) FROM geo_variation").fetchone()[0] == 36994
    assert con.execute("SELECT COUNT(*) FROM marker_cells").fetchone()[0] == 686853 + 806938
    assert con.execute("SELECT COUNT(*) FROM codebook").fetchone()[0] == 246


def test_years_2014_2024(con):
    years = [r[0] for r in con.execute(
        "SELECT DISTINCT YEAR FROM geo_variation ORDER BY 1").fetchall()]
    assert years == list(range(2014, 2025))


def test_key_unique(con):
    dups = con.execute("""
        SELECT COUNT(*) FROM (SELECT 1 FROM geo_variation
        GROUP BY YEAR, BENE_GEO_LVL, BENE_GEO_DESC, BENE_GEO_CD, BENE_AGE_LVL
        HAVING COUNT(*) > 1)""").fetchone()[0]
    assert dups == 0


def test_semantic_traps(con):
    nat = con.execute("""SELECT BENES_TOTAL_CNT, MA_PRTCPTN_RATE, TOT_MDCR_STDZD_PYMT_PC
        FROM geo_variation
        WHERE YEAR=2024 AND BENE_GEO_LVL='National' AND BENE_AGE_LVL='All'""").fetchone()
    assert int(nat[0]) == 71035683          # US total beneficiaries, 2024
    assert float(nat[1]) == 0.5484          # MA share (fraction of A+B enrollees)
    assert float(nat[2]) == 12553.26        # standardized per-capita payment
    aut = con.execute("""SELECT BENES_TOTAL_CNT FROM geo_variation
        WHERE YEAR=2024 AND BENE_GEO_CD='01001' AND BENE_AGE_LVL='All'""").fetchone()
    assert int(aut[0]) == 12573             # Autauga County, AL


def test_null_marker_bijection_sample(con):
    # a county row known to carry suppression: every NULL has a marker row
    mismatch = con.execute("""
        WITH nulls AS (
          SELECT YEAR, BENE_GEO_LVL, BENE_GEO_DESC, BENE_AGE_LVL,
                 COUNT(*) FILTER (WHERE BENES_IP_CVRD_STAY_CNT IS NULL) AS n
          FROM geo_variation GROUP BY ALL),
        marks AS (
          SELECT YEAR, BENE_GEO_LVL, BENE_GEO_DESC, BENE_AGE_LVL, COUNT(*) AS m
          FROM marker_cells WHERE column_name = 'BENES_IP_CVRD_STAY_CNT' GROUP BY ALL)
        SELECT COUNT(*) FROM nulls
        FULL JOIN marks USING (YEAR, BENE_GEO_LVL, BENE_GEO_DESC, BENE_AGE_LVL)
        WHERE COALESCE(n, 0) <> COALESCE(m, 0)""").fetchone()[0]
    assert mismatch == 0


def test_markers_verbatim(con):
    kinds = dict(con.execute(
        "SELECT marker, COUNT(*) FROM marker_cells GROUP BY 1").fetchall())
    assert kinds == {"*": 686853, "NA": 806938}


def test_county_rows_all_ages_only(con):
    ages = con.execute("SELECT DISTINCT BENE_AGE_LVL FROM geo_variation "
                       "WHERE BENE_GEO_LVL='County'").fetchall()
    assert ages == [("All",)]


def test_ct_vintage_switch(con):
    ct24 = {r[0] for r in con.execute("""SELECT DISTINCT BENE_GEO_CD FROM geo_variation
        WHERE YEAR=2024 AND BENE_GEO_LVL='County' AND BENE_GEO_CD LIKE '09%'""").fetchall()}
    assert "09110" in ct24 and "09001" not in ct24


def test_ma_rate_recompute(con):
    mx = con.execute("""
        SELECT MAX(ABS(MA_PRTCPTN_RATE - CAST(BENES_MA_CNT AS DOUBLE)/BENES_WTH_PTAPTB_CNT))
        FROM geo_variation WHERE MA_PRTCPTN_RATE IS NOT NULL
          AND BENES_MA_CNT IS NOT NULL AND BENES_WTH_PTAPTB_CNT IS NOT NULL""").fetchone()[0]
    assert mx <= 0.00005 + 1e-9


def test_codebook_covers_all_columns(con):
    cols = {r[0] for r in con.execute("""
        SELECT column_name FROM information_schema.columns
        WHERE table_name='geo_variation'""").fetchall()}
    cb = {r[0] for r in con.execute("SELECT variable_name FROM codebook").fetchall()}
    assert cols == cb


def test_sources_pinned(con):
    row = con.execute("""SELECT sha256, bytes FROM sources
        WHERE component='geo_variation_puf'""").fetchone()
    assert row == ("10c8304012da34da3ecfe4caf4548927095f693383814d0e79ce6711b6806fad",
                   57865948)
