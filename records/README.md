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

## Case endings

In the text the terms are tokens (`!!{formula}` and so on), which print the word that the configuration sets. Where Tamil adds a case ending to such a word, the translation had put the ending after the token as a separate word, so that the books printed, for example, வாய்பாடுகள் இன் where Tamil writes வாய்பாடுகளின். On 23 December 2026 these endings were joined to their words. Each such place now prints a case form of the token, for example `\printtoken{p-gen}{formula}`, defined in `open-logic-config.sty`, and in the configuration of each textbook that sets the term itself, by the rules of Tamil sandhi: the oblique stem before a vowel ending (வாய்பாட்டின், வாக்கியத்தை), a glide after i and ai (மாறியின், பொய்மையை), the dative in -க்கு after i (மாறிக்கு) and in -த்திற்கு after -ம் (வாக்கியத்திற்கு), as in the forms the translation already had, and the doubled consonant after the accusative, the dative and -ஆக where the next word begins with a hard consonant. Of the 70 case forms that the translation had defined itself, the rules give 65; three differ in the dative after -ம், where the translation's form in -த்திற்கு is now used everywhere, and two ended in the first consonant of the word that had followed them (மாறிகளுக்குப், செயலிகளுக்குச்) and now end without it, because the places that use them are followed by other words. A program listed the places: 1,845 in 348 files. The abbreviation க.வ.எ. keeps its ending apart. Made by Claude Opus 5.5 (Anthropic) at effort max.

- `case_endings_changes.tsv`: one row for each place (1,845 rows), and two for those two forms in `open-logic-config.sty`: the file, the line, and the text before and after.

## Case forms, second part

About 100 places had a case ending on the direct form of a term (வாய்பாடுவின், or வாய்பாடு with வின் on the next line). They were corrected on 24 December 2026 by Claude Opus 5.6 (Anthropic) at effort max, with the forms the configuration has (`!!{formula}[gen]`) or the word written out; three forms were added to `open-logic-config.sty`. Five headings, and fifteen sentences that had the noun twice beside a reference, were corrected as well.

A second look on the same day gave 308 more places. In 67 an ending that stood as a word of its own behind a token is joined to it, as in the rest of the text (வாக்கியமானது, வாய்பாட்டை); the form `[subj]` for -ஆனது is new in `open-logic-config.sty`. In 89 places the consonant at the beginning of a word is now doubled after an accusative, a dative and similar forms (எந்தக் கட்டமைப்பு), 75 of them beside a token. In 152 places ஒரு and ஓர் now fit the first letter of the next word.

- `case_forms_changes.tsv`: one row for each place (437 rows): the file, the line, and the text before and after, with one word on each side.
