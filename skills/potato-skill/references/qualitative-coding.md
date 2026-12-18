# Qualitative coding

`designing-a-task.md` covers when to reach for `qda_mode` instead of a fixed
label set, and what the codebook, memos, cases and sessions are. This file
covers the tools for working through the coding once it has started: the coded
segments page, auto-coding, word counts, agreement per code, and moving a
project to and from NVivo, ATLAS.ti or MAXQDA. Most of them arrived in 2.16.2.

Everything here was run on 2.16.2 against a small study: four interview
excerpts from two participants, two coders, and this config.

```yaml
qda_mode:
  enabled: true
  codebook: {enabled: true, mode: open}
cases: {enabled: true, key: participant_id, auto_detect: true, attributes: [condition]}
search: {enabled: true, backend: fts5}
annotation_schemes:
- annotation_type: span
  name: codes
  description: Code a passage
  codebook: true
  labels: [Time, Cost, People]
- annotation_type: multiselect
  name: themes
  description: Themes
  codebook: true
  labels: [Leaving, Staying]
```

## A project has one codebook

Every scheme with `codebook: true` reads the same project codebook. With the
config above the boot log said `scheme 'codes' now sources 5 label(s) from the
project codebook`, and the same for `themes`: the span scheme offered Leaving
and Staying, and the multiselect offered Time, Cost and People. The agreement
table later listed `codes::Leaving` as a span code. If the researcher wants
passage codes and item-level themes kept apart, they are two vocabularies, and
two `codebook: true` schemes will not keep them apart.

`GET /qda/status` reports whether the mode is on and how it resolved. It
answered 200 for a signed-in coder and 401 with no session.

## Coded segments

`/codebook/segments` lists every passage coded with a code, across items, with
the words either side. `GET /api/codebook/segments` is the same list as JSON;
each segment has `kind`, `code`, `schema`, `name`, `coder`, `instance_id`,
`start`, `end`, `field`, `text`, `before`, `after`, `case_id`, `case_name` and
`span_id`.

A coder sees only their own segments. Signed in as `coder_a`, asking for
`coder=coder_b` returned 0 segments rather than an error. With the admin key in
`X-API-Key` the list held both coders' 6 segments. `attribute=condition&value=rural`
returned the 2 segments on items whose case had `condition: rural`, so a case
attribute filters items without being repeated on every excerpt. `facets=1`
adds the cases, attribute keys, schemes, colours and code ids the page uses to
build its filters.

## Code all matches

Auto-coding applies one code to every match of a phrase, or to every turn of
one speaker, as one run that can be undone.

- `GET /api/codebook/autocode/preview?kind=search&q=commut&code=codes::Time`
  returned matches on *commute*, *Commuting* and *commute?* across 3 items,
  each with the words around it, `already` (coded with this code) and
  `in_queue`. It writes nothing.
- `POST /api/codebook/autocode` with the same fields coded all 3 and returned a
  `run_id`. `GET /api/codebook/autocode/runs` lists the coder's runs.
- `POST /api/codebook/autocode/<run_id>/undo` from the other coder answered
  404, `No such run of yours`. From the coder who ran it, it removed the 3
  spans and left the span they had drawn by hand on the same item.
- `GET /api/codebook/speakers` read the transcript lines written `Name: words`
  and returned Interviewer with 4 turns and Ana and Bo with 2 each. A run with
  `kind=speaker&q=Bo` coded Bo's 2 items.

Matching reads `item_properties.text_key` only. Potato's docs give a cap of
2,000 matches per run and a 429 for a second run while one is saving; I did not
reach either.

Tell the researcher to read the preview before applying: every match becomes a
coding that counts in agreement and in the export, and a phrase like *commut*
also catches the interviewer's question.

## Words and keyword in context

`GET /api/codebook/words` counts words in the text the caller can read, or with
`code=` only inside the passages coded with that code. On the four excerpts the
top words were *commute*, *pay* and *manager*, two each. *The* and *and* were
dropped as stop words (`stopwords=0` keeps them), and *Interviewer*, which
opens every item, was not counted, because speaker names are skipped.
`GET /api/codebook/kwic?q=manager` returned the 2 lines containing it.
`/codebook/words` is the page over both.

## Agreement per code

The admin Codes tab scores agreement code by code. The numbers come from
`GET /admin/api/code_agreement?schema=codes`, and the unit for a span code is
the character, over every item at least two coders saved.

The two coders saved the same two items, 158 characters in all. For Time,
`coder_a` coded *commute was too long* (20 characters) and `coder_b` coded
*commute* (7). The endpoint returned overlap 0.35 (7 of 20), percent agreement
0.918 (the 13 disputed characters out of 158) and κ 0.485. A code nobody
applied came back with percent agreement 1.0 and κ `null`. Percent agreement
rewards the uncoded text, so report κ and overlap and leave it out.

`GET /admin/api/code_comparison?coder_a=…&coder_b=…` lists the items both
coders saved, the most different first: the item where `coder_a` coded 25
characters that `coder_b` did not came before the one with 13.

These numbers assume a shared codebook. Two coders who each built their own in
`open` mode need the codebooks reconciled first, as `designing-a-task.md` says.

## QDPX for NVivo, ATLAS.ti and MAXQDA

```bash
python -m potato.export -c config.yaml -f qdpx -o ./export/
python -m potato.export -c config.yaml -f quotation_report --option include_memos=true -o ./export/
python -m potato.importers --input export/project.qdpx --output-dir imported/ --keep-annotators
```

The `.qdpx` from the study held 5 codes, both coders as users, 8 codings, 1
note (a memo on an item), 2 cases and the `condition` variable. The quotation
report had 9 rows: the 8 codings and the memo.

Imported with `--keep-annotators`, it booted with `annotation_output/coder_a/`
and `coder_b/`, the same 8 codings split 5 and 3, the two cases, and the same κ
and overlap for every code as the original. The scheme came back as one span
scheme named `spans`, whatever it was called before, offering all five codes,
the `themes` codes included. Nobody in the study had ticked a whole-item theme,
so the import had no whole-item codings to place, and this run does not show
where they go. The importer reported 1 memo; I did not open it.

## Memos on codes

`POST /api/memos` with `instance_id` writes a memo on an item. With `code_id` it
writes a memo on a code, but the id is the codebook's id (listed under
`facets.code_ids`), not `codes::Time`: that answered 400, `No code with id
'codes::Time'`.

## Not verified

Listed from Potato's 2.16.2 release notes and `docs/advanced/qda.md`, not run
for this pack:

- AI code suggestions (`POST /api/codebook/suggest`), which need `ai_support`
  and a span scheme with `codebook: true`, and allow one request per coder
  every 5 seconds.
- Co-occurrence, including the overlapping-spans mode, and the crosstab on
  the Codes tab.
- Coding stripes, the **Show layers** toggle, and **Send back for rework** on
  the review board.
