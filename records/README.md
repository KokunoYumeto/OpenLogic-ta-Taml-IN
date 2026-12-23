# Records of the full reading

Every file of this edition (777 files) was read against Richard Zach's English (the master branch of OpenLogicProject/OpenLogic, e96cf52b), sentence by sentence and formula by formula, by Claude Opus 5.5 (Anthropic) at effort xhigh, from 2026-12-22 16:35 to 2026-12-22 21:17 UTC. The changes are in commit [`b5438a77`](https://github.com/KokunoYumeto/OpenLogic-ta-Taml-IN/commit/b5438a77032428c1ebad129da2c5321f350cc444) and later commits that name this reading. A row whose reason names another model was written by that model.

- `full_reading_changes.tsv`: one row for each change: the file, the line, the kind of change, the text before and after, and the reason, which quotes his English at that place. The kinds:
  - `less` (183): words of his that had been dropped, put back;
  - `more` (44): words he does not have, taken out;
  - `meaning` (248): the meaning corrected;
  - `grammar` (51): the grammar corrected;
  - `term` (1,916): a term of the edition's glossary corrected;
  - `ours` (7): a correction of ours that his master does not have, taken out (it stays in our separate list of proposed corrections).
- `full_reading_ledger.tsv`: one row for each file read: its paragraphs, its changes and the places where his own text has a slip. A later row for the same file counts it again after a later change.

Where his own text has a slip (172 places), the edition keeps his reading. These places are reported to him separately and are not listed here.

## Term pass

After the full reading, each point of the edition's term list (one sense of his English written in more than one way) was decided by Claude Opus 5.5 (Anthropic) at effort xhigh on 23 December 2026: one form for each sense, read at every place against his English, with the source the form is taken from. The changes are in the commit that adds these files.

- `term_pass_decisions.tsv`: one row for each decision (17 rows; a point with several senses has a row for each): the sense of his English, the forms the edition had, the decision, the reason, the source and the places changed.
- `term_pass_changes.tsv`: one row for each change (1,376 rows, in 238 files): the file, the line, the kind, the text before and after, and the reason, which quotes his English at that place. The kinds:
  - `term` (852): a term set to the form decided for its sense;
  - `grammar` (92): the grammar around a changed term corrected;
  - `source` (432): the source column of TERMS.tsv filled in.
- 1 of the rows (photo credits, guide pages, keywords of the PDFs, and places the pass had not reached) were written by Claude Opus 5.5 at effort max, which gave those places the forms decided in the pass; their reasons say so.
- `TERMS.tsv` (in the top folder) has a column `source`: for each row the work its form is taken from, or `ours` where no source was found.
