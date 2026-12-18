# Zotero test-instance sitting

- server id: `Tdoqsn2J4q4h`  (production: `6LpvURP2E933`)
- baseline Last-Modified-Version: 1707
- authorize: key returned, remember=True
- GUI edit on `ALKT2NF7`: version 0 -> 1708 (confirms §9)

## Stage 4, corrected target (measured out of band)

The wizard's stage 4 probes `IHSW69JM`, which is listed in the fulltext map but
returns 404 on the test instance — its verdict is void. The real measurement
used `568BWIT7` ("Preprint PDF", under OpenPrompt / ding.etal2021a):

- reindex confirmed to have run: `.zotero-ft-cache` rewritten 2026-09-07 12:14:50
  (the PDF itself unchanged since 2026-06-06)
- fulltext version: 0 -> 0
- content sha256: 5ceffc23d17dc9b4 -> 5ceffc23d17dc9b4 (33,822 bytes, unchanged)
- item version: 0 -> 0, indexedPages 9/9

Conclusion: a re-index that provably occurred moved no version the API exposes.
Section 2.6 confirmed by observation, not only by the all-zeros fulltextItems table.

Note: the same attachment carries fulltext version 33,885 on the production
instance and 0 here, and the extracted text differs slightly between the two
(34,024 vs 33,822 bytes) - two machines indexing the same PDF do not produce
byte-identical text.

## Out of band

- Path A write confirmed before stage 5: POST /collections with the remembered
  key returned 200 and created `IQZW5UVX` ("!!! TEST INSTANCE - safe to modify !!!"),
  added as a visual marker distinguishing this instance from production.
- reindex `IHSW69JM`: fulltext version stayed 0 — **§2.6 confirmed**
  (text hash e3ebaa16dd9d9b9f -> e3ebaa16dd9d9b9f)
- Path A create: `II7E6CVR` v1711, citation key `sitting2026`
- deleted transition recorded: `II7E6CVR` gone from items=True trash=True

Final Last-Modified-Version: 1713 (baseline was 1707)

## Stage 6 — the deleted transition, observed

| state    | items map | trash map | key in items | key in trash |
| -------- | --------- | --------- | ------------ | ------------ |
| baseline | 2509      | 212       | no           | no           |
| trashed  | 2509      | 213       | no           | yes          |
| deleted  | 2509      | 212       | no           | no           |

`II7E6CVR` is the only key entering and leaving the trash map. Trash returned
HTTP 204, permanent delete returned HTTP 204.

A trashed item is absent from `/items?format=versions` while `GET /items/<key>`
still answers 200. Trashed and deleted are therefore indistinguishable in the
items map alone; the trash map is what separates them.

Gap: no snapshot holds the scratch item live, because it was created after the
stage-1 baseline and trashed before the next capture. The added-transition map
was not recorded. It is not one of section 7's six transitions.

## Trash auto-empty — deletion is not always deliberate

`extensions.zotero.trashAutoEmptyDays` defaults to 30 and is unset in the test
profile. The trash held 504 keys when first measured at 11:47 and 212 at the
stage-1 baseline at 12:02: roughly 292 items left the library during a restart,
with no user action.

## Corrections made after the sitting

- The create response carries `citationKey: null`. Better BibTeX filled
  `sitting2026` only by the time the item was re-read six seconds later, which
  matches its `fillKeyAfter` delay of 2 seconds. Capture cannot read the
  citation key off the create response.
- The recorded trashed fixture is degenerate: no snapshot holds the scratch
  item while live, so the pair shows a key entering the trash map without ever
  leaving the items map. Only the deleted transition replays correctly.
- The trash purge is confirmed to be this instance's own: the 11:42 database
  copy still held 487 `deletedItems` rows.
