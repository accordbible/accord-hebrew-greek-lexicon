# AccordBible Hebrew & Greek Lexicons (`ABHL` & `ABGL`)

**Original, corpus-grounded, scholarly-grade Biblical Hebrew, Biblical Aramaic, Septuagint (LXX), and New Testament (NT) Greek lexicons** — authored 100% from scratch in clean BibleMate native HTML, factually verified against standard academic reference works with **zero copied proprietary text**, and published in **English**, **Traditional Chinese (繁體中文)**, and **Simplified Chinese (简体中文)**.

---

## Why `ABHL` & `ABGL` Stand Apart (Key Edges Over Traditional Lexicons)

Traditional print lexicons (**HALOT**, **BDBE**, **BDAG**, **LSJ**) are foundational scholarly monuments, yet they were built for paper constraints: dense single-paragraph blocks packed with nineteenth-century abbreviations (`pf.`, `sffx.`, `v.l.`, `al.`, `q.v.`), approximate occurrence counts (`ca. 2500×`), proprietary licensing, English/German-only prose, and a rigid wall between Septuagint and New Testament vocabulary.

`ABHL` and `ABGL` were engineered from the ground up to surpass those limitations:

| Edge / Dimension | Traditional Print Lexicons (HALOT / BDBE / BDAG / LSJ) | AccordBible Lexicons (`ABHL` & `ABGL`) |
| :--- | :--- | :--- |
| **1. 100% Original & Copyright-Free Prose** | Proprietary copyrighted text | **23,850 / 23,850 (100.00%)** original authored `Core Meaning` & `Lexical Analysis` — factually audited against standard reference lexicons with **0% copied text** |
| **2. Unified NT + LXX Greek (`ABGL`)** | Split across NT-only (`BDAG`) and Classical (`LSJ`) lexicons | Single sequential ID system (`ABGL1`–`ABGL15122`) covering **100% of NT + 100% of LXX** (54 OT & Deuterocanonical books), with dedicated **LXX Context**, **NT Context**, and **LXX → NT Semantic Bridge** |
| **3. Exact, Audited Corpus Precision** | Approximate or selective frequency notes (`al.`, `etc.`) | **1,188,287 / 1,188,287 (100.00%)** word-by-word audited mappings (`426,581` OT + `138,013` NT + `623,693` LXX) with exact counts by book, genre, stem, conjugation, and case |
| **4. Information-Theoretic Semantic Dispersion & "Distinguish From"** | None | Built-in **ABT Semantic Dispersion** (Shannon entropy $H$, effective renderings $2^H$) and clickable **Distinguish From (Shared ABT Renderings)** peer links (e.g., `δύναμις` ↔ `כֹּחַ`, `עֹז`, `κράτος`; `ἀγάπη` ↔ `אהב`, `φιλέω`) |
| **5. Full Morphological Paradigms & Collocations** | Inline cryptic abbreviations | Structured **Binyan × Conjugation** (Qal, Niphal, Piel, Hiphil, Peal, Pael, Haphel…), **Nominal State × Number**, **Tense × Voice / Case × Number**, and corpus-extracted **Recurring Collocations** |
| **6. Native Trilingual Suite (EN · 繁 · 简)** | English/German only | Complete parallel editions in **English**, **Traditional Chinese (`-TC`)**, and **Simplified Chinese (`-SC`)**, with bilingual Hebrew stem labels (`Qal（基本幹）`) and native Chinese ABT-TC dispersion & distinctions |
| **7. SBL Transliteration & Curated Onomastics** | Inconsistent or legacy transliteration | Clean Unicode `NFC` **SBL Academic** transliteration + BibleMate phonetic pronunciation across all `23,850` lemmas and `1.18M` words, plus **3,476** curated Onomastic Profiles (`EN`/`TC` names, meanings, aliases, first occurrence, `People`/`Locations` links) |
| **8. Interactive BibleMate Native HTML** | Static print citations | Clickable verse references (`bcv`), internal root/cognate families (`abhlid`/`abglid`), and external scholarly cross-references (`lex`, `halotid`, `bdbeid`, `chalotid`, `bdagid`, `lsjid`) |

---

## Corpus Scope & Compiled Databases (`lexicons/`)

All `.lexicon` files use the standard indexed BibleMate SQLite schema (`Lexicon(Topic NVARCHAR(100), Definition TEXT)` + `idx_topic`), containing an `info` row, every canonical `ABHL#`/`ABGL#` entry, and every normalized `eStrong` (`H...`/`G...`) lookup topic:

| Database | Language | Entries (`Primary` + `eStrong` + `info`) | Size | Coverage |
| :--- | :--- | ---: | ---: | :--- |
| `lexicons/ABHL.lexicon` | English | **17,342** (`8,728` `ABHL#` + `8,613` `H#` + `1`) | **58.51 MB** | `8,030` Hebrew + `698` Aramaic (`426,581` OT words) |
| `lexicons/ABHL-TC.lexicon` | Traditional Chinese (繁體中文) | **17,342** (`8,728` `ABHL#` + `8,613` `H#` + `1`) | **58.45 MB** | Native ABT-TC dispersion, distinctions & bilingual stem labels |
| `lexicons/ABHL-SC.lexicon` | Simplified Chinese (简体中文) | **17,342** (`8,728` `ABHL#` + `8,613` `H#` + `1`) | **58.43 MB** | OpenCC (`t2s`) Simplified Chinese edition |
| `lexicons/ABGL.lexicon` | English | **24,988** (`15,122` `ABGL#` + `9,865` `G#` + `1`) | **79.54 MB** | `4,006` NT & LXX · `1,389` NT-only · `9,727` LXX-only (`761,706` words) |
| `lexicons/ABGL-TC.lexicon` | Traditional Chinese (繁體中文) | **24,988** (`15,122` `ABGL#` + `9,865` `G#` + `1`) | **82.21 MB** | Native ABT-TC dispersion, distinctions & 3-scope layout |
| `lexicons/ABGL-SC.lexicon` | Simplified Chinese (简体中文) | **24,988** (`15,122` `ABGL#` + `9,865` `G#` + `1`) | **82.07 MB** | OpenCC (`t2s`) Simplified Chinese edition |

---

## Multi-Stage Quality Assurance (v1.1 → v1.5)

- **v1.1 — Onomastics & SBL Transliteration**: Integrated **2,366** `ABHL` and **1,110** `ABGL` (`566` NT + `544` LXX-bridged) curated proper-name profiles; standardized Unicode `NFC` Hebrew/Greek headwords, SBL Academic transliteration, and phonetic pronunciation (`docs/TRANSLITERATION_AND_ONOMASTICS_V1_1.md`).
- **v1.2 & v1.3 — Contextual Renderings, Top-450 Pro Review & Bidirectional Audits**: Added verse-backed `Accord Bible Contextual Renderings` across `8,702` `ABHL` + `15,074` `ABGL` entries; reorganized all `15,122` `ABGL` entries into a clean chronological 3-scope layout (`NT & LXX`, `LXX only`, `NT only`); upgraded **450** foundational lemmas (`150` OT, `150` NT, `150` LXX-only) via high-tier `pro` review; audited and documented **800** translation fixes in `tsv/morphology_corrected.tsv` (`528`) and `tsv/morphologyLXX_corrected.tsv` (`272`), plus **31** Chinese fixes in `tsv/morphology_tc_corrected.tsv` (`24`) and `tsv/morphologyLXX_tc_corrected.tsv` (`7`) (`docs/V1_2_REFINEMENT_AND_AUDIT.md`, `docs/V1_3_LXX_REFINEMENT_AND_AUDIT.md`).
- **v1.4 — Corpus-Wide Factual QA Audit**: Screened all **16,185** remaining non-name entries (`6,207` `ABHL` + `9,978` `ABGL`) against reference lexicons (**98.68%** clean on first pass; all **208** confirmed defects fixed in original prose) (`docs/V1_4_FACTUAL_QA_AUDIT.md`).
- **v1.5 — Trilingual Editions & ABT Concordance Enrichment**: Produced `ABHL-TC`/`-SC` and `ABGL-TC`/`-SC`, embedded **ABT Semantic Dispersion** (`6,001` OT + `3,477` NT lemmas) and clickable **Distinguish From** shared-rendering peer links (`2,896` OT + `1,976` NT in EN; native Chinese ABT-TC in TC/SC), and verified **`0`** unbalanced HTML tags (`<heb>`, `<grk>`, `<p>`) and **`0`** missing mapping IDs across all `1,188,287` corpus rows.

---

## Repository Structure

```text
accord-hebrew-greek-lexicon/
├── README.md                          # This overview
├── index.html                         # Interactive HTML showcase & sample previews
├── lexicons/                          # Ready-to-use BibleMate SQLite .lexicon databases
│   ├── ABHL.lexicon                   # English Hebrew/Aramaic (58.51 MB)
│   ├── ABHL-TC.lexicon                # Traditional Chinese Hebrew/Aramaic (58.45 MB)
│   ├── ABHL-SC.lexicon                # Simplified Chinese Hebrew/Aramaic (58.43 MB)
│   ├── ABGL.lexicon                   # English Unified NT + LXX Greek (79.54 MB)
│   ├── ABGL-TC.lexicon                # Traditional Chinese Unified Greek (82.21 MB)
│   └── ABGL-SC.lexicon                # Simplified Chinese Unified Greek (82.07 MB)
├── tsv/                               # Canonical TSV sources, mappings & audit tables
│   ├── ABHL.tsv, ABHL-TC.tsv, ABHL-SC.tsv
│   ├── ABGL.tsv, ABGL-TC.tsv, ABGL-SC.tsv
│   ├── mapping_ABHL.tsv               # 426,581 OT word mappings
│   ├── mapping_ABGL.tsv               # 138,013 NT word mappings
│   ├── mapping_ABGL_LXX.tsv           # 623,693 LXX word mappings
│   ├── transliteration_ABHL.tsv, transliteration_ABGL.tsv
│   ├── transliteration_AHGB.tsv, transliteration_ARLXX.tsv
│   └── morphology*_corrected.tsv      # Audited EN & TC translation correction logs
├── docs/                              # Detailed technical reports & changelogs
│   ├── PREFACE_AND_FEATURES.md
│   ├── TRADITIONAL_CHINESE_EDITION.md
│   ├── TRANSLITERATION_AND_ONOMASTICS_V1_1.md
│   ├── V1_2_REFINEMENT_AND_AUDIT.md
│   ├── V1_3_LXX_REFINEMENT_AND_AUDIT.md
│   └── V1_4_FACTUAL_QA_AUDIT.md
└── scripts/                           # Reproducible build, enrichment & compiler scripts
```

---

## Companion Repository

For the full bidirectional **Source → Target Dispersion** and **Target → Source Convergence ("Hidden Distinctions")** matrices and reverse-concordance SQLite databases (`ABT_Concordance*.lexicon`), see **[accordbible/ABT-concordance](https://github.com/accordbible/ABT-concordance)**.

---

## License

<a href="https://github.com/accordbible/accord-hebrew-greek-lexicon">AccordBible Hebrew & Greek Lexicons</a> © 2027 by <a href="https://accordbible.org">AccordBible.org</a> is licensed under <a href="https://creativecommons.org/licenses/by-nc-sa/4.0/">Creative Commons Attribution-NonCommercial-ShareAlike 4.0 International</a><img src="https://mirrors.creativecommons.org/presskit/icons/cc.svg" alt="" style="max-width: 1em;max-height:1em;margin-left: .2em;"><img src="https://mirrors.creativecommons.org/presskit/icons/by.svg" alt="" style="max-width: 1em;max-height:1em;margin-left: .2em;"><img src="https://mirrors.creativecommons.org/presskit/icons/nc.svg" alt="" style="max-width: 1em;max-height:1em;margin-left: .2em;"><img src="https://mirrors.creativecommons.org/presskit/icons/sa.svg" alt="" style="max-width: 1em;max-height:1em;margin-left: .2em;">
