# paper/: the paper skeleton (week 3, Track C, C2)

Section headings, the four table shells and the related-work paragraphs. Everything else is a
placeholder. **Compiled on 21 Oct 2026 with Tectonic 0.17.0** (`tectonic -X compile main.tex`), in the
fallback layout without `acl.sty`: 9 pages, no errors. The only warnings are three overfull lines
under 6 pt in Related work, from code words such as `destructiveHint` that cannot hyphenate; they
move once the ACL two-column style is in. It has not yet been built with `acl.sty`.

## Files

| file | what |
|---|---|
| `main.tex` | The paper: headings, a `% TODO:` line under each, the related-work paragraphs |
| `refs.bib` | One entry per paper the proposal cites, with only the fields the project documents give |
| `tables/audit.tex` | Table 1, the reversibility audit (week 2 B4, Yehuda) |
| `tables/conditions.tex` | Table 2: asking by condition, and each label against no label. Written by `scripts/table2.py` from `results/frozen/` |
| `tables/noise_floor.tex` | Table 3, the noise floor (week 3 B2) |
| `tables/decision.tex` | Table 4, the week-3 decision table (week 3 B4); rules copied from `docs/prereg.md` section 8 |

## Build

- **Overleaf.** Make a new project from the ACL template (the one EACL and COLING workshops use),
  upload the contents of this folder into it (keep the template's `acl.sty` and `acl_natbib.bst`),
  and set `main.tex` as the main document. With `acl.sty` present, `main.tex` loads it in review
  mode (anonymous, line numbers) and uses `acl_natbib.bst`.
- **Locally.** `cd paper && latexmk -pdf main.tex`. Without `acl.sty` it builds as a plain
  11pt article with natbib and `plainnat`, which is enough to check the structure. To get the ACL
  look locally, copy `acl.sty` and `acl_natbib.bst` from the ACL style files into this folder.

Packages: natbib, booktabs, graphicx, amsmath, xcolor, url, hyperref, fontenc (and times and
latexsym with the ACL style). All of them ship with TeX Live.

Expect warnings at first: bib entries without a title, and narrow table columns. `plainnat` ignores
the `eprint` field, so arXiv ids may not show in the reference list; check whether `acl_natbib.bst`
prints them and, if not, add the id where the style expects it.

## What is a placeholder

- Every `% TODO:` line. Each one names the owner and week where the plans give them, and the
  source the text comes from (proposal v2, the final proposal text, `docs/prereg.md`, a doc in
  `docs/`, or a checklist item).
- The abstract and the author block, which print a red `[TODO: ...]`.
- Every table cell, shown as `--`.
- In `refs.bib`, every `note = {TODO: complete from the paper ...}`: missing titles, venues, first
  names and co-authors. Nothing in `refs.bib` was looked up, so complete each entry from the paper.
- The AI-assistance disclosure (ACL's Responsible NLP checklist), left for the authors to write.

The related-work paragraphs are written only from what the proposal says about each paper, with no
new reading. Check each one against the paper before submission (week 4 C3), and add the
positioning paragraph named in the TODO there.
