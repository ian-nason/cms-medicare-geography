# cms-medicare-geography Data Dictionary

Source: [Medicare Geographic Variation - by National, State & County](https://data.cms.gov/summary-statistics-on-use-and-payments/medicare-geographic-comparisons/medicare-geographic-variation-by-national-state-county) (CMS OEDA), 2014-2024 edition, pinned by SHA-256 in `sources`.

Geography is **beneficiary residence**, not practice location. National,
State and County rows, and the three age levels (All / <65 / >=65),
overlap by construction: **never sum across levels**. County rows exist
only for the All-ages level; the age split exists only at National and
State level. State-level units include DC, PR, VI, an aggregate
'Territory' row and 'ZZ' (unknown); 'Territory' and 'ZZ' have NULL
BENE_GEO_CD, so the unique key is (YEAR, BENE_GEO_LVL, BENE_GEO_DESC,
BENE_AGE_LVL).

FIPS codes are TEXT with leading zeros and are **vintage-specific**:
Connecticut switches from counties (09001-09015) to planning regions
(09110-09190) within the panel; states also carry an 'XX-UNKNOWN'
county row (code XX000). Match counties on
(YEAR, BENE_GEO_CD), never on code alone across years.

Rates/percentages are fractions of 1 (national 2024 MA participation is
0.5484, i.e. 54.84% of beneficiaries with Part A and Part B).
MA_PRTCPTN_RATE = BENES_MA_CNT / BENES_WTH_PTAPTB_CNT, verified at the
published 4-decimal precision, as are all *_PYMT_PCT payment shares.
Per-capita, per-user and per-1,000 figures are published values whose
denominators (fractional person-years / user counts with unrounded
numerators) do not allow exact recomputation from published columns.
'Observed' (actual) and 'standardized' payments are different measures:
standardized payments remove geographic payment-rate differences and
are generally lower; standardization does NOT adjust for health status
(age grouping is a row dimension; it is not age standardization).

A NULL measure means the published cell was a marker, preserved
verbatim in `marker_cells`: '*' = suppressed (count under 11),
'NA' = not available/applicable (age-split PQI columns on All-age rows;
Population-Based Payment Reduction columns before 2017).
Beneficiary counts here are full-year-enrollment counts defined by this
PUF's methodology and differ by design from the point-in-time monthly
counts in the Medicare Monthly Enrollment dataset.

## codebook

Official per-column definitions parsed from the CMS 2014-2024 data dictionary PDF (term name, definition, dictionary footnotes), plus the stored type and marker counts per column.

Rows: 246

| Column | Type | Nulls | Example | Join |
|--------|------|-------|---------|------|
| variable_name | VARCHAR | 0.0% | ACUTE_HOSP_READMSN_CNT |  |
| term_name | VARCHAR | 0.0% | # ASC Users |  |
| definition | VARCHAR | 0.0% | Actual Original Medicare payment for Ambulatory Surgery Center (ASC) services... |  |
| stored_type | VARCHAR | 0.0% | BIGINT |  |
| suppressed_cells | BIGINT | 2.0% | 1119 |  |
| na_cells | BIGINT | 2.0% | 0 |  |
| footnote | VARCHAR | 98.4% | Data is only available for 2017-2024. |  |
| dictionary_note | VARCHAR | 99.6% | All variables are suppressed where the count of beneficiaries or count of use... |  |

## geo_variation

Medicare Geographic Variation PUF, 2014-2024, one row per YEAR x geography x age level (national, 50 states + DC + PR + VI + 'Territory' + 'ZZ' unknown, and county of BENEFICIARY RESIDENCE). All 241 published measures, typed; NULL means the published cell was a suppression/availability marker ('*' or 'NA'), preserved verbatim in marker_cells. Never sum across geography or age levels: levels overlap by construction. Rates and percentages are published as fractions of 1, not percent. County rows exist only for BENE_AGE_LVL='All'; the under-65/65-plus split exists only at National and State level.

Rows: 36,994

| Column | Type | Nulls | Example | Join |
|--------|------|-------|---------|------|
| YEAR | INTEGER | 0.0% | 2014 |  |
| BENE_GEO_LVL | VARCHAR | 0.0% | County |  |
| BENE_GEO_DESC | VARCHAR | 0.0% | AK |  |
| BENE_GEO_CD | VARCHAR | 0.3% | 01 |  |
| BENE_AGE_LVL | VARCHAR | 0.0% | <65 |  |
| BENES_TOTAL_CNT | BIGINT | 1.7% | 100 |  |
| BENES_WTH_PTAPTB_CNT | BIGINT | 3.4% | 100 |  |
| BENES_OM_CNT | BIGINT | 1.7% | 100 |  |
| BENES_MA_CNT | BIGINT | 3.4% | 0 |  |
| MA_PRTCPTN_RATE | DECIMAL(18,4) | 3.4% | 0.0000 |  |
| BENE_AVG_AGE | BIGINT | 1.7% | 48 |  |
| BENE_FEML_PCT | DECIMAL(18,4) | 1.8% | 0.3846 |  |
| BENE_MALE_PCT | DECIMAL(18,4) | 1.8% | 0.3636 |  |
| BENE_RACE_WHT_PCT | DECIMAL(18,4) | 39.2% | 0.0084 |  |
| BENE_RACE_BLACK_PCT | DECIMAL(18,4) | 39.2% | 0.0000 |  |
| BENE_RACE_HSPNC_PCT | DECIMAL(18,4) | 39.2% | 0.0000 |  |
| BENE_RACE_OTHR_PCT | DECIMAL(18,4) | 39.2% | 0.0000 |  |
| BENE_DUAL_PCT | DECIMAL(18,4) | 2.4% | 0.0000 |  |
| TOT_MDCR_PYMT_AMT | BIGINT | 1.7% | 100005327 |  |
| TOT_MDCR_STDZD_PYMT_AMT | BIGINT | 1.7% | 10000816 |  |
| TOT_MDCR_PYMT_PC | DECIMAL(18,4) | 1.7% | 10000.1400 |  |
| TOT_MDCR_STDZD_PYMT_PC | DECIMAL(18,4) | 1.7% | 10000.0200 |  |
| IP_MDCR_PYMT_AMT | BIGINT | 1.9% | 10001815 |  |
| IP_MDCR_PYMT_PCT | DECIMAL(18,4) | 1.9% | 0.0858 |  |
| IP_MDCR_PYMT_PC | DECIMAL(18,4) | 1.9% | 10016.4400 |  |
| IP_MDCR_PYMT_PER_USER | DECIMAL(18,4) | 1.9% | 10306.2500 |  |
| IP_MDCR_STDZD_PYMT_AMT | BIGINT | 1.9% | 10003452 |  |
| IP_MDCR_STDZD_PYMT_PCT | DECIMAL(18,4) | 1.9% | 0.0813 |  |
| IP_MDCR_STDZD_PYMT_PC | DECIMAL(18,4) | 1.9% | 1010.4300 |  |
| IP_MDCR_STDZD_PYMT_PER_USER | DECIMAL(18,4) | 1.9% | 10044.5300 |  |
| BENES_IP_CVRD_STAY_CNT | BIGINT | 1.9% | 100 |  |
| BENES_IP_PCT | DECIMAL(18,4) | 1.9% | 0.0516 |  |
| IP_CVRD_STAYS_PER_1000_BENES | DECIMAL(18,4) | 1.9% | 100.0000 |  |
| IP_CVRD_DAYS_PER_1000_BENES | DECIMAL(18,4) | 1.9% | 1000.0000 |  |
| ACUTE_HOSP_READMSN_CNT | BIGINT | 5.0% | 0 |  |
| ACUTE_HOSP_READMSN_PCT | DECIMAL(18,4) | 5.0% | 0.0000 |  |
| BENES_ER_VISITS_CNT | BIGINT | 1.8% | 100 |  |
| ER_VISITS_PER_1000_BENES | DECIMAL(18,4) | 1.8% | 1000.0000 |  |
| BENES_ER_VISITS_PCT | DECIMAL(18,4) | 1.8% | 0.0200 |  |
| OP_MDCR_PYMT_AMT | BIGINT | 1.8% | 10000987 |  |
| OP_MDCR_PYMT_PCT | DECIMAL(18,4) | 1.8% | 0.0173 |  |
| OP_MDCR_PYMT_PC | DECIMAL(18,4) | 1.8% | 1000.2200 |  |
| OP_MDCR_PYMT_PER_USER | DECIMAL(18,4) | 1.8% | 10012.8000 |  |
| OP_MDCR_STDZD_PYMT_AMT | BIGINT | 1.8% | 1000070724 |  |
| OP_MDCR_STDZD_PYMT_PCT | DECIMAL(18,4) | 1.8% | 0.0183 |  |
| OP_MDCR_STDZD_PYMT_PC | DECIMAL(18,4) | 1.8% | 1000.0100 |  |
| OP_MDCR_STDZD_PYMT_PER_USER | DECIMAL(18,4) | 1.8% | 1030.3400 |  |
| BENES_OP_CNT | BIGINT | 1.8% | 100 |  |
| BENES_OP_PCT | DECIMAL(18,4) | 1.8% | 0.2368 |  |
| OP_VISITS_PER_1000_BENES | DECIMAL(18,4) | 1.8% | 10000.0000 |  |
| ASC_MDCR_PYMT_AMT | BIGINT | 3.0% | 0 |  |
| ASC_MDCR_PYMT_PCT | DECIMAL(18,4) | 3.0% | 0.0000 |  |
| ASC_MDCR_PYMT_PC | DECIMAL(18,4) | 3.0% | 0.0000 |  |
| ASC_MDCR_PYMT_PER_USER | DECIMAL(18,4) | 3.0% | 0.0000 |  |
| ASC_MDCR_STDZD_PYMT_AMT | BIGINT | 3.0% | 0 |  |
| ASC_MDCR_STDZD_PYMT_PCT | DECIMAL(18,4) | 3.0% | 0.0000 |  |
| ASC_MDCR_STDZD_PYMT_PC | DECIMAL(18,4) | 3.0% | 0.0000 |  |
| ASC_MDCR_STDZD_PYMT_PER_USER | DECIMAL(18,4) | 3.0% | 0.0000 |  |
| BENES_ASC_CNT | BIGINT | 3.0% | 0 |  |
| BENES_ASC_PCT | DECIMAL(18,4) | 3.0% | 0.0000 |  |
| ASC_EVNTS_PER_1000_BENES | DECIMAL(18,4) | 3.0% | 0.0000 |  |
| SNF_MDCR_PYMT_AMT | BIGINT | 4.0% | 0 |  |
| SNF_MDCR_PYMT_PCT | DECIMAL(18,4) | 4.0% | 0.0000 |  |
| SNF_MDCR_PYMT_PC | DECIMAL(18,4) | 4.0% | 0.0000 |  |
| SNF_MDCR_PYMT_PER_USER | DECIMAL(18,4) | 4.0% | 0.0000 |  |
| SNF_MDCR_STDZD_PYMT_AMT | BIGINT | 4.0% | 0 |  |
| SNF_MDCR_STDZD_PYMT_PCT | DECIMAL(18,4) | 4.0% | 0.0000 |  |
| SNF_MDCR_STDZD_PYMT_PC | DECIMAL(18,4) | 4.0% | 0.0000 |  |
| SNF_MDCR_STDZD_PYMT_PER_USER | DECIMAL(18,4) | 4.0% | 0.0000 |  |
| BENES_SNF_CNT | BIGINT | 4.0% | 0 |  |
| BENES_SNF_PCT | DECIMAL(18,4) | 4.0% | 0.0000 |  |
| SNF_CVRD_STAYS_PER_1000_BENES | DECIMAL(18,4) | 4.0% | 0.0000 |  |
| SNF_CVRD_DAYS_PER_1000_BENES | DECIMAL(18,4) | 4.0% | 0.0000 |  |
| IRF_MDCR_PYMT_AMT | BIGINT | 25.7% | 0 |  |
| IRF_MDCR_PYMT_PCT | DECIMAL(18,4) | 25.7% | 0.0000 |  |
| IRF_MDCR_PYMT_PC | DECIMAL(18,4) | 25.7% | 0.0000 |  |
| IRF_MDCR_PYMT_PER_USER | DECIMAL(18,4) | 25.7% | 0.0000 |  |
| IRF_MDCR_STDZD_PYMT_AMT | BIGINT | 25.7% | 0 |  |
| IRF_MDCR_STDZD_PYMT_PCT | DECIMAL(18,4) | 25.7% | 0.0000 |  |
| IRF_MDCR_STDZD_PYMT_PC | DECIMAL(18,4) | 25.7% | 0.0000 |  |
| IRF_MDCR_STDZD_PYMT_PER_USER | DECIMAL(18,4) | 25.7% | 0.0000 |  |
| BENES_IRF_CNT | BIGINT | 25.7% | 0 |  |
| BENES_IRF_PCT | DECIMAL(18,4) | 25.7% | 0.0000 |  |
| IRF_CVRD_STAYS_PER_1000_BENES | DECIMAL(18,4) | 25.7% | 0.0000 |  |
| IRF_CVRD_DAYS_PER_1000_BENES | DECIMAL(18,4) | 25.7% | 0.0000 |  |
| LTCH_MDCR_PYMT_AMT | BIGINT | 52.4% | 0 |  |
| LTCH_MDCR_PYMT_PCT | DECIMAL(18,4) | 52.4% | 0.0000 |  |
| LTCH_MDCR_PYMT_PC | DECIMAL(18,4) | 52.4% | 0.0000 |  |
| LTCH_MDCR_PYMT_PER_USER | DECIMAL(18,4) | 52.4% | 0.0000 |  |
| LTCH_MDCR_STDZD_PYMT_AMT | BIGINT | 52.4% | 0 |  |
| LTCH_MDCR_STDZD_PYMT_PCT | DECIMAL(18,4) | 52.4% | 0.0000 |  |
| LTCH_MDCR_STDZD_PYMT_PC | DECIMAL(18,4) | 52.4% | 0.0000 |  |
| LTCH_MDCR_STDZD_PYMT_PER_USER | DECIMAL(18,4) | 52.4% | 0.0000 |  |
| BENES_LTCH_CNT | BIGINT | 52.4% | 0 |  |
| BENES_LTCH_PCT | DECIMAL(18,4) | 52.4% | 0.0000 |  |
| LTCH_CVRD_STAYS_PER_1000_BENES | DECIMAL(18,4) | 52.4% | 0.0000 |  |
| LTCH_CVRD_DAYS_PER_1000_BENES | DECIMAL(18,4) | 52.4% | 0.0000 |  |
| HH_MDCR_PYMT_AMT | BIGINT | 5.5% | 0 |  |
| HH_MDCR_PYMT_PCT | DECIMAL(18,4) | 5.5% | 0.0000 |  |
| HH_MDCR_PYMT_PC | DECIMAL(18,4) | 5.5% | 0.0000 |  |
| HH_MDCR_PYMT_PER_USER | DECIMAL(18,4) | 5.5% | 0.0000 |  |
| HH_MDCR_STDZD_PYMT_AMT | BIGINT | 5.5% | 0 |  |
| HH_MDCR_STDZD_PYMT_PCT | DECIMAL(18,4) | 5.5% | 0.0000 |  |
| HH_MDCR_STDZD_PYMT_PC | DECIMAL(18,4) | 5.5% | 0.0000 |  |
| HH_MDCR_STDZD_PYMT_PER_USER | DECIMAL(18,4) | 5.5% | 0.0000 |  |
| BENES_HH_CNT | BIGINT | 5.5% | 0 |  |
| BENES_HH_PCT | DECIMAL(18,4) | 5.5% | 0.0000 |  |
| HH_EPISODES_PER_1000_BENES | DECIMAL(18,4) | 5.5% | 0.0000 |  |
| HH_VISITS_PER_1000_BENES | DECIMAL(18,4) | 5.5% | 0.0000 |  |
| HOSPC_MDCR_PYMT_AMT | BIGINT | 7.8% | 0 |  |
| HOSPC_MDCR_PYMT_PCT | DECIMAL(18,4) | 7.8% | 0.0000 |  |
| HOSPC_MDCR_PYMT_PC | DECIMAL(18,4) | 7.8% | 0.0000 |  |
| HOSPC_MDCR_PYMT_PER_USER | DECIMAL(18,4) | 7.8% | 0.0000 |  |
| HOSPC_MDCR_STDZD_PYMT_AMT | BIGINT | 7.8% | 0 |  |
| HOSPC_MDCR_STDZD_PYMT_PCT | DECIMAL(18,4) | 7.8% | 0.0000 |  |
| HOSPC_MDCR_STDZD_PYMT_PC | DECIMAL(18,4) | 7.8% | 0.0000 |  |
| HOSPC_MDCR_STDZD_PYMT_PER_USER | DECIMAL(18,4) | 7.8% | 0.0000 |  |
| BENES_HOSPC_CNT | BIGINT | 7.8% | 0 |  |
| BENES_HOSPC_PCT | DECIMAL(18,4) | 7.8% | 0.0000 |  |
| HOSPC_CVRD_STAYS_PER_1000_BENES | DECIMAL(18,4) | 7.8% | 0.0000 |  |
| HOSPC_CVRD_DAYS_PER_1000_BENES | DECIMAL(18,4) | 7.8% | 0.0000 |  |
| EM_MDCR_PYMT_AMT | BIGINT | 1.7% | 1000000 |  |
| EM_MDCR_PYMT_PCT | DECIMAL(18,4) | 1.7% | 0.0135 |  |
| EM_MDCR_PYMT_PC | DECIMAL(18,4) | 1.7% | 1000.0000 |  |
| EM_MDCR_PYMT_PER_USER | DECIMAL(18,4) | 1.7% | 1000.0000 |  |
| EM_MDCR_STDZD_PYMT_AMT | BIGINT | 1.7% | 1000073055 |  |
| EM_MDCR_STDZD_PYMT_PCT | DECIMAL(18,4) | 1.7% | 0.0145 |  |
| EM_MDCR_STDZD_PYMT_PC | DECIMAL(18,4) | 1.7% | 1000.0000 |  |
| EM_MDCR_STDZD_PYMT_PER_USER | DECIMAL(18,4) | 1.7% | 1000.0300 |  |
| BENES_EM_CNT | BIGINT | 1.7% | 100 |  |
| BENES_EM_PCT | DECIMAL(18,4) | 1.7% | 0.5109 |  |
| EM_EVNTS_PER_1000_BENES | DECIMAL(18,4) | 1.7% | 10000.2678 |  |
| PRCDRS_MDCR_PYMT_AMT | BIGINT | 1.8% | 10002028 |  |
| PRCDRS_MDCR_PYMT_PCT | DECIMAL(18,4) | 1.8% | 0.0066 |  |
| PRCDRS_MDCR_PYMT_PC | DECIMAL(18,4) | 1.8% | 1010.2400 |  |
| PRCDRS_MDCR_PYMT_PER_USER | DECIMAL(18,4) | 1.8% | 1000.0000 |  |
| PRCDRS_MDCR_STDZD_PYMT_AMT | BIGINT | 1.8% | 100000262 |  |
| PRCDRS_MDCR_STDZD_PYMT_PCT | DECIMAL(18,4) | 1.8% | 0.0072 |  |
| PRCDRS_MDCR_STDZD_PYMT_PC | DECIMAL(18,4) | 1.8% | 1037.1700 |  |
| PRCDRS_MDCR_STDZD_PYMT_PER_USER | DECIMAL(18,4) | 1.8% | 1000.0600 |  |
| BENES_PRCDRS_CNT | BIGINT | 1.8% | 100 |  |
| BENES_PRCDRS_PCT | DECIMAL(18,4) | 1.8% | 0.2222 |  |
| PRCDR_EVNTS_PER_1000_BENES | DECIMAL(18,4) | 1.8% | 1000.0000 |  |
| TESTS_MDCR_PYMT_AMT | BIGINT | 1.8% | 100001 |  |
| TESTS_MDCR_PYMT_PCT | DECIMAL(18,4) | 1.8% | 0.0015 |  |
| TESTS_MDCR_PYMT_PC | DECIMAL(18,4) | 1.8% | 100.0500 |  |
| TESTS_MDCR_PYMT_PER_USER | DECIMAL(18,4) | 1.8% | 100.0000 |  |
| TESTS_MDCR_STDZD_PYMT_AMT | BIGINT | 1.8% | 1000074 |  |
| TESTS_MDCR_STDZD_PYMT_PCT | DECIMAL(18,4) | 1.8% | 0.0018 |  |
| TESTS_MDCR_STDZD_PYMT_PC | DECIMAL(18,4) | 1.8% | 100.0000 |  |
| TESTS_MDCR_STDZD_PYMT_PER_USER | DECIMAL(18,4) | 1.8% | 100.2900 |  |
| BENES_TESTS_CNT | BIGINT | 1.8% | 100 |  |
| BENES_TESTS_PCT | DECIMAL(18,4) | 1.8% | 0.2299 |  |
| TESTS_EVNTS_PER_1000_BENES | DECIMAL(18,4) | 1.8% | 1000.0000 |  |
| IMGNG_MDCR_PYMT_AMT | BIGINT | 1.8% | 10000404 |  |
| IMGNG_MDCR_PYMT_PCT | DECIMAL(18,4) | 1.8% | 0.0035 |  |
| IMGNG_MDCR_PYMT_PC | DECIMAL(18,4) | 1.8% | 100.0100 |  |
| IMGNG_MDCR_PYMT_PER_USER | DECIMAL(18,4) | 1.8% | 106.8100 |  |
| IMGNG_MDCR_STDZD_PYMT_AMT | DECIMAL(18,4) | 1.8% | 100002.0700 |  |
| IMGNG_MDCR_STDZD_PYMT_PCT | DECIMAL(18,4) | 1.8% | 0.0039 |  |
| IMGNG_MDCR_STDZD_PYMT_PC | DECIMAL(18,4) | 1.8% | 100.0000 |  |
| IMGNG_MDCR_STDZD_PYMT_PER_USER | DECIMAL(18,4) | 1.8% | 103.5800 |  |
| BENES_IMGNG_CNT | BIGINT | 1.8% | 100 |  |
| BENES_IMGNG_PCT | DECIMAL(18,4) | 1.8% | 0.2857 |  |
| IMGNG_EVNTS_PER_1000_BENES | DECIMAL(18,4) | 1.8% | 1037.6569 |  |
| DME_MDCR_PYMT_AMT | BIGINT | 1.8% | 0 |  |
| DME_MDCR_PYMT_PCT | DECIMAL(18,4) | 1.8% | 0.0000 |  |
| DME_MDCR_PYMT_PC | DECIMAL(18,4) | 1.8% | 0.0000 |  |
| DME_MDCR_PYMT_PER_USER | DECIMAL(18,4) | 1.8% | 0.0000 |  |
| DME_MDCR_STDZD_PYMT_AMT | BIGINT | 1.8% | 0 |  |
| DME_MDCR_STDZD_PYMT_PCT | DECIMAL(18,4) | 1.8% | 0.0000 |  |
| DME_MDCR_STDZD_PYMT_PC | DECIMAL(18,4) | 1.8% | 0.0000 |  |
| DME_MDCR_STDZD_PYMT_PER_USER | DECIMAL(18,4) | 1.8% | 0.0000 |  |
| BENES_DME_CNT | BIGINT | 1.8% | 0 |  |
| BENES_DME_PCT | DECIMAL(18,4) | 1.8% | 0.0000 |  |
| DME_EVNTS_PER_1000_BENES | DECIMAL(18,4) | 1.8% | 0.0000 |  |
| OP_DLYS_MDCR_PYMT_AMT | BIGINT | 23.2% | 0 |  |
| OP_DLYS_MDCR_PYMT_PCT | DECIMAL(18,4) | 23.2% | 0.0000 |  |
| OP_DLYS_MDCR_PYMT_PC | DECIMAL(18,4) | 23.2% | 0.0000 |  |
| OP_DLYS_MDCR_PYMT_PER_USER | DECIMAL(18,4) | 23.2% | 0.0000 |  |
| OP_DLYS_MDCR_STDZD_PYMT_AMT | BIGINT | 23.2% | 0 |  |
| OP_DLYS_MDCR_STDZD_PYMT_PCT | DECIMAL(18,4) | 23.2% | 0.0000 |  |
| OP_DLYS_MDCR_STDZD_PYMT_PC | DECIMAL(18,4) | 23.2% | 0.0000 |  |
| OP_DLYS_MDCR_STDZD_PYMT_PER_USER | DECIMAL(18,4) | 23.2% | 0.0000 |  |
| BENES_OP_DLYS_CNT | BIGINT | 23.2% | 0 |  |
| BENES_OP_DLYS_PCT | DECIMAL(18,4) | 23.2% | 0.0000 |  |
| OP_DLYS_VISITS_PER_1000_BENES | DECIMAL(18,4) | 23.2% | 0.0000 |  |
| FQHC_RHC_MDCR_PYMT_AMT | BIGINT | 2.5% | 0 |  |
| FQHC_RHC_MDCR_PYMT_PCT | DECIMAL(18,4) | 2.5% | 0.0000 |  |
| FQHC_RHC_MDCR_PYMT_PC | DECIMAL(18,4) | 2.5% | 0.0000 |  |
| FQHC_RHC_MDCR_PYMT_PER_USER | DECIMAL(18,4) | 2.5% | 0.0000 |  |
| FQHC_RHC_MDCR_STDZD_PYMT_AMT | BIGINT | 2.5% | 0 |  |
| FQHC_RHC_MDCR_STDZD_PYMT_PCT | DECIMAL(18,4) | 2.5% | 0.0000 |  |
| FQHC_RHC_MDCR_STDZD_PYMT_PC | DECIMAL(18,4) | 2.5% | 0.0000 |  |
| FQHC_RHC_MDCR_STDZD_PYMT_PU | DECIMAL(18,4) | 2.5% | 0.0000 |  |
| BENES_FQHC_RHC_CNT | BIGINT | 2.5% | 0 |  |
| BENES_FQHC_RHC_PCT | DECIMAL(18,4) | 2.5% | 0.0000 |  |
| FQHC_RHC_VISITS_PER_1000_BENES | DECIMAL(18,4) | 2.5% | 0.0000 |  |
| AMBLNC_MDCR_PYMT_AMT | BIGINT | 2.3% | 0 |  |
| AMBLNC_MDCR_PYMT_PCT | DECIMAL(18,4) | 2.3% | 0.0000 |  |
| AMBLNC_MDCR_PYMT_PC | DECIMAL(18,4) | 2.3% | 0.0000 |  |
| AMBLNC_MDCR_PYMT_PER_USER | DECIMAL(18,4) | 2.3% | 0.0000 |  |
| AMBLNC_MDCR_STDZD_PYMT_AMT | BIGINT | 2.3% | 0 |  |
| AMBLNC_MDCR_STDZD_PYMT_PCT | DECIMAL(18,4) | 2.3% | 0.0000 |  |
| AMBLNC_MDCR_STDZD_PYMT_PC | DECIMAL(18,4) | 2.3% | 0.0000 |  |
| AMBLNC_MDCR_STDZD_PYMT_PER_USER | DECIMAL(18,4) | 2.3% | 0.0000 |  |
| BENES_AMBLNC_CNT | BIGINT | 2.3% | 0 |  |
| BENES_AMBLNC_PCT | DECIMAL(18,4) | 2.3% | 0.0000 |  |
| AMBLNC_EVNTS_PER_1000_BENES | DECIMAL(18,4) | 2.3% | 0.0000 |  |
| TRTMNTS_MDCR_PYMT_AMT | BIGINT | 1.8% | 10000190 |  |
| TRTMNTS_MDCR_PYMT_PCT | DECIMAL(18,4) | 1.8% | 0.0016 |  |
| TRTMNTS_MDCR_PYMT_PC | DECIMAL(18,4) | 1.8% | 100.1800 |  |
| TRTMNTS_MDCR_PYMT_PER_USER | DECIMAL(18,4) | 1.8% | 1000.0000 |  |
| TRTMNTS_MDCR_STDZD_PYMT_AMT | BIGINT | 1.8% | 10000011 |  |
| TRTMNTS_MDCR_STDZD_PYMT_PCT | DECIMAL(18,4) | 1.8% | 0.0028 |  |
| TRTMNTS_MDCR_STDZD_PYMT_PC | DECIMAL(18,4) | 1.8% | 100.1400 |  |
| TRTMNTS_MDCR_STDZD_PYMT_PER_USER | DECIMAL(18,4) | 1.8% | 100.9900 |  |
| BENES_TRTMNTS_CNT | BIGINT | 1.8% | 100 |  |
| BENES_TRTMNTS_PCT | DECIMAL(18,4) | 1.8% | 0.0468 |  |
| TRTMNTS_EVNTS_PER_1000_BENES | DECIMAL(18,4) | 1.8% | 1000.0000 |  |
| PTB_OTHR_SRVCS_MDCR_PYMT_AMT | BIGINT | 1.7% | 0 |  |
| PTB_OTHR_SRVCS_MDCR_STDZD_PYMT | BIGINT | 1.7% | 0 |  |
| TOT_PBPMT_RDCTN_AMT | DECIMAL(18,4) | 28.5% | 0.0000 |  |
| TOT_PBPMT_RDCTN_PCC | DECIMAL(18,4) | 28.5% | 0.0000 |  |
| PQI03_DBTS_AGE_LT_65 | BIGINT | 96.8% | 1004 |  |
| PQI03_DBTS_AGE_65_74 | BIGINT | 96.8% | 100 |  |
| PQI03_DBTS_AGE_GE_75 | BIGINT | 96.8% | 100 |  |
| PQI05_COPD_ASTHMA_AGE_40_64 | BIGINT | 96.9% | 0 |  |
| PQI05_COPD_ASTHMA_AGE_65_74 | BIGINT | 96.8% | 1002 |  |
| PQI05_COPD_ASTHMA_AGE_GE_75 | BIGINT | 96.8% | 1006 |  |
| PQI07_HYPRTNSN_AGE_LT_65 | BIGINT | 97.1% | 0 |  |
| PQI07_HYPRTNSN_AGE_65_74 | BIGINT | 96.8% | 0 |  |
| PQI07_HYPRTNSN_AGE_GE_75 | BIGINT | 96.8% | 100 |  |
| PQI08_CHF_AGE_LT_65 | BIGINT | 96.8% | 1000 |  |
| PQI08_CHF_AGE_65_74 | BIGINT | 96.8% | 1001 |  |
| PQI08_CHF_AGE_GE_75 | BIGINT | 96.8% | 1016 |  |
| PQI11_BCTRL_PNA_AGE_LT_65 | BIGINT | 96.9% | 0 |  |
| PQI11_BCTRL_PNA_AGE_65_74 | BIGINT | 96.8% | 100 |  |
| PQI11_BCTRL_PNA_AGE_GE_75 | BIGINT | 96.8% | 1001 |  |
| PQI12_UTI_AGE_LT_65 | BIGINT | 96.9% | 0 |  |
| PQI12_UTI_AGE_65_74 | BIGINT | 96.8% | 100 |  |
| PQI12_UTI_AGE_GE_75 | BIGINT | 96.8% | 1001 |  |
| PQI15_ASTHMA_AGE_LT_40 | BIGINT | 98.0% | 0 |  |
| PQI16_LWRXTRMTY_AMPUTN_AGE_LT_65 | BIGINT | 96.9% | 101 |  |
| PQI16_LWRXTRMTY_AMPUTN_AGE_65_74 | BIGINT | 96.9% | 0 |  |
| PQI16_LWRXTRMTY_AMPUTN_AGE_GE_75 | BIGINT | 96.9% | 101 |  |

## marker_cells

Verbatim non-numeric cells of the published CSV, one row per (row key, column): marker '*' = suppressed (beneficiary or user count under 11, per the CMS dictionary); marker 'NA' = not available/applicable (age-split PQI measures on 'All'-age rows, and Population-Based Payment Reduction columns before 2017). A cell is NULL in geo_variation exactly when it appears here; the published file has no empty cells.

Rows: 1,493,791

| Column | Type | Nulls | Example | Join |
|--------|------|-------|---------|------|
| YEAR | INTEGER | 0.0% | 2014 |  |
| BENE_GEO_LVL | VARCHAR | 0.0% | County |  |
| BENE_GEO_DESC | VARCHAR | 0.0% | AK |  |
| BENE_GEO_CD | VARCHAR | 1.1% | 01 |  |
| BENE_AGE_LVL | VARCHAR | 0.0% | <65 |  |
| column_name | VARCHAR | 0.0% | ACUTE_HOSP_READMSN_CNT |  |
| marker | VARCHAR | 0.0% | * |  |

## sources

Pinned identity of the published source CSV and captured documentation (URL, SHA-256, bytes, retrieval time).

Rows: 8

| Column | Type | Nulls | Example | Join |
|--------|------|-------|---------|------|
| component | VARCHAR | 0.0% | api_control_autauga_2024 |  |
| role | VARCHAR | 0.0% | data |  |
| url | VARCHAR | 0.0% | https://data.cms.gov/data-api/v1/dataset/6219697b-8f6c-4164-bed4-cd9317c58ebc... |  |
| sha256 | VARCHAR | 0.0% | 10c8304012da34da3ecfe4caf4548927095f693383814d0e79ce6711b6806fad |  |
| bytes | BIGINT | 0.0% | 196478 |  |
| retrieved_utc | VARCHAR | 0.0% | 2026-12-22T18:30:04Z |  |
| http_last_modified | VARCHAR | 87.5% | Wed, 29 Apr 2026 14:14:34 GMT |  |
| note | VARCHAR | 0.0% | 2014-2024 edition published 2026-04 (catalog 'modified' 2026-05-15); landing ... |  |
