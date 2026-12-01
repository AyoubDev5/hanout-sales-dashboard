# Hanout El Haj Data Project — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A reproducible portfolio project: a synthetic messy shop-sales CSV → pandas cleaning → SQLite + SQL views → a Streamlit dashboard, plus a README and a verified numbers sheet for the YouTube script.

**Architecture:** Four small Python modules, each one stage: `generate_data.py` (seeded messy CSV), `clean.py` (pandas cleaning → SQLite tables + cleaning report), `sql/views.sql` + `db.py` (business questions as views), `queries.py` + `app.py` (dashboard reads views only). `pipeline.py` runs all stages from scratch.

**Tech Stack:** Python 3.13 (`C:\Users\SDR OUJDA\AppData\Local\Programs\Python\Python313\python.exe`), venv in `.venv`, pandas, numpy, streamlit, plotly, pytest, stdlib `sqlite3`.

**Spec:** `projects/01-hanout-dashboard/DESIGN.md` (approved 2026-12-01).

## Global Constraints

- Project root: `C:\Users\SDR OUJDA\Desktop\myproject\content_creation\codewatay\projects\01-hanout-dashboard\`. All paths below are relative to it.
- All installs go into `.venv` only, never the system Python. Pin exact versions in `requirements.txt` (`pip freeze` of the 5 libs after install).
- Data is synthetic and says so: README first section, and a comment at the top of `generate_data.py`.
- Seed `42` → identical CSV byte-for-byte on every run.
- Period: `2026-01-01` to `2026-11-30`. Cities (canonical): `Oujda` (majority), `Berkane`, `Nador`, `Taourirt`.
- Raw columns, exact order: `id_vente,date,client,ville,produit,quantite,prix_unitaire,paiement`. `paiement` ∈ {`cash`, `carnet`}.
- Never touch the old episode dataset (8 clients, Hamza 1470…). New file names only.
- No API keys, no paid services, no real people's names or photos (client names are generated first names + an initial, e.g. `Karim B.`).
- Language: everything user-facing in the repo is English (README, dashboard labels, code comments, `cleaning_report` text, `RESULTS.md`). Table/column names keep the channel's dataset names (`clients`, `produits`, `ventes`, `montant`…). Raw messy values (French dates, `وجدة`) stay as they are: they are the mess. The video voice-over is Darija with English technical terms (not this plan's job).
- Git: `git init` locally in the project root. Commits stay local; no GitHub repo, no push, no Streamlit Cloud deploy without Ayoub's explicit OK.
- Every number later used in the video comes from `RESULTS.md` (Task 5), never typed by hand.
- Commands are PowerShell; Python runs as `.venv\Scripts\python`.

## Review Focus

1. French dates with accents/abbreviations (`5 août 2026`, `12 févr. 2026`, `1er mars 2026`) → parsed, not dropped. Test in Task 2.
2. Prices combining formats (`45,50 DH`, ` 45 dh `) → `45.5` / `45.0`. Test in Task 2.
3. A product spelling not in the variant map → not silently lost: row counted in `cleaning_report` under `unknown product`. Test in Task 2.
4. Dashboard filter combo with zero sales (a city + month with no rows) → message "No sales for this filter", no exception. Test in Task 4.
5. Running the pipeline twice → same row counts (tables replaced, not appended). Test in Task 5.

---

### Task 1: Scaffold + messy data generator

**Files:**
- Create: `requirements.txt`, `.gitignore` (`.venv/`, `__pycache__/`, `data/clean/`), `generate_data.py`, `tests/test_generate.py`

**Interfaces:**
- Produces: `PRODUCTS: dict[str, float]` (canonical name → unit price DH, 25 items, names include size like `'Atay (1kg)'`, `'Zit (5L)'`, `'Gaz (bouta)'`, `'Sukkar (2kg)'`); `CITIES: list[str]`; `generate(seed: int = 42, n_rows: int = 5000) -> pd.DataFrame` (all columns dtype `str`, raw/messy); `main() -> None` writes `data/raw/ventes_hanout_2026.csv` (UTF-8, comma).

- [ ] **Step 1: Set up env.** `& "C:\Users\SDR OUJDA\AppData\Local\Programs\Python\Python313\python.exe" -m venv .venv`, then `.venv\Scripts\python -m pip install pandas numpy streamlit plotly pytest`, then write pinned versions to `requirements.txt`. `git init`. Expected: `.venv\Scripts\python -c "import pandas, streamlit"` exits 0.

- [ ] **Step 2: Write failing tests** in `tests/test_generate.py`:

```python
def test_same_seed_same_data():
    assert generate(42).equals(generate(42))

def test_columns_exact():
    assert list(generate(42).columns) == ["id_vente","date","client","ville","produit","quantite","prix_unitaire","paiement"]

def test_size_includes_duplicates():
    df = generate(42, 5000)
    assert 5100 <= len(df) <= 5250          # ~3% exact duplicates added
    assert df.duplicated().sum() >= 100

def test_all_mess_present():
    df = generate(42)
    d = df["date"]
    assert d.str.match(r"^\d{4}-\d{2}-\d{2}$").any()
    assert d.str.match(r"^\d{2}/\d{2}/\d{4}$").any()
    assert d.str.contains(r"[a-zéû]", regex=True).any()          # '5 mars 2026'
    assert df["produit"].isin(["atay 1kg", "ATAY", " Atay"]).any()
    assert df["ville"].isin(["oujda ", "OUJDA", "وجدة"]).any()
    assert df["prix_unitaire"].str.contains("DH").any() and df["prix_unitaire"].str.contains(",").any()
    assert (df["quantite"] == "").any() and (df["client"] == "").any()
    assert df["quantite"].str.startswith("-").any() and (df["quantite"] == "999").any()
    assert (df["client"].str.lower() == "test").any()

def test_business_patterns():
    df = generate(42)                       # parse only the ISO-format rows for a quick check
    iso = df[df["date"].str.match(r"^\d{4}-\d{2}-\d{2}$")]
    assert iso["date"].str[:7].between("2026-01", "2026-11").all()
    assert df["paiement"].isin(["cash", "carnet"]).all()
```

- [ ] **Step 3: Run** `.venv\Scripts\python -m pytest tests/test_generate.py -v` → FAIL (import error).

- [ ] **Step 4: Implement `generate_data.py`.** Build clean rows first (≈150 clients with a home city, weighted so the top 10 clients make ~35–45% of revenue; Zit is the top revenue product; Gaz volume higher Dec–Feb… here Jan–Feb and Nov; daily volume ×1.4 inside `RAMADAN_2026 = ("2026-02-18", "2026-03-19")` with a `# TODO verify dates before video` comment; ~20% `carnet`), then inject each mess type at a few % using the seeded `numpy.random.default_rng(seed)`. Prices: realistic Oujda 2026 shop prices (builder's call). `main()` creates `data/raw/` if missing.

- [ ] **Step 5: Run tests** → PASS. Run `.venv\Scripts\python generate_data.py` twice and compare file hashes (`Get-FileHash`) → identical.

- [ ] **Step 6: Commit** `feat: seeded messy sales generator`.

---

### Task 2: pandas cleaning → SQLite tables + cleaning report

**Files:**
- Create: `clean.py`, `tests/test_clean.py`

**Interfaces:**
- Consumes: `PRODUCTS`, `CITIES` from `generate_data`.
- Produces:
  - `parse_date(s: str) -> pd.Timestamp` (returns `pd.NaT` when unparseable)
  - `normalize_product(s: str) -> str | None` (canonical key from `PRODUCTS`, else `None`)
  - `normalize_city(s: str) -> str | None`
  - `parse_price(s: str) -> float | None`
  - `clean(raw: pd.DataFrame) -> tuple[dict[str, pd.DataFrame], pd.DataFrame]` → (`{"clients","produits","ventes","retours"}`, `report`)
  - `write_db(tables: dict[str, pd.DataFrame], report: pd.DataFrame, db_path: str) -> None` (each table `if_exists="replace"`)
  - Table schemas: `clients(id, nom, ville)`, `produits(id, nom, prix)`, `ventes(id_vente, jour TEXT 'YYYY-MM-DD', client_id, produit_id, quantite INTEGER, prix_unitaire REAL, montant REAL, paiement)`, `retours` (same columns as `ventes`, positive `quantite`), `cleaning_report(etape TEXT, lignes INTEGER, type TEXT, decision TEXT)` with `type` ∈ {`removed`, `moved`, `fixed`} (e.g. empty client → `fixed`, negative qty → `moved`).

- [ ] **Step 1: Write failing tests:**

```python
@pytest.mark.parametrize("s,exp", [("2026-03-05","2026-03-05"), ("05/03/2026","2026-03-05"),
    ("5 mars 2026","2026-03-05"), ("5 août 2026","2026-08-05"), ("12 févr. 2026","2026-02-12"),
    ("1er mars 2026","2026-03-01")])
def test_parse_date(s, exp): assert parse_date(s) == pd.Timestamp(exp)
def test_parse_date_bad(): assert pd.isna(parse_date("hier"))

@pytest.mark.parametrize("s,exp", [("45",45.0), ("45 DH",45.0), ("45,50",45.5), ("45,50 DH",45.5), (" 45 dh ",45.0)])
def test_parse_price(s, exp): assert parse_price(s) == exp

@pytest.mark.parametrize("s", ["Atay (1kg)", "atay 1kg", "ATAY", " Atay"])
def test_product_variants(s): assert normalize_product(s) == "Atay (1kg)"
def test_unknown_product(): assert normalize_product("Coca 1L") is None

@pytest.mark.parametrize("s", ["Oujda", "oujda ", "OUJDA", "وجدة"])
def test_city(s): assert normalize_city(s) == "Oujda"

def test_clean_end_to_end():
    raw = generate(42)
    t, rep = clean(raw)
    v = t["ventes"]
    assert not v.duplicated(subset=[c for c in v.columns if c != "id_vente"]).any()
    assert v["jour"].between("2026-01-01", "2026-11-30").all()
    assert (v["quantite"] > 0).all() and (v["quantite"] < 999).all()
    assert v["produit_id"].isin(t["produits"]["id"]).all()
    removed = rep.loc[rep["type"] == "removed", "lignes"].sum()
    assert len(raw) == len(v) + len(t["retours"]) + removed

def test_unknown_product_reported():
    raw = generate(42); raw.loc[0, "produit"] = "Coca 1L"
    _, rep = clean(raw)
    assert rep.set_index("etape").loc["unknown product", "lignes"] >= 1
```

- [ ] **Step 2: Run** `.venv\Scripts\python -m pytest tests/test_clean.py -v` → FAIL.

- [ ] **Step 3: Implement `clean.py`.** Decisions fixed by spec: exact duplicates dropped; `quantite` empty → row dropped; `quantite == 999` → dropped; negative → moved to `retours` (stored positive); `client` empty → `'inconnu'`; `client` = `test` (any case) → dropped; unknown product / unparseable date / unparseable price → dropped and counted. Every step appends one row to `report` with an English `decision` text. Date parsing: French month map (with/without accents, abbreviations with `.`, `1er`). `montant = quantite * prix_unitaire`.

- [ ] **Step 4: Run tests** → PASS.

- [ ] **Step 5: Commit** `feat: pandas cleaning with report`.

---

### Task 3: SQL views for the six business questions

**Files:**
- Create: `sql/views.sql`, `db.py`, `tests/test_views.py`

**Interfaces:**
- Consumes: tables from Task 2.
- Produces: `build_views(db_path: str) -> None` (runs `views.sql`, `DROP VIEW IF EXISTS` first). Views and columns, exact:
  - `v_ventes(jour, mois, client, ville, produit, quantite, montant, paiement)` — base join, `mois = substr(jour,1,7)`
  - `v_ventes_mois(mois, ventes, commandes)`
  - `v_top_produits(produit, ventes, quantite)` ordered by `ventes` desc
  - `v_top_clients(client, ville, ventes, part)` with `part` = share of total, 0–1, ordered desc
  - `v_credit(client, ventes_carnet)` — sales on `carnet` per client (label in UI: "Credit sales (carnet)"; we have no repayment data, so never call it "unpaid")
  - `v_jour_semaine(jour_num, jour_nom, ventes)` — `strftime('%w')`, English day names
  - `v_villes(ville, ventes, clients)`

- [ ] **Step 1: Write failing tests** (fixture: run generate → clean → write_db → build_views into `tmp_path / "t.db"`):

```python
def total(con, sql): return con.execute(sql).fetchone()[0]
def test_month_sum_matches(con):
    assert round(total(con,"SELECT SUM(ventes) FROM v_ventes_mois"),2) == round(total(con,"SELECT SUM(montant) FROM ventes"),2)
def test_eleven_months(con): assert total(con,"SELECT COUNT(*) FROM v_ventes_mois") == 11
def test_top_product_is_zit(con): assert total(con,"SELECT produit FROM v_top_produits LIMIT 1").startswith("Zit")
def test_parts_sum_to_one(con): assert abs(total(con,"SELECT SUM(part) FROM v_top_clients") - 1) < 1e-6
def test_seven_days(con): assert total(con,"SELECT COUNT(*) FROM v_jour_semaine") == 7
def test_four_cities(con): assert total(con,"SELECT COUNT(*) FROM v_villes") == 4
def test_build_views_twice(db): build_views(db); build_views(db)   # no error
```

- [ ] **Step 2: Run** → FAIL. **Step 3:** write `views.sql` + `build_views`. **Step 4:** Run → PASS.

- [ ] **Step 5: Commit** `feat: SQL views for business questions`.

---

### Task 4: Streamlit dashboard

**Files:**
- Create: `queries.py`, `app.py`, `tests/test_queries.py`

**Interfaces:**
- Consumes: views from Task 3.
- Produces (all in `queries.py`, all take `db_path: str, mois: list[str] | None = None, ville: str | None = None`, filter through `v_ventes`, use `?` parameters only):
  - `kpis(...) -> dict` keys `ca`, `commandes`, `panier_moyen`, `ventes_carnet`
  - `ventes_par_mois(...)`, `top_produits(..., n=10)`, `top_clients(..., n=10)`, `ventes_par_ville(...)` → `pd.DataFrame`
  - `cleaning_report(db_path) -> pd.DataFrame`
  - `options(db_path) -> tuple[list[str], list[str]]` (months, cities)
- `app.py`: title "Hanout El Haj — 2026 Sales Dashboard", sidebar filters (multiselect months, select city with "All cities"), 4 `st.metric` (Revenue, Orders, Average basket, Credit sales (carnet)), plotly line (month) + bars (products, clients, cities), section "Data cleaning" showing `cleaning_report`, footer "Synthetic data generated for a portfolio project". Empty filter result → `st.info("No sales for this filter")` and no charts.

- [ ] **Step 1: Write failing tests:**

```python
def test_kpis_unfiltered_match_view(db):
    assert round(kpis(db)["ca"],2) == round(con(db).execute("SELECT SUM(ventes) FROM v_ventes_mois").fetchone()[0],2)
def test_filter_city(db):
    assert kpis(db, ville="Nador")["ca"] < kpis(db)["ca"]
def test_empty_filter(db):
    k = kpis(db, mois=["2026-12"], ville="Nador")
    assert k["commandes"] == 0 and k["ca"] == 0
    assert ventes_par_mois(db, mois=["2026-12"]).empty
def test_options(db):
    m, v = options(db); assert len(m) == 11 and sorted(v) == ["Berkane","Nador","Oujda","Taourirt"]
```

- [ ] **Step 2: Run** → FAIL. **Step 3:** implement `queries.py`, then `app.py`. **Step 4:** Run → PASS.

- [ ] **Step 5: Visual check.** `.venv\Scripts\streamlit run app.py --server.headless true` in background; open `http://localhost:8501` in the built-in browser; screenshot unfiltered, filtered (Nador), and empty filter. Expected: 4 metrics, 4 charts, report table, all labels in English, no red error box. Save screenshots to `docs/screenshots/`.

- [ ] **Step 6: Commit** `feat: Streamlit dashboard`.

---

### Task 5: Pipeline, README, verified numbers for the video

**Files:**
- Create: `pipeline.py`, `tests/test_pipeline.py`, `README.md`, `RESULTS.md`

**Interfaces:**
- Consumes: `generate_data.main`, `clean.clean`, `clean.write_db`, `db.build_views`, `queries.*`.
- Produces: `run(db_path: str = "data/clean/hanout.db") -> None` (generate CSV → clean → write_db → build_views); `RESULTS.md` written by `pipeline.py --results`.

- [ ] **Step 1: Failing test:**

```python
def test_pipeline_idempotent(tmp_path):
    db = str(tmp_path/"h.db"); run(db); n1 = count_ventes(db); run(db)
    assert count_ventes(db) == n1
```

- [ ] **Step 2: Run → FAIL. Step 3: implement. Step 4: full suite** `.venv\Scripts\python -m pytest -v` → all PASS.

- [ ] **Step 5: `RESULTS.md`** generated from queries, never hand-typed: raw rows, rows removed per step (from `cleaning_report`), CA total, best month, Ramadan months vs others, top 3 products with amounts, top 10 clients share, ventes carnet total, best weekday, sales per city. Header line: "Generated by pipeline.py --results, seed 42".

- [ ] **Step 6: Verify Ramadan 2026 dates** against 2 reliable sources (e.g. Ministère des Habous announcement, a major Moroccan outlet). If they differ from `RAMADAN_2026`, fix the constant, rerun pipeline, regenerate `RESULTS.md`. Note the sources in `RESULTS.md`.

- [ ] **Step 7: README.md** (English): ⚠️ synthetic-data notice first; business problem in one paragraph; pipeline diagram; how to run (venv, `python pipeline.py`, `streamlit run app.py`); the cleaning table; 2–3 screenshots; key findings copied from `RESULTS.md`; placeholder line for the dashboard link (filled after Ayoub deploys).

- [ ] **Step 8: Fresh-clone check.** Copy the project (without `.venv` and `data/`) to the scratchpad, create a new venv from `requirements.txt`, run `pipeline.py` and `pytest`. Expected: all PASS, `RESULTS.md` identical to the original.

- [ ] **Step 9: Commit** `docs: README, results, pipeline`.

---

## After the plan (not part of execution, needs Ayoub)
- Create the GitHub repo + push, deploy on Streamlit Community Cloud (Ayoub's accounts).
- Long video: `yt-brief` → `yt-packaging` → `yt-outline`, numbers only from `RESULTS.md`.
