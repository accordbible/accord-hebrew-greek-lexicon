# AccordBible Hebrew & Greek Lexicons (`ABHL` & `ABGL`) — v2.0

**Original, corpus-grounded, WSD-quantified Biblical Hebrew, Biblical Aramaic, Septuagint (LXX), and New Testament (NT) Greek lexicons** — authored 100% from scratch in clean BibleMate native HTML, factually verified against standard academic reference works with **zero copied proprietary text**, enriched with **1.188M-word Stem- & Voice-Aware Word-Sense Disambiguation (WSD)**, and published in **English**, **Traditional Chinese (繁體中文)**, and **Simplified Chinese (简体中文)**.

---

## Why `ABHL` & `ABGL` Stand Apart (Key Edges Over Traditional Lexicons)

Traditional print lexicons (**HALOT**, **BDBE**, **BDAG**, **LSJ**) are foundational scholarly monuments, yet they were built for paper constraints: dense single-paragraph blocks packed with nineteenth-century abbreviations (`pf.`, `sffx.`, `v.l.`, `al.`, `q.v.`), approximate occurrence counts (`ca. 2500×`), proprietary licensing, English/German-only prose, and a rigid wall between Septuagint and New Testament vocabulary.

`ABHL` and `ABGL` were engineered from the ground up to surpass those limitations:

| Edge / Dimension | Traditional Print Lexicons (HALOT / BDBE / BDAG / LSJ) | AccordBible Lexicons (`ABHL` & `ABGL` v2.0) |
| :--- | :--- | :--- |
| **1. 100% Original & Copyright-Free Prose** | Proprietary copyrighted text | **23,850 / 23,850 (100.00%)** original authored `Core Meaning` & `Lexical Analysis` — factually audited against standard reference lexicons with **0% copied text** |
| **2. Unified NT + LXX Greek (`ABGL`)** | Split across NT-only (`BDAG`) and Classical (`LSJ`) lexicons | Single sequential ID system (`ABGL1`–`ABGL15122`) covering **100% of NT + 100% of LXX** (54 OT & Deuterocanonical books), with dedicated **LXX Context**, **NT Context**, and WSD-backed **LXX → NT Semantic Bridge** (`4,006` shared lemmas) |
| **3. Stem- & Voice-Aware WSD + Quantitative Sense Frequencies (New in v2.0)** | Unquantified sense lists (`1.`, `2.`, `3.`) and static lemma glosses | **1,188,287** disambiguated words in EN & TC (`2.37M` rows) matching Hebrew/Aramaic binyanim & Greek voices to numbered senses — powering real WSD **`Corpus Renderings` / `語料譯法`** and inline **`[N×, P%; <ref>...]`** sense-frequency badges across `6,530` `ABHL` + `8,091` `ABGL` entries |
| **4. Exact, Audited Corpus Precision** | Approximate or selective frequency notes (`al.`, `etc.`) | **1,188,287 / 1,188,287 (100.00%)** word-by-word audited mappings (`426,581` OT + `138,013` NT + `623,693` LXX) with exact counts by book, genre, stem, conjugation, and case |
| **5. Information-Theoretic Semantic Dispersion & "Distinguish From"** | None | Built-in **ABT Semantic Dispersion** (Shannon entropy $H$, effective renderings $2^H$) and clickable **Distinguish From (Shared ABT Renderings)** peer links (e.g., `δύναμις` ↔ `כֹּחַ`, `עֹז`, `κράτος`; `ἀγάπη` ↔ `אהב`, `φιλέω`) |
| **6. Full Morphological Paradigms & Collocations** | Inline cryptic abbreviations | Structured **Binyan × Conjugation** (Qal, Niphal, Piel, Hiphil, Peal, Pael, Haphel…), **Nominal State × Number**, **Tense × Voice / Case × Number**, and corpus-extracted **Recurring Collocations** |
| **7. Native Trilingual Suite (EN · 繁 · 简)** | English/German only | Complete parallel editions in **English**, **Traditional Chinese (`-TC`)**, and **Simplified Chinese (`-SC`)**, with native Chinese **`語料譯法`**, quantitative sense frequencies, bilingual Hebrew stem labels (`Qal（基本幹）`), and ABT-TC dispersion & distinctions |
| **8. SBL Transliteration, Curated Onomastics & Interactive HTML** | Static print citations & inconsistent transliteration | Clean Unicode `NFC` **SBL Academic** transliteration + BibleMate phonetic pronunciation across all `23,850` lemmas and `1.18M` words, **3,476** curated Onomastic Profiles, clickable `bcv`/`searchBook`/`searchCode` links, internal root families, and external scholarly cross-references (`HALOT`, `BDBE`, `CHALOT`, `BDAG`, `LSJ`, `eStrong`) |

---

## Corpus Scope & Compiled Databases (`lexicons/`)

All `.lexicon` files use the standard indexed BibleMate SQLite schema (`Lexicon(Topic NVARCHAR(100), Definition TEXT)` + `idx_topic`), containing an `info` row, every canonical `ABHL#`/`ABGL#` entry, and every normalized `eStrong` (`H...`/`G...`) lookup topic:

| Database | Language | Entries (`Primary` + `eStrong` + `info`) | Size (v2.0) | Coverage |
| :--- | :--- | ---: | ---: | :--- |
| `lexicons/ABHL.lexicon` | English | **17,342** (`8,728` `ABHL#` + `8,613` `H#` + `1`) | **68.02 MB** | `8,030` Hebrew + `698` Aramaic (`426,581` OT words) · WSD-quantified |
| `lexicons/ABHL-TC.lexicon` | Traditional Chinese (繁體中文) | **17,342** (`8,728` `ABHL#` + `8,613` `H#` + `1`) | **68.45 MB** | Native `語料譯法`, sense frequencies, ABT-TC dispersion & bilingual stems |
| `lexicons/ABHL-SC.lexicon` | Simplified Chinese (简体中文) | **17,342** (`8,728` `ABHL#` + `8,613` `H#` + `1`) | **68.45 MB** | OpenCC (`t2s`) Simplified Chinese edition |
| `lexicons/ABGL.lexicon` | English | **24,988** (`15,122` `ABGL#` + `9,865` `G#` + `1`) | **88.26 MB** | `4,006` NT & LXX · `1,389` NT-only · `9,727` LXX-only (`761,706` words) · WSD-quantified |
| `lexicons/ABGL-TC.lexicon` | Traditional Chinese (繁體中文) | **24,988** (`15,122` `ABGL#` + `9,865` `G#` + `1`) | **92.52 MB** | Native `語料譯法`, sense frequencies, WSD `LXX → NT` bridge & 3-scope layout |
| `lexicons/ABGL-SC.lexicon` | Simplified Chinese (简体中文) | **24,988** (`15,122` `ABGL#` + `9,865` `G#` + `1`) | **92.52 MB** | OpenCC (`t2s`) Simplified Chinese edition |

---

## Corpus-Level WSD Datasets (`tsv/morphology*_refined.tsv` & `tsv/morphology*_tc.tsv`)

Introduced in **v2.0**, four companion word-level TSV tables pair every word in the Hebrew OT, Greek NT, and Septuagint (LXX) with `GlossContextSpecificConcise`, `GlossContextSpecific`, `GlossContextSpecificSenseTag`, and `TranslationContextualSense`:

| Dataset | Corpus | Language | Rows | Size |
| :--- | :--- | :--- | ---: | ---: |
| `tsv/morphology_refined.tsv` | MT OT + Greek NT | English | **564,594** | 47.06 MB |
| `tsv/morphology_tc.tsv` | MT OT + Greek NT | Traditional Chinese | **564,594** | 52.14 MB |
| `tsv/morphologyLXX_refined.tsv` | Septuagint (Rahlfs LXX) | English | **623,693** | 47.14 MB |
| `tsv/morphologyLXX_tc.tsv` | Septuagint (Rahlfs LXX) | Traditional Chinese | **623,693** | 53.75 MB |

---

## Release History & Quality Assurance (v1.1 → v2.0)

- **v2.0 (`2027-01-01`) — Stem- & Voice-Aware WSD & Quantitative Sense-Frequency Upgrade**: Built 4 corpus-wide WSD TSVs (`1,188,287` words × EN & TC = `2,376,574` rows) using Hebrew/Aramaic binyan matching and Greek verb voice matching (`scripts/build_wsd_morphology_tsvs.py`, `scripts/build_wsd_morphology_lxx_tsvs.py`); upgraded all 6 lexicons (`scripts/upgrade_abhl_abgl_from_wsd.py`) with real WSD **`Corpus Renderings` / `語料譯法`**, inline quantitative sense frequencies (`[N×, P%; <ref>...]`) across `6,530` `ABHL` / `8,091` `ABGL` EN entries (`6,136` / `7,500` in TC/SC), refreshed `Accord Bible Contextual Renderings`, upgraded WSD **`LXX → NT Bridge`** across all `4,006` shared lemmas, and interactive `searchBook`/`searchCode` links (`docs/V2_0_WSD_UPGRADE.md`).
- **v1.5.1 (`2026-12-26`) — Upstream `ABT-TC` Alignment Refresh**: Re-enriched and recompiled `ABHL-TC`/`-SC` and `ABGL-TC`/`-SC` from the cleaned `ABT-TC` alignment (`442` verses fixed upstream: `1,240 → 0` NT multi-ID tags; `0` plain-text diffs).
- **v1.5 — Trilingual Editions & ABT Concordance Enrichment**: Produced `ABHL-TC`/`-SC` and `ABGL-TC`/`-SC`, embedded **ABT Semantic Dispersion** and clickable **Distinguish From** shared-rendering peer links, and verified `0` unbalanced HTML tags and `0` missing mapping IDs across all `1,188,287` corpus rows.
- **v1.4 — Corpus-Wide Factual QA Audit**: Screened all **16,185** remaining non-name entries (`6,207` `ABHL` + `9,978` `ABGL`) against reference lexicons (**98.68%** clean on first pass; all **208** confirmed defects fixed in original prose) (`docs/V1_4_FACTUAL_QA_AUDIT.md`).
- **v1.2 & v1.3 — Contextual Renderings, Top-450 Pro Review & Bidirectional Audits**: Added verse-backed `Accord Bible Contextual Renderings` across `8,702` `ABHL` + `15,074` `ABGL` entries; reorganized all `15,122` `ABGL` entries into a clean chronological 3-scope layout (`NT & LXX`, `LXX only`, `NT only`); upgraded **450** foundational lemmas (`150` OT, `150` NT, `150` LXX-only) via high-tier `pro` review; audited and documented **800** EN and **31** TC translation fixes (`docs/V1_2_REFINEMENT_AND_AUDIT.md`, `docs/V1_3_LXX_REFINEMENT_AND_AUDIT.md`).
- **v1.1 — Onomastics & SBL Transliteration**: Integrated **2,366** `ABHL` and **1,110** `ABGL` curated proper-name profiles; standardized Unicode `NFC` headwords, SBL Academic transliteration, and phonetic pronunciation (`docs/TRANSLITERATION_AND_ONOMASTICS_V1_1.md`).

---

## Repository Structure

```text
accord-hebrew-greek-lexicon/
├── README.md                          # This overview (v2.0)
├── index.html                         # Interactive HTML showcase & sample previews
├── lexicons/                          # Ready-to-use BibleMate SQLite .lexicon databases
│   ├── ABHL.lexicon                   # English Hebrew/Aramaic (68.02 MB)
│   ├── ABHL-TC.lexicon                # Traditional Chinese Hebrew/Aramaic (68.45 MB)
│   ├── ABHL-SC.lexicon                # Simplified Chinese Hebrew/Aramaic (68.45 MB)
│   ├── ABGL.lexicon                   # English Unified NT + LXX Greek (88.26 MB)
│   ├── ABGL-TC.lexicon                # Traditional Chinese Unified Greek (92.52 MB)
│   └── ABGL-SC.lexicon                # Simplified Chinese Unified Greek (92.52 MB)
├── tsv/                               # Canonical TSV sources, WSD tables, mappings & audit logs
│   ├── ABHL.tsv, ABHL-TC.tsv, ABHL-SC.tsv
│   ├── ABGL.tsv, ABGL-TC.tsv, ABGL-SC.tsv
│   ├── morphology_refined.tsv         # 564,594 OT+NT EN WSD rows (v2.0)
│   ├── morphology_tc.tsv              # 564,594 OT+NT TC WSD rows (v2.0)
│   ├── morphologyLXX_refined.tsv      # 623,693 LXX EN WSD rows (v2.0)
│   ├── morphologyLXX_tc.tsv           # 623,693 LXX TC WSD rows (v2.0)
│   ├── mapping_ABHL.tsv               # 426,581 OT word mappings
│   ├── mapping_ABGL.tsv               # 138,013 NT word mappings
│   ├── mapping_ABGL_LXX.tsv           # 623,693 LXX word mappings
│   ├── transliteration_ABHL.tsv, transliteration_ABGL.tsv
│   ├── transliteration_AHGB.tsv, transliteration_ARLXX.tsv
│   └── morphology*_corrected.tsv      # Audited EN & TC translation correction logs
├── docs/                              # Detailed technical reports & changelogs
│   ├── V2_0_WSD_UPGRADE.md            # v2.0 WSD & quantitative sense-frequency report
│   ├── PREFACE_AND_FEATURES.md
│   ├── TRADITIONAL_CHINESE_EDITION.md
│   ├── TRANSLITERATION_AND_ONOMASTICS_V1_1.md
│   ├── V1_2_REFINEMENT_AND_AUDIT.md
│   ├── V1_3_LXX_REFINEMENT_AND_AUDIT.md
│   └── V1_4_FACTUAL_QA_AUDIT.md
└── scripts/                           # Reproducible build, WSD, upgrade & compiler scripts
```

---

## Companion Repository

For the full bidirectional **Source → Target Dispersion** and **Target → Source Convergence ("Hidden Distinctions")** matrices and reverse-concordance SQLite databases (`ABT_Concordance*.lexicon`), see **[accordbible/ABT-concordance](https://github.com/accordbible/ABT-concordance)**.

---

## License

<a href="https://github.com/accordbible/accord-hebrew-greek-lexicon">AccordBible Hebrew & Greek Lexicons</a> © 2027 by <a href="https://accordbible.org">AccordBible.org</a> is licensed under <a href="https://creativecommons.org/licenses/by-nc-sa/4.0/">Creative Commons Attribution-NonCommercial-ShareAlike 4.0 International</a><img src="https://mirrors.creativecommons.org/presskit/icons/cc.svg" alt="" style="max-width: 1em;max-height:1em;margin-left: .2em;"><img src="https://mirrors.creativecommons.org/presskit/icons/by.svg" alt="" style="max-width: 1em;max-height:1em;margin-left: .2em;"><img src="https://mirrors.creativecommons.org/presskit/icons/nc.svg" alt="" style="max-width: 1em;max-height:1em;margin-left: .2em;"><img src="https://mirrors.creativecommons.org/presskit/icons/sa.svg" alt="" style="max-width: 1em;max-height:1em;margin-left: .2em;">
