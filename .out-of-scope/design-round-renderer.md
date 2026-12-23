# A checker-owned renderer for the design round

The experiment-proposal plugin will not have its checker render the whole
user-facing round of `design`: the question, its recommendation and its basis.
The checker computes the `Frontier:` line and each question's
`Unchanged by this answer:` sentence, and the model writes the rest.

## Why this is out of scope

The renderer was proposed while #350 was open. In `design`'s rounds a question
on a frontier item kept offering a change to a settled item, most often turning
hypothesis H2 into a research question against settled item 6.1. Two wordings
of the skill's rule did not stop it, and an unshipped formatter trial showed
the limit of rendering one line: the model printed the formatter's question
word for word and then appended the same offer as an extra option. The open
question became who owns the visible question and its permitted options.

Two things settled it on 2026-12-22.

The narrower split held. Once the checker's frontier report gave each question
its unchanged items and the skill told the model to copy that sentence under
the question, no run offered to change a settled entry: three focused replays
and one interactive scenario 2 run at `ac64c25c`.

A renderer cannot own the part that carries the judgment. A recommendation's
basis is written from the material, a subagent's answer or a looked-up fact,
none of which the checker reads. A renderer would fix the question line and
leave the basis to the model, which is where a concern about a settled choice
now lives by rule, and where a reach would move if the model were inclined to
make one. Whether a recommendation reaches into a settled item is a reading of
its meaning against the settled entries. The eval's strict reading scores it
that way on every interactive scenario 2 run.

If a later run does show a reach into a settled item, that is new evidence and
a new issue. It reopens the question of mechanism; it does not by itself
reopen this one.

## Prior requests

- #350: "experiment-proposal: design's questions reach into settled items through dependent items"
