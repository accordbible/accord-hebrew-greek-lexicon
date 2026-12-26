# AccordBible Lexicons: Preface & Scholarly Overview
### *AccordBible Hebrew Lexicon (ABHL)* & *AccordBible Greek Lexicon (ABGL)*

---

## Preface

For over a century, serious students of Scripture have relied on monumental print lexicons—**BDB/BDBE** and **HALOT** for Biblical Hebrew and Aramaic, and **BDAG** and **LSJ** for Biblical and Classical Greek. While those reference works laid the indispensable foundation of modern biblical lexicography, they were designed for the constraints of ink and paper: dense walls of text, cryptic nineteenth-century abbreviations (`pf.`, `sffx.`, `al.`, `v.l.`, `sq.`, `q.v.`), incomplete or selective occurrence counts, and a sharp divide between Septuagint (LXX) and New Testament (NT) lexical tools.

The **AccordBible Hebrew Lexicon (`ABHL`)** and **AccordBible Greek Lexicon (`ABGL`)** were created from scratch for a new generation of digital biblical study. Built directly against audited, word-by-word morphological databases of the entire Hebrew Bible (OT), the Septuagint (LXX), and the Greek New Testament (NT), **every single entry** (`23,850` / `23,850`, **100.00%**) carries an **original authored `Core Meaning` and `Lexical Analysis`**—factually verified against authoritative reference lexicons with **zero copied proprietary text**.

---

## Corpus Scope, Original Coverage & Compiled Databases

| Lexicon | Target Corpus | Canonical Entries | Original `Lexical Analysis` | `eStrong` Lookup Topics | Compiled `.lexicon` | Total Mapped Word Occurrences |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: |
| **ABHL** (*AccordBible Hebrew Lexicon*) | Masoretic OT (`morphology.sqlite`, Books 1–39) | **8,728** (`8,030` Hebrew · `698` Aramaic) | **8,728 / 8,728 (100.00%)** | **8,613** (`17,342` total rows w/ `info`) | `ABHL.lexicon` (`52.73 MB`) | **426,581** (`mapping_ABHL.tsv`) |
| **ABGL** (*AccordBible Greek Lexicon*) | Unified NT (`morphology.sqlite`, Books 40–66) + Septuagint (`morphologyLXX.sqlite`, 54 OT & Deuterocanonical books) | **15,122** (`4,006` NT & LXX · `1,389` NT-only · `9,727` LXX-only) | **15,122 / 15,122 (100.00%)** | **9,865** (`24,988` total rows w/ `info`) | `ABGL.lexicon` (`76.71 MB`) | **761,706** (`138,013` NT · `623,693` LXX) |
| **Combined** | **Entire Biblical Corpus (OT + LXX + NT)** | **23,850** | **23,850 / 23,850 (100.00%)** | **18,478** (`42,330` total rows w/ `info`) | **129.44 MB** | **1,188,287 (100.00%)** |

- **v1.2–v1.4 Contextual Renderings, Top-450 Pro Review, 3-Scope `ABGL` Layout, Bidirectional Audits & Full Factual QA**: **`8,702` `ABHL`** and **`15,074` `ABGL`** entries feature verse-backed `Accord Bible Contextual Renderings`; all `15,122` `ABGL` entries follow a clean chronological 3-scope layout (`NT & LXX`, `LXX only`, `NT only`); **`450`** foundational lemmas received high-tier `pro`-model upgrades; all **`16,185`** remaining non-name lemmas passed a two-stage factual QA audit against `HALOT`/`BDBE`/`CHALOT`/`BDAG`/`LSJ` (`98.68%` clean, `208` confirmed defects fixed in original prose); **`9,046`** rare/hapax entries carry transparent `Provenance Note:` blocks; and **`800`** verified translation fixes are documented in `morphology_corrected.tsv` (`528`) and `morphologyLXX_corrected.tsv` (`272`).

- **Curated v1.1 Onomastic Profiles & SBL Transliteration**: **2,366** `ABHL` and **1,110** `ABGL` (`566` NT + `544` LXX-bridged) entries include curated EN/TC names, categories, first-occurrence links, meanings, aliases, contextual variants, and `People`/`Locations` (`exlbp`/`exlbl`) links; all `23,850` lemmas use clean Unicode-normalized **SBL Academic** transliteration & BibleMate phonetic pronunciation.
- **Trilingual Editions (English · 繁體中文 · 简体中文)**: Available across **6** compiled BibleMate `.lexicon` databases — English (`ABHL`, `ABGL`), Traditional Chinese (`ABHL-TC`, `ABGL-TC`), and Simplified Chinese (`ABHL-SC`, `ABGL-SC`) — with bilingual Hebrew/Aramaic stem labels (`Qal（基本幹）` / `Qal（基本干）`), audited Chinese contextual renderings (`morphology_tc_corrected.tsv` / `morphologyLXX_tc_corrected.tsv`), and full `eStrong` lookup support.
- **Structural & Referential Integrity**: **0** duplicate `Lexical Analysis:` blocks, **0** section-order or HTML defects, and **0** missing IDs across `mapping_ABHL.tsv`, `mapping_ABGL.tsv`, and `mapping_ABGL_LXX.tsv`.

---

## Core Strengths & Features

### 1. Designed to Surpass Traditional Print Lexicons
| Feature | Traditional Print Lexicons (HALOT / BDBE / BDAG / LSJ) | AccordBible Lexicons (`ABHL` & `ABGL`) |
| :--- | :--- | :--- |
| **Originality & Licensing** | Proprietary copyrighted print text | **100.00% original authored `Core Meaning` & `Lexical Analysis`** across all `23,850` entries, factually audited against standard reference lexicons |
| **Readability** | Dense single-block paragraphs packed with Latin/German abbreviations | Crisp multi-section HTML with structured `I./II.` & `1./2.` sense hierarchies, bulleted paradigms, and plain modern scholarly English |
| **Corpus Precision** | Approximate or selective frequency notes (`ca. 2500×`, `al.`) | Exact, audited occurrence counts across every book, biblical section, stem, conjugation, and case |
| **Unified NT + LXX** | Fragmented across separate NT (`BDAG`) and Classical (`LSJ`) lexicons | Single unified `ABGL` with dedicated **LXX Context**, **NT Context**, and **LXX → NT Bridge** sections |
| **Morphological Paradigms** | Inline abbreviations requiring manual decoding | Full **Binyan × Conjugation** (Hebrew/Aramaic), **State × Number** (nominals), and **Tense × Voice / Case × Number** (Greek) lists with exact attested forms |
| **Syntactic Collocations** | Occasional hand-picked idioms | Corpus-wide recurring phrase & collocation patterns extracted directly from OT clauses, LXX verses, and NT verses with exact frequencies |
| **Interactive Navigation** | Static citations | Clickable BibleMate native HTML: verse references (`bcv`), cognate word families (`abhlid`/`abglid`), and cross-references (`lex`, `halotid`, `bdbeid`, `chalotid`, `bdagid`, `lsjid`) |

### 2. AccordBible Hebrew Lexicon (`ABHL`) Highlights
- **100% Original Semantic & Lexical Analysis**: Every one of the `8,728` entries features original prose covering root/etymology, binyan-specific senses, literal vs. figurative/theological usage, and concise historical/genealogical identification for proper names.
- **Hebrew & Aramaic Separation**: Dedicated entries for Biblical Hebrew (`8,030`) and Biblical Aramaic (`698`), preventing Aramaic-in-Hebrew or Hebrew-in-Aramaic cross-contamination.
- **Complete Binyan × Conjugation Analysis**: Covers every attested stem (*Qal, Niphal, Piel, Pual, Hiphil, Hophal, Hithpael, Polel*, and Aramaic *Peal, Peil, Pael, Haphel, Hithpeel, Hithpaal*)—including substantivized participles—broken down by conjugation (*Perfect, Imperfect, Wayyiqtol, Imperative, Infinitive Construct/Absolute, Active/Passive Participle*) with vocalized forms and genre-diverse verse links.
- **Nominal State & Suffix Paradigms**: Breaks down nouns and adjectives across *Absolute, Construct, With Pronominal Suffix × Singular, Plural, Dual*.
- **Clause-Level Collocations & Root Families**: Surfaces recurring Hebrew syntactic combinations and links sibling `ABHL` entries sharing the same consonantal root.

### 3. AccordBible Greek Lexicon (`ABGL`) Highlights
- **100% Original Semantic & Lexical Analysis**: Every one of the `15,122` entries (including NT-only, LXX-only, Deuterocanonical words, proper names, and Hebrew/Aramaic transliterations) features original prose covering root/etymology, classical/LXX/NT sense development, case/voice nuance, and historical/biblical identification.
- **True Unified Biblical Greek**: Covers **every** word in both the Greek New Testament and the Septuagint (including Deuterocanonical books) under one sequential ID system (`ABGL1`–`ABGL15122`).
- **Dual-Corpus Contextual Architecture**: For the `4,006` words appearing in both corpora, `ABGL` presents:
  1. **Septuagint (LXX) Context**: distribution across Pentateuch, Historical, Poetry & Wisdom, Prophets, and Deuterocanonical books; LXX paradigms; LXX collocations; clickable LXX citations.
  2. **New Testament (NT) Context**: distribution across Gospels, Acts, Pauline Epistles, General Epistles, and Revelation; NT paradigms; NT collocations; clickable NT citations.
  3. **LXX → NT Semantic & Contextual Bridge**: highlights continuity and shifts in primary renderings and frequency from the Septuagint into the New Testament.

---

## Native BibleMate HTML Architecture & Compilation

Every entry in `ABHL.tsv` and `ABGL.tsv` is authored directly in clean, balanced **BibleMate native HTML** (zero raw MyBible pseudo-tags):
- Script spans: `<heb>...</heb>` and `<grk>...</grk>`
- Clickable Scripture links: `<ref onclick="bcv(book,chapter,verse)">Book Ch:V</ref>`
- Clickable internal family links: `<entry onclick="abhlid('ABHL#')">` and `<entry onclick="abglid('ABGL#')">`
- Interactive scholarly cross-references: `<entry onclick="lex('...')">`, `<entry onclick="halotid('...')">`, `<entry onclick="bdbeid('...')">`, `<entry onclick="chalotid('...')">`, `<entry onclick="bdagid('...')">`, `<entry onclick="lsjid('...')">`

### Recompiling the SQLite `.lexicon` Databases
```bash
python3 scripts/compile_abhl_abgl_lexicons.py
```
This builds indexed BibleMate SQLite `.lexicon` databases (`info` + primary `ABHL#`/`ABGL#` + `eStrong` topics) into both `lexicons/lexicons/` and `/home/eliran/biblemate/data/lexicons/`.

---

## Files Included (`lexicons/ABHL_ABGL/`)

- `ABHL.tsv`, `ABHL-TC.tsv` & `ABHL-SC.tsv` — AccordBible Hebrew Lexicon (`8,728` original entries in English, Traditional Chinese & Simplified Chinese)
- `ABGL.tsv`, `ABGL-TC.tsv` & `ABGL-SC.tsv` — AccordBible Greek Lexicon (`15,122` original entries in English, Traditional Chinese & Simplified Chinese)
- `mapping_ABHL.tsv` — Word-by-word OT Hebrew/Aramaic mapping (`426,581` rows)
- `mapping_ABGL.tsv` — Word-by-word NT Greek mapping (`138,013` rows)
- `mapping_ABGL_LXX.tsv` — Word-by-word LXX Greek mapping (`623,693` rows)
- `transliteration_ABHL.tsv` & `transliteration_ABGL.tsv` — Lemma-level SBL Academic transliteration & pronunciation (`8,728` / `15,122` rows)
- `transliteration_AHGB.tsv` & `transliteration_ARLXX.tsv` — Full word-level transliteration & pronunciation (`564,594` / `623,693` rows)
- `morphology_corrected.tsv` — Verified bidirectional translation audit fixes for `morphology_refined.tsv` (`528` rows, `corrected_translation` in last column)
- `morphologyLXX_corrected.tsv` — Verified bidirectional LXX translation audit fixes for `morphologyLXX.sqlite` (`272` rows, `corrected_translation` in last column)
- `README.md` — Full step-by-step pipeline, regeneration guide & verification documentation
- `morphology_tc_corrected.tsv` & `morphologyLXX_tc_corrected.tsv` — Verified Traditional Chinese translation audit fixes (`24` OT/NT + `7` LXX, `corrected_translation` in last column)
- `TRADITIONAL_CHINESE_EDITION.md` — Full documentation of `ABHL-TC` & `ABGL-TC` hybrid methodology, TC audits & verification
- `V1_4_FACTUAL_QA_AUDIT.md` — Complete v1.4 corpus-wide verification-only factual QA audit report & 208-entry changelog
- `V1_3_LXX_REFINEMENT_AND_AUDIT.md` — Detailed v1.3 LXX audit, 3-scope `ABGL` reorganization & Top-150 LXX-only `pro` review report
- `V1_2_REFINEMENT_AND_AUDIT.md` — Detailed v1.2 contextual ABT enrichment, Top-300 `pro` review & bidirectional audit report
- `TRANSLITERATION_AND_ONOMASTICS_V1_1.md` — Detailed v1.1 transliteration, pronunciation & onomastic standards
- `PREFACE_AND_FEATURES.md` — This Markdown overview
- `index.html` — Interactive HTML showcase & preface

**Compiled BibleMate `.lexicon` databases** (`lexicons/lexicons/` & `/home/eliran/biblemate/data/lexicons/`):
- `ABHL.lexicon` (`52.73 MB`, `17,342` rows) · `ABHL-TC.lexicon` (`53.19 MB`, `17,342` rows) · `ABHL-SC.lexicon` (`53.19 MB`, `17,342` rows)
- `ABGL.lexicon` (`76.71 MB`, `24,988` rows) · `ABGL-TC.lexicon` (`79.42 MB`, `24,988` rows) · `ABGL-SC.lexicon` (`79.42 MB`, `24,988` rows)
