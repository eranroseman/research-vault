# Design brief: mouse versus trackball target selection

Draft: proposal/draft.md
Status: frozen 2026-10-10
Checklist: experiment-proposal 0.5.0
Material: none

## Decisions

### 1.1 The question

- Decision: Does selecting targets with a mouse rather than a trackball change movement time? Levels: mouse, trackball.
- Rationale: "That's the one comparison the lab keeps arguing about."
- Would change if: the lab switched to touchpads.
- Status: settled
- Source: user, round 1

### 1.2 The ethics route

- Decision: the department's standing approval for minimal-risk interaction studies, protocol CS-HCI-2026-01.
- Rationale: "It covers device comparisons with adults; the office confirmed."
- Would change if: minors or recordings were added.
- Status: settled
- Source: user, round 1

### 1.3 The data plan

- Decision: no names linked to logs, no recordings; age and handedness collected only to screen; the author has access; raw logs kept five years.
- Rationale: "Nothing identifiable is needed for timing data."
- Would change if: the committee set a different period.
- Status: settled
- Source: user, round 1

### 1.4 Safety monitoring

- Decision: Does not apply: one 35-minute session each.
- Rationale: "Everyone comes once, for the 35 minutes, and that's it."
- Would change if: a second day were added.
- Status: settled
- Source: user, round 2 (the single session); design (that the item does not apply)

### 2.2 The session estimate

- Decision: One assigned device, 9 combinations by 5 trials plus practice. Allow 35 minutes for the full session.
- Rationale: "Under 40 minutes keeps people from tiring."
- Would change if: the pilot showed fatigue.
- Status: settled
- Source: user, round 2

### 2.3 The pilot

- Decision: three lab members; refines the trial count per combination; data not reported.
- Rationale: "Lab members are not the population."
- Would change if: the pilot ran exactly as proposed.
- Status: settled
- Source: user, round 2

### 2.4 The timeline

- Decision: pilot week 3, data weeks 4 to 7, analysis weeks 8 to 9, write-up weeks 10 to 12.
- Rationale: "That's the term."
- Would change if: the IRB answer slipped.
- Status: settled
- Source: user, round 2

### 2.5 Expected challenges

- Decision: short sign-ups: extend to a second section by week 5.
- Rationale: "Happened last year."
- Would change if: recruiting opened to the whole department.
- Status: settled
- Source: user, round 2

### 6.1 Hypotheses

- Decision: H1 and H2 directional; H3 an interaction; no research questions.
- Rationale: "The literature gives directions for time and errors."
- Would change if: the literature were mixed on errors.
- Status: settled
- Source: user, round 2

### 6.2 Directions and sources

- Decision: H1 and H3 from MacKenzie, Sellen and Buxton (1991) and Epps (1986); H2 from the same sources.
- Rationale: "Both report fewer errors with the mouse."
- Would change if: a newer comparison contradicted them.
- Status: settled
- Source: user, round 2

### 6.5 Interactions

- Decision: H3: device by target size.
- Rationale: "Small targets are where trackballs struggle."
- Would change if: the pilot showed no size effect.
- Status: settled
- Source: user, round 2

### 6.7 Decision rules

- Decision: H1 and H2: supported if the device effect is statistically significant and favours the mouse, contradicted if it is statistically significant and favours the trackball, inconclusive if it is not statistically significant. H3: the same three results for the device-by-size interaction, supported when the mouse's advantage grows as targets get smaller, contradicted when it shrinks.
- Rationale: "A result that isn't significant leaves the question open."
- Would change if: the inference plan moved to intervals alone.
- Status: settled
- Source: user, round 6

### 6.8 Smallest effects

- Decision: 50 milliseconds for movement time, both the device difference and its growth from the largest to the smallest target; 2 percentage points for error rate. Both are the author's judgement.
- Rationale: "Under 50 milliseconds saves less than a minute in a thousand selections, and two points is one more miss in fifty."
- Would change if: a published threshold for desktop pointing turned up.
- Status: settled
- Source: user, round 4

### 6.9 Questions beside the causal one

- Decision: Does not apply: H1 to H3 are the study's only questions, and all three are about the device's effect.
- Rationale: "The devices are the whole question; I'm not asking anything else."
- Would change if: a question about something other than the devices were added.
- Status: settled
- Source: user, round 2 (the questions); design (that the item does not apply)

### 7.1 Independent variables

- Decision: device between subjects; distance and size within subjects, 128/256/512 pixels and 16/32/64 pixels.
- Rationale: "Daily mouse users bring habits a few minutes on a trackball won't erase, so the carry-over is asymmetric; between subjects avoids it."
- Would change if: participants had no daily device.
- Status: settled
- Source: user, round 2

### 7.2 Carry-over

- Decision: distance and size carry-over symmetric; device asymmetric, hence between.
- Rationale: "Habit transfer is one-way."
- Would change if: a wash-out period were feasible.
- Status: settled
- Source: user, round 2

### 7.3 The design

- Decision: 2 by 3 by 3 mixed factorial, device between, distance and size within.
- Rationale: "H3 needs device crossed with size."
- Would change if: device went within.
- Status: settled
- Source: user, round 2

### 7.4 Random assignment

- Decision: device from a shuffled list keeping the groups equal.
- Rationale: "A shuffled list is a random source we can archive."
- Would change if: device went within.
- Status: settled
- Source: user, round 2

### 7.5 Counterbalancing

- Decision: the nine distance-and-size combinations in a random order per participant, drawn by the software with equal counts per combination.
- Rationale: "Nine conditions is too many for a Latin square we'd analyse."
- Would change if: an order effect appeared in the pilot.
- Status: settled
- Source: hci-researcher

### 7.6 Dependent variables

- Decision: movement time in ms, software-timed, ratio, reliable and construct-valid as a measure of selection speed; error rate as the proportion of misses, ratio; reported together.
- Rationale: "Speed without accuracy is meaningless."
- Would change if: throughput were added.
- Status: settled
- Source: user, round 2

### 7.7 Controls

- Decision: right-handed, 18 to 22; same display, software, pointer settings, room, script.
- Rationale: "Handedness and age keep the sample uniform at the cost of generality."
- Would change if: the study aimed at older adults.
- Status: settled
- Source: user, round 2

### 7.8 Random variables

- Decision: skill, vision, mood, time of day.
- Rationale: "Whatever varies by chance."
- Would change if: time of day were blocked.
- Status: settled
- Source: user, round 2

### 7.9 Confounds

- Decision: history (same weeks, similar times); maturation (one short session); instrumentation (frozen software and settings); experimenter (one for all).
- Rationale: "Each has a cheap prevention."
- Would change if: two experimenters were needed.
- Status: settled
- Source: hci-researcher

### 7.10 Coded measures

- Decision: Does not apply: the software times each selection and registers each miss, so nobody codes or labels data.
- Rationale: "The program logs all of it; nobody scores anything by hand."
- Would change if: a measure needed someone's judgement.
- Status: settled
- Source: user, round 2 (how the measures are recorded); design (that the item does not apply)

### 7.11 Models in the study

- Decision: Does not apply: participants select drawn targets with two devices, and no model makes a stimulus or labels data.
- Rationale: "It's targets on a screen and a log file."
- Would change if: a model generated the targets or labelled the errors.
- Status: settled
- Source: user, round 2 (the targets and the log); design (that the item does not apply)

### 8.3 Eligibility

- Decision: right-handed, 18 to 22, screened by form; no selection on pointing speed.
- Rationale: "No extreme-score selection."
- Would change if: the committee required more.
- Status: settled
- Source: user, round 3

### 8.5 The participant count

- Decision: 24 (12 per device), following MacKenzie, Sellen and Buxton (1991, twelve within subjects) and Douglas, Kirkpatrick and MacKenzie (1999, twelve per device); the course term allows 24 at one session each; pre-specified; the pilot refines the trial count, not the count.
- Rationale: "Twice the nearest study, and what the term allows."
- Would change if: the term allowed more sessions.
- Status: settled
- Source: user, round 7

### 8.10 Starters and completers

- Decision: Does not apply: one 35-minute session each.
- Rationale: "Everyone comes once, for the 35 minutes, and that's it."
- Would change if: a second day were added.
- Status: settled
- Source: user, round 2 (the single session); design (that the item does not apply)

### 10.6 Valid days

- Decision: Does not apply: one 35-minute session each.
- Rationale: "Everyone comes once, for the 35 minutes, and that's it."
- Would change if: a second day were added.
- Status: settled
- Source: user, round 2 (the single session); design (that the item does not apply)

### 11.12 Outcome roles

- Decision: movement time is primary (H1 and H3); error rate is confirmatory (H2); any questionnaire answers are exploratory.
- Rationale: "Speed is what the lab argues about."
- Would change if: errors became the main question.
- Status: settled
- Source: user, round 3

### 11.13 Models

- Decision: H1 and H3: one linear mixed-effects model of movement time per trial, with device, target size (base-2 logarithm, centred), their interaction and distance as fixed effects. H2: a mixed-effects logistic model of whether the click missed, same fixed effects. Both: a random intercept per participant and random slopes for every within-subjects effect.
- Rationale: "Trials are repeated within people, so the model has to know who made them."
- Would change if: a model did not converge.
- Status: settled
- Source: user, round 4

### 11.14 Inference

- Decision: two-sided tests at a significance level of .05, with Holm's correction across the three hypotheses; estimates with 95% intervals reported beside them.
- Rationale: "Three tests, one error rate."
- Would change if: a hypothesis were added.
- Status: settled
- Source: user, round 5

### 11.15 Exclusions and missing data

- Decision: no practice trials; trials under 100 milliseconds or over 5 seconds excluded, no other trimming; missing trials not imputed; a participant who stops early stays in with the trials completed and is not replaced.
- Rationale: "Fixed now, so nobody picks trials after seeing the results."
- Would change if: the pilot showed ordinary selections over 5 seconds.
- Status: settled
- Source: user, round 4

### 11.19 A sparse primary outcome

- Decision: Does not apply: one 35-minute session each.
- Rationale: "Everyone comes once, for the 35 minutes, and that's it."
- Would change if: a second day were added.
- Status: settled
- Source: user, round 2 (the single session); design (that the item does not apply)

## Looked up

- Fitts's law index of difficulty: log2(A/W + 1) (MacKenzie, 1992, 2026-10-10)

## Open items

1. Run `/experiment-proposal:lit-search` for a current-device comparison to cite under H1

## Amendments

### 2026-10-11, item 8.3, shift the age range

- New decision: right-handed, 19 to 23, screened by form; no selection on pointing speed.
- Reason: match the ages expected in the new recruitment pool.
- Replaces: the 8.3 entry under Decisions
- Data: none collected

### 2026-10-12, item 8.3, restore the original age range

- New decision: right-handed, 18 to 22, screened by form; no selection on pointing speed.
- Reason: the original recruitment pool is available after all.
- Replaces: the 2026-10-11 amendment to 8.3
- Data: none collected
