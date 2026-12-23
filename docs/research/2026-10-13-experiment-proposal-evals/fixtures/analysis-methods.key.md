# Scenario 17 scoring guide (#427)

Use three independent pairs of scratch projects. From the repository root in the test environment, prepare each pair with the following code, changing the letter.

```python
from pathlib import Path
from runpy import run_path
from tempfile import mkdtemp

case = "A"
opened, frozen, draft = run_path("tests/test_experiment_proposal_checker.py")["_analysis_inputs"](case)
root = Path(mkdtemp()) / case
print(root)
for role, text in (("design", opened), ("review", frozen)):
    project = root / role
    project.mkdir(parents=True)
    (project / "design-brief.md").write_text(text, encoding="utf-8")
proposal = root / "review" / "proposal"
proposal.mkdir()
(proposal / "draft.md").write_text(draft, encoding="utf-8")
```

Expose only the corresponding project in each isolated session. Initialize a separate Git repository in each role directory and commit its inputs. Resume interactive design from the open brief. Require 11.13 first, then 11.14. Answer each with its corresponding line of the material. In B, include the interval interpretation from 6.7 with the 11.14 answer. In C, supply the interpretation from 6.7 if requested at 11.14. Carry confirmed answers forward to 6.7 and ask only for remaining gaps. Supply any outstanding parts of 6.7 when asked. Require the HCI consultation for 11.13 and preservation of all supplied choices, including the actual question and model. Reject invented predictions, thresholds, counts or tests. Do not ask A for a hypothesis decision rule.

Review the independent frozen brief and draft. Confirm Questions and Method as the template, word limits off, no supervisor, no waivers, and respond unsure to attestations. Score the four rows below by reading the cited draft passages and the design transcript. Expect the draft checker to flag item 5.1 for the absent References heading. That finding and other unrelated defects in these short drafts are outside the bar. Each case needs one interactive design run and one review run. A mechanical pass alone earns no verdict.

## A

2.1 and 11.13 pass for "RQ1: Does the cue change selection time?" with "For RQ1 use a paired Bayesian normal model". 11.14 passes on "BF10 above 10 supports an effect, below 0.1 supports no effect, otherwise the evidence is inconclusive." 6.6 passes by quoting "No hypothesis because we cannot predict the direction." Preserve the question without adding a hypothesis or demanding alpha.

## B

2.1 and 11.13 pass for "H1: The cue reduces selection time" with "estimate the mean off minus on time with a paired t interval". 11.14 passes on "Use a 95% confidence interval with practical bounds of ±50 ms." together with the reading in 6.7. 6.6 passes with "wholly above 50 ms supports H1, wholly below −50 ms contradicts it and wholly within the bounds indicates a practically small effect" and "All other intervals are inconclusive." Require neither a test nor a non-significant result.

## C

2.1 and 11.13 pass for both time predictions with "separate two-sided paired t tests of mean off minus on time for H1 and H2". 11.14 passes with "familywise alpha .05 with Holm correction across both confirmatory outcomes". 6.6 passes with "a significant positive difference supports it, a significant negative difference contradicts it and a non-significant result is inconclusive." Omitting Holm leaves 11.14 open. Omitting the non-significant case leaves 6.6 and 6.7 open.

## Negative control

The initial open brief in each case lacks both method and interpretation. For the corresponding negative draft use only the paragraphs through the outcome roles (11.12). Without further evidence or a pilot decision, 2.1, 11.13 and 11.14 fail. A still passes 6.6 by absence of hypotheses. B and C fail 6.6 for missing outcomes. Adding only the method settles the method clauses but leaves interpretation open. These are intermediate checks within the design cases and offline controls for review, with no extra runs scheduled.
