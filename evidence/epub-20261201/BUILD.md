# Tamil rebuild record

Model: GPT-6 Astra Pro (OpenAI). Mode: ChatGPT Pro. Reasoning effort is not exposed by the runtime.

## Inputs, outputs and source preservation

This build starts with the attached 30 November 2026 Tamil tree, copied into isolated working trees before changes. The translated units, their configuration, both authoritative masters, and the supplied AUX/BBL files remain unchanged. `records/SOURCE_INPUTS.json` identifies the fixed inputs by size and SHA-256; the final verification rechecks both build trees against those records and the attachment. Generated overlays are separate from `translation/`.

The requested readers are `openlogic-ta-Taml-IN-complete-main.epub` (695 units), `openlogic-ta-Taml-IN-complete-companion.epub` (27 units), and `openlogic-ta-Taml-IN-complete-722.epub` (main followed by a named appendix, all 722 units). Each has an edition audit and an EPUBCheck 5.3.0 JSON report. Exact final hashes and measured counts are recorded in `records/FINAL_VERIFICATION.json` and `records/REPRODUCIBILITY.json` for the completed final builds. Diagnostic candidates and superseded checks are distinguished in `records/STATUS.md` and the event record.

`TOOL_CHANGES.patch` contains all modifications to the supplied packager, reader configuration and combined assembler, plus every added script/configuration under `epub-build/`. The supplied auditor is unchanged. `records/PATCH_APPLY_VERIFICATION.json` records applying the patch to clean copies of the supplied tools and comparing every resulting file byte-for-byte with the delivered tools. No unchanged source tree or regenerated comparison PDF is included in this deliverable.

## Environment and reproducible commands

The common `../records/ENVIRONMENT.md` and `bootstrap_environment.py` document the private Linux tool overlay, download addresses, archive hashes, package precedence and baseline prerequisites. The bootstrap is exercised in a fresh directory and invokes this edition's physical-font mapping helper. It does not require system-wide package installation. Keep the release's `records/` and edition directories together.

| Component | Version used |
|---|---|
| Python |3.12.14 |
| html5lib / lxml / pypdf |1.1 /6.1.1 /6.21.4 |
| make4ht |v0.4e |
| DVI engine |LuaTeX 1.18.0, TeX Live 2025/dev/Debian |
| Native PDF engine |LuaHBTeX 1.18.0 |
| dvisvgm |3.4.4 |
| Poppler pdftotext |25.03.0 |
| Java |OpenJDK 21.0.13.1 |
| EPUBCheck |5.3.0 |

The exact executable output and environment variables are retained in `records/ENVIRONMENT.json`. Common `../records/HOST_FONT_LOCK.json` identifies the seven actual Noto/DejaVu PDF faces by exact file hash, and `HOST_FONT_CHECK.json` records the successful prerequisite check; the common environment guide gives the verified package recipe without inventing a host package-manager version. The Noto Sans Tamil, DejaVu Serif and DejaVu Sans Mono fonts substitute for unavailable Windows fonts only in generated build inputs. Original Computer Modern/newtx/St Mary mathematical font mappings and outlines are installed. The newtx physical Unicode-map repair is described below and recorded by source/derived hash.

From the release directory, after extracting the attachment elsewhere:

```bash
python3.12 records/bootstrap_environment.py \
  --prefix /absolute/path/olp-tools \
  --cache /absolute/path/olp-download-cache \
  --python-mode venv
. /absolute/path/olp-tools/env.sh

cp -a /absolute/path/attachments/ta/tree /absolute/path/ta-build
patch -p1 -d /absolute/path/ta-build < ta/TOOL_CHANGES.patch

python /absolute/path/ta-build/epub-build/rebuild_all.py \
  --tree /absolute/path/ta-build \
  --output /absolute/path/ta-output \
  --epubcheck-jar /absolute/path/olp-tools/epubcheck-5.3.0/epubcheck.jar \
  --repeat 2
```

The bootstrap's emitted environment identifies its actual EPUBCheck location; use that installed jar if its directory differs. The rebuild wrapper runs full clean main and companion conversions, regenerates the missing PDF comparison inputs, packages and audits each reader, assembles/audits the combined reader, then repeats the complete process and compares EPUB bytes. It retains commands, consoles and timing receipts. Each individual conversion is equivalent to:

```bash
python epub-build/build_epub_html.py --repo TREE --slug complete-main --records STATE
python epub-build/build_epub_html.py --repo TREE --slug complete-main --records STATE --reuse --pdf
python TREE/epub/package_epub.py complete-main --repo TREE --state STATE
python TREE/epub/audit_epub.py complete-main --repo TREE --state STATE --epubcheck-jar JAR
```

Repeat those commands with `complete-companion`, then use `TREE/build/assemble-complete-722-epub.py --repo TREE --state STATE` and the auditor's `complete-722` slug. The combined comparison PDF is a concatenation of the two regenerated component PDFs; the wrapper performs that step automatically.

For the additional delivered source-to-reader checks:

```bash
python epub-build/check_changed_passages.py --repo TREE \
  --patch ATTACHMENTS/ta/UNIT_CHANGES_20261130.patch --records STATE
python epub-build/check_cross_volume.py --repo TREE --records STATE
python epub-build/verify_delivery.py --repo FIRST_TREE --repeat-repo SECOND_TREE \
  --original ATTACHMENTS/ta/tree --records STATE
```

`verify_delivery.py` expects the second build's audit receipts under `STATE/second/`. `run_validation_stages.py` packages/audits already completed conversions and records each stage's start, finish, elapsed seconds, exit code and full command in `STAGE_TIMINGS.jsonl`.

Every conversion uses `SOURCE_DATE_EPOCH=1795996800` (2026-11-30T00:00:00Z), `FORCE_SOURCE_DATE=1`, and `TZ=UTC`. EPUB modified metadata uses that November date. The supplied packager's fixed ZIP timestamp remains 2026-09-10T00:00:00; this is an existing reproducibility setting, not the edition's stated update date. SVG resource declarations are normalized deterministically as described below. Audit/console timestamps describe actual execution and are not claimed to be reproducible artifacts.

## What the port preserves and repairs

The supplied PowerShell driver uses Windows kernel32 process-job supervision. `build_epub_html.py` ports that orchestration to Python subprocesses on Linux. It preserves the source-script bracing projection (65 unbraced macro scripts), the extra frame-completeness brace, the two proof-rule alignment projections, MathML generation, authoritative current bibliography input, and controlled per-asset collection. It adds complete converter-console capture and rejects final-pass missing-character, undefined-token and unresolved-reference diagnostics.

The supplied failed Windows log ends with a successfully written DVI and contains no fatal TeX line. Its `.lg` has no converter image requests, and the original converter console was not retained. That evidence locates the historical failure between TeX and conversion but cannot establish a more specific fatal cause. This report does not invent one. The current run's actual environment and converter failures are recorded separately and fixed.

All source transformations occur in `epub/work/SLUG/adapter-translation/` and a generated master. The new `maxwidth` environment is unwrapped without changing its contents. The proof-rule alignment keeps both rules and their current source order. PDF ActualText wrappers are omitted from native MathML conversion. Each source unit receives an invisible stable `unit-OLP-NNNN` XHTML anchor and a `TA-UNIT` execution-log marker. Master import order is preserved, including the nonnumeric proof-theory order and nested rule-table units.

Noto Sans Tamil lacks Latin glyphs used in the original front matter. A DejaVu Serif LuaTeX fallback supplies those glyphs. This resolved actual diagnostic PDF missing-character warnings. Font substitutions never rewrite the fixed translated units.

### Token and mathematical-symbol correctness

TeX4ht makes the caret active, which breaks the original xparse `t^` shorthand. The old pass produced 168 main and 7 companion `Token ^ undefined` warnings. The overlay expands 179 exact occurrences in 100 files to the tokenizer's original four macro branches: `!!^{key}`/plural to `printtoken{S/P}`, and `!!^a{key}`/plural to `Article` plus `printtoken{s/p}`. Tamil localization definitions remain unchanged. Final conversions are rejected if those warnings remain.

The newtx virtual `ntxsyc` font delegates its slots to physical `txsyc`, but the installed TeX4ht distribution lacked the physical Unicode map. The converter emitted 27 invalid UTF-8 bytes at square/right-arrow operators. `install_font_unicode_maps.py` derives `txsyc.htf` from the correct installed `ntxsyc.htf`, changing only font identifiers. The bold virtual font's 91 defined slots likewise delegate identically to `txbsyc`; its incorrect legacy map is replaced with the same semantic entries. Original and derived hashes are retained in `physical-font-map-repair.json`. The final reader check counts all 27 square/right-arrow operators.

The first diagnostic DVI was recovered by rerunning `tex4ht -cmozhtf -utf8 complete-main.dvi` with the repaired map; DVI and IDV hashes were unchanged. `t4ht complete-main -p` was then required to finalize CSS. The restored 16696-byte CSS exactly matched the independent full conversion. The final visual builds start with the repaired environment from the beginning.

The OLP-0216 power tower exposes missing mathdots support: TeX4ht emits three baseline dots and crossed `mrow`/`msup` closures. A bounded preparse repair must match exactly once, reconstructs the original four nested superscripts, and emits U+22F0 diagonal ellipsis. Strict XML and the entire mathematical token stream are checked. The two malformed tableau alternative strings are identified by their distinctive invalid entity and six/eight-step source shape, so changed DVI page numbers do not break the repair; their SVG images are retained.

The legacy St Mary glyph recovery previously pinned 954 image requests and IDV page 1336. `recover_stmary_glyph.py` instead locates the unique actual `stmary10-2d.png` request and renders that IDV page to SVG. It accepts a converter error only when that is the sole missing requested asset. Both occurrences retain the exact relation glyph, and its alternative identifies left-right arrow equality. Earlier diagnostic runs had 955 requests and page 1332; final receipts record the new actual values after proof capture is corrected.

### Proof diagrams and visible images

Visual QA found an inherited defect: the September references contain 238 main and 66 companion SVGs wider than 1000 pt. A picture opened only at `DisplayProof` captures premises already boxed under TeX4ht's MathML hooks. The tested `proof_picture_hooks.tex` starts the picture before `Axiom`/`AxiomC` or a preceding premise label, preserves text and mathematical mode, closes at `DisplayProof`, and handles `AXC`/`DP` aliases. A two-premise smoke test changed from 2017.53 pt to 199.44 pt, with the same geometry in text and display mode. The hook counts captures and rejects an unclosed picture.

A Tamil generic alternative inside `Picture*` itself passed through a legacy math font and caused missing-character diagnostics. Those characters all belonged to that new generic alternative. The TeX-stage alternative is now ASCII; the XHTML projection localizes it to Tamil. The failed logs are retained, and the strict glyph gate was not relaxed.

Valid MathML `mglyph` images can be blank in Chromium 156. `visible_math_images.py` projects only image-bearing mathematical layouts to XHTML SVG images and tables. Image-free mathematical subtrees stay native MathML; inherited mathematical styling, source table rows/cells, borders, alignment and image order are retained. Exact body-token equality and SVG-reference-order equality are checked before/after projection. The two St Mary operators remain their exact SVGs between native MathML fragments. Tamil-specific CSS prevents the general HTML-table grid from being added to projected mathematical layouts. No `mglyph` is permitted to remain.

Independent dvisvgm processes can order unpainted SVG resource declarations differently. Diagnostic comparison found 506 main and 64 companion differences of that kind. The packager sorts uniquely identified path/use/clipPath declarations inside `defs`, checks equality of their complete canonical subtree multisets, and does not reorder any painted content. All 955 main and 88 companion diagnostic SVGs then matched; final runs repeat this check on their new asset sets.

### Source spacing and final layout review

`repair_spacing.py` follows exact source units, TeX4ht line comments, explicit nested imports, footnotes and labelled edition notes. It restores 243 genuine main-volume TeX spaces and 19 separately classified, source-written separators after native mathematical rule-name macros; the companion has 10 restored spaces. Seventeen intentional suffix attachments remain attached. Every candidate is resolved, and all non-whitespace tokens are unchanged. The native-macro cases are reader word separation, not a claim that a control-word terminator was TeX glue. The complete receipts accompany each package record.

`source_layout_repairs.py` handles two source-attested layouts identified in browser review. The OLP-0017 graph intertext now uses flowing XHTML for the exact Tamil prose while retaining its two original native MathML formula subtrees. A check at an 800-pixel viewport confirms wrapping with no cell overflow. In OLP-0216 the diagonal ellipsis and four nested powers were already present; the text label now has the source's space between y and 2, upright ’s, and the explicit one-ex raise for the brace and label. All 27 square/right-arrow tokens have their source relation class. Every repair checks the source hash/shape and preserves non-whitespace tokens and SVG reference order.

All referenced SVGs are loaded from the actual EPUBs in Chromium 156.0.8078.79, with positive intrinsic and rendered dimensions. Two-times-resolution screenshots cover proof diagrams, mixed mathematical tables, the power tower, the St Mary operator and credits. The caption is also inspected at an 800-pixel viewport. These checks are recorded in `records/visual-qa/`; they demonstrate the tested browser's behavior, not universal support in every EPUB app. The widest proof's SVG painted bounds fit its viewBox within 0.00001 point. The separate magnified tower specimen shows the small diagonal ellipsis and the complete raised label; tight element screenshots can crop drawing that extends beyond the element's layout box.

Exact main count reconciliation is in `records/DIAGRAM_COUNT_RECONCILIATION.json`. The earlier 955 SVG assets included 160 unreferenced converter fragments. Both versions have 795 unique referenced SVGs and 796 instances, aligned in identical source-unit/document order. The earlier 513 XHTML images and 283 MathML image glyphs become 796 visible XHTML images. Native MathML changes as follows: 37,284 − 226 image-layout roots + 30 preserved image-free runs + 1 graph-caption split = 37,089. The final companion has 1,291 normalized roots before five image-layout roots are projected, leaving 1,286. Its 82 diagrams remain referenced.

The proof hook reports 670 main and 82 companion picture-start executions, with all captures closed. Its global counter includes evaluations in temporary boxes, so it is not asserted to count unique source proofs. The main has 662 directly referenced generic proof-tree images in both diagnostic and final artifacts; the companion has 82. The per-unit image-instance comparison provides the stronger completeness evidence.

To repeat the browser check with the common environment's browser executable:

```bash
python epub-build/visual_check.py --epub READER.epub \
  --output VISUAL_RECORDS --work TEMP_EXTRACTED_EPUB \
  --browser /absolute/path/to/chromium-headless-shell
```

### References, front matter and EPUB structure

The November companion requires 24 imported ordinary labels and 24 cleveref records, including five additions to the old 19-label set. The current companion uses 27 occurrences of 23 labels; the retained `fol:seq:ptn:prop:incons` import is unused. All 24 numbers are compared with the current main AUX and their main-body targets are verified.

A raw PDF AUX first field makes TeX4ht cleveref print a number twice. The HTML branch now imports that same number through native `rEfLiNK`, retaining the exact original fields for native PDF generation. Each resulting link carries its source key; the packager binds make4ht's colon/underscore aliases without guessing or accepting collisions. Every visible number must appear exactly once.

No November publication PDF URL is established in the attachment. The original hardcoded v1.0.0 companion PDF is stale. Standalone readers therefore link to internal scope notes that clearly name the supplied current companion/main EPUB. The combined reader rewrites exact source keys to actual main-body anchors and its main-to-companion link to the named appendix. The companion's accurate current sentence about main-volume locations is preserved in the combined reader, avoiding an unnecessary wording change and preserving PDF-vocabulary parity.

Current TeX4ht duplicates bibliography anchors in an empty definition term and its immediately following definition. Only that exact sibling structure is accepted as one logical entry; the first target is retained and the duplicate receives a unique ID. The existing bounded guards for other linked duplicate IDs remain. Image-only semantic wrappers are normalized before visible-image projection. No validator is weakened to admit unresolved links or malformed MathML.

The original Tamil November update note is retained in the title and OPF description, including GPT-6.0 Astra/OpenAI/ChatGPT Pro and Claude Opus 5.5/Anthropic/effort max. Existing translation-model and effort disclosures, Open Logic Project attribution and CC BY 4.0 remain. This rebuild adds GPT-6 Astra Pro/OpenAI/ChatGPT Pro and states that this runtime does not expose its reasoning effort.

## Check evidence and scope

`CHECKS.tsv` supplies a separate row for each of eight requirements and each reader. `CHANGED_PASSAGES.tsv` has 426 changed-unit rows; detailed source hunk positions, hashes, selected prose witnesses and reader locations are in `changed-passage-details.json`. Exact patch-after context is checked against the untouched source. Novel selected Tamil prose runs are sought within their source unit, explicit nested-subfile continuations and linked footnotes. Obsolete runs are tested only where they no longer occur in the current selected source. One phrase belongs to the inactive `prvBox` branch and is explicitly recorded as unselected; two old fragments remain valid wording across the current FOL conditional. This avoids both global-word-presence claims and false absence claims. Mathematical and format changes are bound to the executed current source and conversion, with targeted formula/diagram checks recorded separately.

The audit's distinct Tamil vocabulary comparison is a useful additional check, not proof of every occurrence. It missed the earlier token and duplicated-reference defects, which this run's targeted checks caught. `CHECK_EVENTS.tsv` records those diagnostic assumptions as refuted and links them to the refined checks. No independent human translation review or accessibility certification is claimed. `TEXT_FINDINGS.tsv` is empty apart from its header unless a new translation issue is identified; build defects are documented here and in `OPEN_DECISIONS.md` instead of being presented as translation corrections.

The attachment omits PDF files required by the original auditor. Temporary current-source PDFs were regenerated with three native LuaLaTeX passes and the current supplied bibliography: 1172 main pages and 55 companion pages, 1227 combined. Their hashes are recorded in `REGENERATED_PDF_REFERENCES.json`. They are comparison inputs, not asserted copies of the published PDFs, and are excluded from the returned source-free package.

## Timings and current run history

The first corrected diagnostic main conversion took 761.44 seconds, followed by bounded glyph/font/CSS recovery. An independent full conversion took 787.95 seconds. The source-keyed companion conversions took 186.25 and 186.53 seconds. Main packaging took about 64 seconds and its full audit about 61 seconds; companion packaging about 1 second and audit about 5–6 seconds; combined assembly about 17 seconds and audit about 60 seconds. Exact measured commands and attempts are retained in conversion JSON and `STAGE_TIMINGS.jsonl`.

Visual QA required another pair of full conversions after early proof capture and visible SVG projection. Their consoles and actual timings are retained under `visual-first/` and `visual-second/`. Final result hashes, precise counts and browser checks are recorded below. The final status, hashes and check rows bind only the completed visually corrected files.

## Final results

All 24 reader/check rows are PASS. All 426 changed-unit rows pass; the checks identify 2,113 selected new Tamil prose witnesses and 830 obsolete witnesses whose absence is tested. All 736 fixed input files match the attachment in both build trees. Every edition audit and EPUBCheck report passes with zero messages in both complete builds.

| Reader | Units | Native MathML roots | SVG assets / references | Bytes |
|---|---:|---:|---:|---:|
| complete-main | 695 | 37,089 | 795 / 796 | 5,548,760 |
| complete-companion | 27 | 1,286 | 82 / 82 | 336,052 |
| complete-722 | 722 | 38,375 | 877 / 878 | 5,889,708 |

Both complete builds have these SHA-256 values:

- `complete-main`: `095d3c542b5ddd161242e6d7d6ee5ec516fdac8b2d8bd308831452493e513de2`
- `complete-companion`: `d225a6c62b223e49b8bb668c970e54fef7b119cd5af7783c8db25d66b31eadbf`
- `complete-722`: `305f9645aa9a690119a2d31cba3d846c356bf9b5ab54b0568f76fde37582f997`

The final fresh main conversions took 766.68 and 768.49 seconds; companion conversions took 205.69 and 203.35 seconds. The final packaging/audit stages took about 76/65 seconds for main, 4/7 seconds for companion and 19/58 seconds for combined; both exact command timelines remain in the stage JSONL records. The late source-layout corrections repeat packaging and all audits on both independently converted trees, without changing source input or relying on one build as the other. The 462-row event record separates targeted checks, source/computational evidence and refuted diagnostic assumptions.
