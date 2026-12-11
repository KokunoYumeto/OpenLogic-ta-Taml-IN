# Open Logic — தமிழ்

## தொகுத்தலும் திருத்தமும்

இந்தக் களஞ்சியத்தை OpenLogic இல் locale/ta எனக் குளோன் செய்யுங்கள். கீழுள்ள கட்டளைகள் முழு உரை, பிழைத்திருத்தப் பதிப்பு, ஓர் அத்தியாயம் ஆகியவற்றைத் தொகுக்கின்றன. content/ கோப்புகளின் திருத்தங்களுக்குப் புல் கோரிக்கை அனுப்புங்கள். கலைச்சொற்களுக்காக TERMS.tsv ஐப் பாருங்கள்; “X என்ற சொல்லை Y என மொழிபெயர்க்க வேண்டும்” என்றும் பரிந்துரைக்கலாம்.

```sh
latexmk open-logic-complete
latexmk open-logic-debug
cd content/sets-functions-relations/sets
latexmk -xelatex sets
latexmk -xelatex basics
```


# Open Logic — Tamil

Clone upstream OpenLogic, then clone this repository as `OpenLogic/locale/ta`. Start the following commands in `locale/ta`. The root `latexmkrc` selects xelatex; a command started in a content subdirectory names its engine explicitly. Install TeX Live with the packages and fonts in BUILD.md.

```sh
latexmk open-logic-complete
latexmk open-logic-debug
cd content/sets-functions-relations/sets
latexmk -xelatex sets
latexmk -xelatex basics
```

Use the corresponding filename for any part, chapter, or standalone section. The files in `include/` are templates loaded by content files.

Send a pull request changing a file under `content/`. For a terminology correction, consult `TERMS.tsv`, identify the token and its `set_in` location, and open an issue saying “term X should be translated as Y”. `STATUS.tsv` records the historical `2e19d095` baseline hashes; the current `content/` tree follows accepted upstream English commit `a699128f` (with unaccepted proposals returned to `a699128f` in `v2.0.1-olp-a699128f`).

The original credits and licenses remain in this repository. AI-translated by GPT-5.6 Sol and GPT-6 Sol (OpenAI Codex), at reasoning effort ultra (GPT-5.6 Sol: the first 570 units; GPT-6 Sol: the remaining 152 units, the later corrections and the compilation); earlier sync, EPUB build, and layout migration by GPT-6 Astra (ChatGPT Pro mode); Open Logic `a699128f` restoration, typography/shaping repairs, visual verification, and packaging by Gemini 4 Neon (Google) at extra high effort; coordination and review by Claude Opus 5.5 (Anthropic) at effort max. No independent human or native-speaker review is claimed.

## Provenance and earlier instructions

The supplied release instructions and credits are preserved byte for byte:

- [README.en.md](edition/README.en.original.md)
- [README.md](edition/README.original.md)

The commands above use the current common layout. Historical release and packaging commands remain in those linked originals.

[Contribution guide](CONTRIBUTING.md) · [Terminology](TERMS.tsv) · [Source status](STATUS.tsv) · [Exact migration record](README_MIGRATION.json)

[Published editions](EDITIONS.tsv)

[LICENSE.md](LICENSE.md)

[Earlier migrated README, preserved exactly](edition/README.before-instruction-migration.md)

This documentation was finalized by GPT-6 Astra (ChatGPT Pro mode) and updated for `v2.0.1-olp-a699128f` by Gemini 4 Neon (Google) at extra high effort with Claude Opus 5.5 (Anthropic) at effort max. AI-translated / AI-produced; no independent human or native-speaker review is claimed. New documentation: CC BY 4.0.


## வெளியீட்டுக் கோப்புகள் / Output filenames (26.12)

- `open-logic-complete-ta.pdf`
- `open-logic-debug-ta.pdf`

The source filenames stay unchanged. `latexmk` writes `<source>-ta.pdf`, including commands run in `content/`. The matching auxiliary files use the same suffix. Each driver supplies its original basename as `\oljobname`, so the complete-text tags are loaded.
