# ABHL & ABGL v1.2 — Contextual ABT Enrichment, High-Tier Pro Review & Bidirectional Translation Audit

**Version:** 1.2  
**Workspace:** `lexicons/ABHL_ABGL/`  
**Compiled Databases:** `lexicons/lexicons/ABHL.lexicon` (52.61 MB, 17,342 rows) & `lexicons/lexicons/ABGL.lexicon` (76.41 MB, 24,988 rows) — byte-identical copies synced to `/home/eliran/biblemate/data/lexicons/`.

---

## Overview

Version 1.2 executes a three-phase scholarly refinement that strengthens both the **AccordBible Lexicons (`ABHL` & `ABGL`)** and the **Accord Bible Translation (`ABT`)** word-level dataset bidirectionally:

1. **Phase 1 — Contextual ABT Renderings & Hapax/LXX Provenance Notes** (`scripts/enrich_abhl_abgl_v1_2.py`):
   - Integrated word-level contextual English renderings and clickable verse citations (`<ref onclick="bcv(b,c,v)">`) from:
     - `/home/eliran/dev/LXX-Rahlfs-1935/28_Refine_Translation_HebrewOT_GreekNT_Gemini/outputs/morphology_refined.tsv` (`564,594` OT+NT rows, read-only)
     - `/home/eliran/biblemate/data/morphologyLXX.sqlite` (`RefinedTranslation`, `623,693` LXX rows, read-only)
   - Enriched **`8,702` / `8,728` `ABHL`** entries and **`15,074` / `15,122` `ABGL`** entries (`5,385` NT + `13,685` LXX) with ranked `Accord Bible Contextual Renderings:` (up to 8 top contextual senses with occurrence counts and clickable verse links).
   - Added concise scholarly `Provenance Note:` blocks on **`1,853`** OT non-name `1×` hapax legomena and **`7,193`** NT/LXX hapax legomena & unmapped LXX transliterations, flagging lexical uncertainty and rare attestation transparently.

2. **Phase 2A — Targeted High-Tier Review (`model="pro"`)** (`scripts/merge_top300_v1_2.py`):
   - Selected the **Top 300** highest-impact theological and core vocabulary entries (**150 OT `ABHL`** + **150 NT `ABGL`**).
   - Upgraded their `Core Meaning` and `Lexical Analysis:` sections using `model="pro"` informed by ABT contextual renderings and fact-checked against `HALOT`, `BDBE`, `CHALOT`, `BDAG`, and `LSJ` (strictly 100% original prose; zero copyrighted text copied).
   - Merged all **300 / 300** upgraded entries cleanly into `ABHL.tsv` and `ABGL.tsv` without altering `Onomastic Profile (v1.1)`, `Accord Bible Contextual Renderings`, `Provenance Note`, or `Cross-References`.

3. **Phase 2B — Bidirectional Translation Audit of `morphology_refined.tsv`** (`scripts/build_morphology_corrected_v1_2.py`):
   - Audited all `564,594` rows of `morphology_refined.tsv` (kept strictly read-only) to identify problematic word-level translations and log verified fixes in **`lexicons/ABHL_ABGL/morphology_corrected.tsv`** (with `corrected_translation` as the final column).
   - **Stage 1 — Semantic/Lexical Audit of Rare & Hapax Terms:**
     - Screened all `564,594` rows for structural defects (`0` markup/script/garble defects) and lexical-gloss divergence, isolating **`560`** candidate rows (`256` hapax mismatches + `304` rare-term mismatches).
     - Audited all **560 / 560** candidates with `model="pro"` against full ABT verse context and actual `HALOT`/`BDBE`/`CHALOT`/`BDAG`/`LSJ` entries (`509` confirmed valid contextual/idiomatic renderings; `51` flagged as `ERROR`).
     - **Manual Scholarly Verification:** Every single one of the `51` flagged cases was manually inspected against `HALOT`/`BDBE`/`CHALOT`/`BDAG`/`LSJ` and `/home/eliran/dev/bible-names/rebuild_v2_with_v3_fixes_applied/name_master.tsv`:
       - **50 confirmed** genuine lexical, grammatical, alignment-swap, or spelling errors (including `wh19926` Gen 36:24 `יֵמִם` `yemim` → `hot springs` per `HALOT3420`; `wh344870` Job 35:15 `ransgression` → `transgression`; `wh311460` Ps 8:1 `ittit` → `Gittith`; `wh355127` Prov 30:1 `אֻכָל` `I am weary` → `Ucal`; `wh212956` Isa 3:3 `חֲרָשִׁים` `craftsman` → `in magic arts` per `BDBE3024`; `wh38009` Exod 16:31 `גַּד` `seed` → `coriander`; `w76437` Acts 18:7 `Tit us` → `Titius`; `w57576`/`w64037`/`w64246` `Δίδυμος` `Didumos` → `Didymus` [confirmed `provisional` in `name_master.tsv`]; `w107846` Phil 4:18 `εὐωδία` `offering` → `aroma` per `BDAG3416`; `w119969` Heb 12:15 `Make sure See` → `See to it that`; `w98666` 2 Cor 5:9 `our goal we` → `we make it our goal`; `w103297` Gal 5:1 `do get trapped` → `get trapped`).
       - **1 excluded false positive:** `wh286651` (Ezek 41:25 `עָב` `There was a overhang`), because Hebrew noun-before-adjective order places `wooden` (`עֵץ`) immediately after `עָב` (`a wooden overhang` in English word order). For the same reason, Hebrew N+Adj `a + vowel` splits (e.g., `a [sacred] assembly`, `a [soothing] aroma`) were excluded corpus-wide.
       - **1 sibling manual catch:** `wh311458` (Ps 8:1 `עַל` `accordin` → `according to`), discovered adjacent to `wh311460` (`ittit` → `Gittith`).
   - **Stage 2 — Corpus-Wide Duplicate-Word Glitch Scan:**
     - Scanned all `564,594` rows for accidental consecutive function-word/pronoun/auxiliary/conjunction duplications and accidental 3×/4× repetitions (e.g., `and and`, `his son son`, `is God God God`, `should abstain from from from from`, `They they They openly they were`, `every every every every`), strictly excluding valid English/biblical distributive nouns (`day day`, `month month`, `head head`) and emphatic repetitions (`holy holy`, `truly truly`, `woe woe`).
     - Caught **`477`** unambiguous duplicate-word glitches (`4` complex multi-word cases manually verified against `morphology.sqlite`).
   - **Total Verified Corrections in `morphology_corrected.tsv`:** **`528`** (`326` OT + `202` NT: `50` `lexical_semantic_audit`, `1` `lexical_spelling_audit`, `477` `duplicate_word_glitch`).

4. **Phase 3 — Overlay, Recompilation & Verification**:
   - `scripts/enrich_abhl_abgl_v1_2.py` overlays `lexicons/ABHL_ABGL/morphology_corrected.tsv` in memory when aggregating ABT contextual renderings (keeping `morphology_refined.tsv` untouched), ensuring corrected renderings (e.g., `hot springs` for `ABHL3171` `יֵמִם`) appear cleanly in the compiled lexicons.
   - Recompiled `ABHL.lexicon` (`52.61 MB`, `17,342` rows) and `ABGL.lexicon` (`76.41 MB`, `24,988` rows) to both `lexicons/lexicons/` and `/home/eliran/biblemate/data/lexicons/`.
   - Verified:
     - SHA-256 byte-identity between workspace and `/home/eliran/biblemate/data/lexicons/` copies.
     - `0` `TBESH`/`TBESG` `Semantic Outline:` blocks.
     - `0` duplicate `Core Meaning:`, `Lexical Analysis:`, `Accord Bible Contextual Renderings:`, or `Provenance Note:` blocks.
     - `0` CSV-quoting artifacts (`""` or wrapped quotes).
     - `100.00%` entry coverage (`8,728` `ABHL` + `15,122` `ABGL`).

---

## `morphology_corrected.tsv` Schema

Located at `lexicons/ABHL_ABGL/morphology_corrected.tsv` (UTF-8, tab-separated, sorted canonically by `book`, `chapter`, `verse`, `wordid`):

| Column | Description |
|--------|-------------|
| `globalid` | Global word ID (`wh...` for OT, `w...` for NT) matching `morphology_refined.tsv` |
| `book` | Canonical book number (`1`–`39` OT, `40`–`66` NT) |
| `wordid` | Integer `WordID` in `morphology.sqlite` |
| `chapter` | Chapter number |
| `verse` | Verse number |
| `Lexeme` | Hebrew/Aramaic or Greek lemma from `morphology.sqlite` |
| `FormattedWord` | Inflected surface form from `morphology.sqlite` |
| `refined_translation` | Original problematic rendering in `morphology_refined.tsv` |
| `audit_category` | `lexical_semantic_audit`, `lexical_spelling_audit`, or `duplicate_word_glitch` |
| `lexicon_ref` | Primary verifying reference entry (`HALOT#`, `BDBE#`, `CHALOT#`, `BDAG#`, `LSJ#`) |
| `reason` | Concise scholarly/grammatical explanation of the defect |
| `corrected_translation` | Verified corrected rendering (**last column**) |

---

## Regeneration Commands

```bash
# 1. Regenerate morphology_corrected.tsv (reads morphology_refined.tsv & morphology.sqlite read-only)
python3 scripts/build_morphology_corrected_v1_2.py

# 2. (Optional) Re-merge the 300 pro-upgraded entries into ABHL.tsv & ABGL.tsv
python3 scripts/merge_top300_v1_2.py

# 3. Re-run v1.2 ABT contextual enrichment (with morphology_corrected.tsv overlay) + recompile .lexicon DBs
python3 scripts/enrich_abhl_abgl_v1_2.py
```
