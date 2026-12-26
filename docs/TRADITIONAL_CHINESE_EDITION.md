# AccordBible（同心聖經）Hebrew & Greek Lexicons — Traditional Chinese Editions (`ABHL-TC` & `ABGL-TC`)

**Deliverables (`lexicons/ABHL_ABGL/`):**
- `ABHL-TC.tsv` (`8,728` entries: `ABHL1`–`ABHL8728`)
- `ABGL-TC.tsv` (`15,122` entries: `ABGL1`–`ABGL15122`)
- `morphology_tc_corrected.tsv` (`24` verified OT+NT Traditional Chinese translation & tag-alignment corrections, `corrected_translation` in the last column)
- `morphologyLXX_tc_corrected.tsv` (`7` verified LXX Traditional Chinese translation corrections, `corrected_translation` in the last column)

**Compiled BibleMate Databases** (byte-identical in `lexicons/lexicons/` and `/home/eliran/biblemate/data/lexicons/`):
- `ABHL-TC.lexicon` (**`53.23 MB`**, `17,342` rows: `1` `info` + `8,728` `ABHL#` + `8,613` `eStrong`)
- `ABGL-TC.lexicon` (**`79.79 MB`**, `24,988` rows: `1` `info` + `15,122` `ABGL#` + `9,865` `eStrong`)

---

## Hybrid Methodology (Optimized for Maximum Scholarly Quality)

Rather than naive English-to-Chinese translation (which mismatches actual Chinese Bible renderings and drifts on terminology) or unconstrained regeneration (which risks losing v1.4 factual QA fixes), `ABHL-TC` and `ABGL-TC` use a **4-Phase Hybrid Architecture**:

### Phase 1 — Bidirectional Audit of Traditional Chinese Translation Corpora
Audited both Traditional Chinese word-level corpora strictly read-only:
- `/home/eliran/dev/LXX-Rahlfs-1935/29_Traditional_Chinese_Translation_HebrewOT_GreekNT_Gemini/outputs/morphology_tc.tsv` (`564,596` OT+NT rows), cross-checked against `tc_translation.tsv` (`37,312` verses) and `tagged_tc.tsv` (`<zh id="...">` word tags).
- `/home/eliran/biblemate/data/morphologyLXX.sqlite` (`486,707` populated `TranslationChinese` rows).

**ABT-TC Audit Rules Applied (Zero False Positives):**
- Preserved all **`13,839`** legitimate `…` discontinuous Chinese split frames (e.g., `在…中`, `把…安放`, `我們要…造`).
- Skipped all **`976`** punctuation-only cells (`、`, `，`, `；`).
- Respected locked ABT-TC theological & orthographic terms (`上主`/`神`/`他`, Eccl 1:2 `氣息`, `‧`).
- Verified `0` Latin/Hebrew/Greek/HTML tag bleed across all `1,051,303` TC rows.
- Audited `300` OT+NT and `189` LXX high-signal candidates (EN-hard cross-checks, overlong tag spans, Simplified-char checks, and hapax legomena) via `model="pro"` against `HALOT`/`BDBE`/`CHALOT`/`BDAG`/`LSJ`, then manually verified all **`31`** flagged errors:
  - **`morphology_tc_corrected.tsv` (`24` verified OT+NT fixes)**: overlong tag-alignment spans (e.g., `wh68944`, `wh68697`, `wh11903`), split compounds (`wh39467` `亮` → `響亮`), tag swaps (`wh19223` `בָּכוּת` `橡樹` → `哀哭`, `wh16232` `פְּצָלֹות` `露出` → `條紋`), incomplete split frames (`wh278983` `使` → `使…戰慄`, `w5469` `要叫` → `要叫…作對`), and botanical/lexical refinements (`w13892` `κύμινον` `茴香` → `孜然`, `w14921` `οἰκετεία` `家裡的人` → `家裡的僕役`).
  - **`morphologyLXX_tc_corrected.tsv` (`7` verified LXX fixes)**: MT-bleed and sense/voice fixes (`445816` `ἄκαυστον` `無人點燃的` → `無法撲滅的`, `428835` `περικάθαρμα` `渣滓` → `贖價`, `4126` `κάρφος` `折下來的` → `小枝`, `45876` `φερνιεῖ` `他必須 娶` → `他必須付聘金`, `372529` `γεραιρομένους` `尊崇` → `受到禮遇`).

### Phase 2 — 100% Deterministic Traditional Chinese Structural Skeleton
Built by `scripts/build_abhl_abgl_tc.py`:
- **Bilingual Scholarly Hebrew/Aramaic Stem Labels**: `Qal（基本幹）`, `Niphal（被動／反身幹）`, `Piel（加強幹）`, `Pual（加強被動幹）`, `Hiphil（使役幹）`, `Hophal（使役被動幹）`, `Hithpael（反身幹）`, `Polel（重疊加強幹）`, `Peal（亞蘭文基本幹）`, etc.
- **Standardized Academic TC Greek Paradigms**: Every Greek tense, voice, mood, case, and number mapped deterministically (`不定過去式主動分詞`, `現在式關身／被動異態`, `主格單數`, etc.) with `0` untranslated English labels.
- **True TC Contextual Renderings (`同心聖經語境譯法`)**: Computed directly from `morphology_tc.tsv` + `morphologyLXX.sqlite` overlaid in memory with `morphology_tc_corrected.tsv` & `morphologyLXX_tc_corrected.tsv` (`8,707` `ABHL-TC` + `5,386` NT + `13,728` LXX entries), with clickable TC verse links (`<ref onclick="bcv(1,1,1)">創 1:1</ref>`).
- **Clean 3-Scope `ABGL-TC` Architecture**: Preserves the chronological v1.3 structure (`新約與七十士譯本` → `七十士譯本語境` → `新約語境` → `七十士譯本 → 新約語義橋接`; `僅見於七十士譯本`; `僅見於新約`), TC `專有名詞考證檔案`, and TC `考證附註`.

### Phase 3 — Anchored Academic Traditional Chinese Prose (`23,850 / 23,850`)
- Authored natural Taiwan/Hong Kong academic Traditional Chinese `核心詞義` & `詞義分析` anchored to both our **v1.4 QA-verified English entries** and each lemma's **actual `ABT-TC` / 同心聖經七十士譯本 Chinese renderings** (`0` failed batches):
  - **Top 450 core lemmas** (`150` OT + `150` NT + `150` LXX-only) + **`63` curated theological notes**: `model="pro"`.
  - **Remaining `23,400` entries** (`8,578` `ABHL-TC` + `14,822` `ABGL-TC`): `model="flash"`.

### Phase 4 — Final Verification & Regeneration
- Verified **`8,728` `ABHL-TC`** + **`15,122` `ABGL-TC`** entries: `0` Simplified Chinese errors, `0` untranslated `<li>` or `<p>` labels, `0` HTML/quote defects, and SHA-256 byte-identity across `lexicons/lexicons/` and `/home/eliran/biblemate/data/lexicons/`.

```bash
# 1. Regenerate verified TC translation audit TSVs
python3 scripts/build_tc_corrected_tsvs.py

# 2. Rebuild ABHL-TC.tsv, ABGL-TC.tsv and compile ABHL-TC.lexicon & ABGL-TC.lexicon
python3 scripts/build_abhl_abgl_tc.py
```
