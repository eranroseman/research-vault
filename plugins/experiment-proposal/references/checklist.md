# Checklist: the items of an experiment proposal

The items of a general tool for designing a controlled experiment and checking its proposal: `design` settles the design decisions, the planned analysis included, and `review` checks the draft. Derived from the Done-when lists of *How to Write an Experiment Project Proposal* (the guide), Backchat commit `98b978fb74b7480c9967ceb2a1100e4560081af5`, file `docs/guides/How to Write an Experiment Project Proposal.md`; the research-vault copy of the guide is [the master copy](https://github.com/eranroseman/research-vault/blob/main/docs/guides/experiment-proposal-guide.md). The template the proposal is written for, the lens, sets the section list, the lengths and the citation style (item 3.1). An item the template leaves no place for is still checked, and the user can waive it when the draft fails it, unless it is attested. The deviations below are built in. The skills read this file and never the guide.

## The default template

The default template is CHI-based: a proposal is written as the front half of a CHI paper. Any other template works by giving its values at item 3.1.

| Part               | Default                                                                                              |
| ------------------ | ---------------------------------------------------------------------------------------------------- |
| Sections, in order | Abstract, Introduction, Related Work, Method, References, Appendix                                   |
| Method covers      | participants, materials, design, procedure, measures, ethics, data analysis                          |
| Length             | 3,000 to 6,000 words, excluding references, appendices and captions; the user can turn the check off |
| Abstract           | 150 words or fewer                                                                                   |
| Citations          | ACM reference format, numbered `[n]` recommended                                                     |
| Reference count    | no bound; reported beside the typical rate, 8.4 per 1,000 words in whole method papers               |
| Main text          | understandable without the appendix                                                                  |

The length bounds are the plugin's default, not CHI's. Abstract, Introduction, Related Work, Method and References are what authors use in a study of 190 ACM papers (`docs/research/ACM_structure_templates.md` in the research-vault repository); the Appendix is the plugin's addition. The typical rate is the median of that study's 84 method papers, counted over whole papers; a paper's first half cites more, so a proposal may well be above it. The section list and the rate are not CHI rules. The 150-word abstract and a main text understandable without the appendix are CHI 2027's own ([Papers instructions](https://chi2027.acm.org/authors/papers/), read 2026-12-22).

## How to read an item

Each item is one line: `- **ID** (kind; scope; depends on IDs[; since X.Y.Z]) holds-when text`.

- **ID** is `step.number`; the steps are the guide's: 1 fit and ethics, 2 plan, 3 document, 4 introduction, 5 literature review, 6 questions and hypotheses, 7 design, 8 participants, 9 materials, 10 procedure, 11 planned analysis, 12 appendix, 13 review and defend.
- **kind** is `draft-checked` (the draft can show it: `review` passes it only with a quoted passage and its location), `attested` (it concerns the process, not the text: `review` records the user's confirmation) or `defend-stage` (research-wayfinder's defend stage; `review` never checks it).
- **scope** is `design-tree` (`design` elicits it, in rounds ordered by `depends on`) or `review-only` (checked against the draft only).
- **depends on** lists the items that must be settled before this one is asked or checked; `none` when there are none. For `design`'s rounds only `design-tree` dependencies block a question.
- **since**, where present, is the plugin version that introduced the item; an item without it is older than this record. A brief frozen or a review written under an earlier version is not held to the item; an open brief is held to every item.
- A section an item names means its place in the confirmed template, such as a subsection of Method for Participants, Materials, Procedure or Design, Related Work for the Literature Review, or wherever the draft states them for hypotheses and research questions. In a template with no Method section, Method means the sections that do its work, such as Participants, Materials, Procedure and Design.
- A list after `such as` gives examples; none of them is a required part of the item.
- `Each` means every one. An item about each hypothesis, variable or confound holds only when every clause of its text holds for every one of them; what is missing is named clause by clause and one by one, so a gap never stops at the first.
- When a study has no hypothesis, or no confirmatory outcome, what an item asks of each of them holds, and the rest of the item still applies. For an item that asks nothing else, the brief entry says there is none and why, and the review row passes by quoting the research questions or the outcome labels that show it.
- `design` asks an item that opens `Applies when` when its condition holds, and when no words show whether it does: silence shows nothing. When the condition does not hold, its entry reads `Decision: Does not apply: <why>` with status `settled` (`provisional` after an "I don't know" to `design`), and its review row passes by quoting the passage that shows it; the draft needs no sentence saying so, and for a silent one step 3 of `review` names the passage to quote.
- Items 1.4, 8.10, 10.6 and 11.19 share one condition, so one passage decides all four. It does not hold when a participant comes for a single session, or for several on one day. A session estimate that runs from welcome to debriefing shows this too, unless the material, the brief or the draft mentions more than one session or another day for the participant; several sessions show it only when words put them on one day. How long the study collects data, such as "two weeks of data collection", says nothing about one participant's days.
- In items 2.1, 10.1 and 10.3 a session also means each kind of day, when a participant takes part on more than one day.
- Cite an item anywhere as `item 7.4`, or several as `items 7.1, 7.2 and 7.5`.

## Deviations from the guide

- Step 11, planned analysis, is written in the plugin's own words (items 11.12 to 11.18, with items 6.7 and 6.8 in step 6) and replaces the guide's list. The plugin computes no power and prescribes no package, model family or inference method. Item 8.5 takes any one of five reasons for the count, where the guide asks for similar experiments and a power analysis or a reason for omitting one; it reads a calculation or a sensitivity analysis the researcher supplies. A template with no analysis section is handled by waivers; item 11.17 is still asked: it is about the analysis, not the template.
- Items 6.1 and 6.2 also accept a "no worse" or "equivalent" claim against a stated bound, where the guide asks for a predicted direction.
- Item 6.9 is an addition for a question that is not about an effect; items 6.1, 6.4 and 13.7 ask what they ask of the questions about one.
- Item 7.1 also accepts the relevance to the study of existing real-world alternatives as the justification for their comparison, where the guide asks for literature or pilot justification of the range of levels.
- Items 7.10 and 7.11 are additions, for data a person or a model codes or labels and for a model used in the study itself; neither requires a particular statistic, model or tool.
- Items 1.4, 8.10, 10.6 and 11.19 are additions for a study in which a participant takes part on more than one day. Items 2.2, 8.9, 10.2 and 12.3 also say what they ask of such a study; of any other they ask what the guide asks.
- Item 11.18 is an addition. It follows the [ACM Policy on Authorship](https://www.acm.org/publications/policies/new-acm-policy-on-authorship), updated 14 May 2026, which asks for a detailed description in the methods section of AI used in the design and methodology of the research, and no longer for a statement about help with writing.
- The lens's mechanics are items the draft can show: the section list and order (item 3.2), the word bounds (item 13.5), the abstract's length (item 3.3), the reference count when the template sets bounds (item 5.1), the bullet list of contributions (item 4.3) and, when the study has a supervisor, the consent form's supervision sentence (item 12.3); item 3.1 records the template's values for them, with the default template's values where the template leaves one unsaid.
- The plugin's `lit-search` skill replaces step 5's search tips; item 5.2 is attested.
- The defend stage of research-wayfinder's interview mode (scdenney/open-science-skills, research-grill before 2.47.0, `72a3eb16`) replaces "present to a critical listener" (item 13.2), and its written record serves the feedback item (item 13.3); `review` checks neither and hands off to the defend stage.
- Additions: the six substance tests (items 13.6 to 13.11), closely paraphrased, some clauses verbatim, from hutzelmann/thesis-proposal-skills' `shared/guidelines/guidelines.md` (MIT; commit `08fc11c1dbb19c85b40241963bfd9ea4d10f6b00`, v0.10.2), read through proposal-supervise's generated copy of it; `cec14a5`'s claim-scope listing and undecided-scope procedure are not carried.
- Three ideas restated from scdenney's research-grill (CC BY-NC 4.0, no text copied; now research-wayfinder's interview mode) shape `design`, not this list: the "why this matters" line, provisional answers, and a written record.

## Step 1: fit, ethics and data

- **1.1** (draft-checked; design-tree; depends on none) The research question is one sentence asking whether changing the independent variable, with its levels named, causes a change in the dependent variable; later steps may add variables.
- **1.2** (draft-checked; design-tree; depends on 1.1) The ethics route is stated: an existing approval that covers the study, or the body that decides whether the study needs review, what that body requires, and how long its review takes.
- **1.3** (draft-checked; design-tree; depends on 1.1) The data plan gives the reason for each kind of identifiable data collected (data minimization), names who will have access, and sets how long the raw data are kept.
- **1.4** (draft-checked; design-tree; depends on 1.2, 2.2; since 0.5.0) Applies when a participant takes part on more than one day: who monitors participants' safety while the study runs, how often, and what triggers which action are stated. What participants are told about it is the consent form's (item 12.3).

## Step 2: plan

- **2.1** (draft-checked; review-only; depends on 7.1, 7.6, 8.5, 9.1, 10.2, 11.13) Every Method value is decided or marked as one the pilot will settle: each independent variable with its levels and its within- or between-subjects label, each dependent variable with its unit, the number of participants, the materials, the session phases, and the analysis method for each hypothesis and each research question about an effect.
- **2.2** (draft-checked; design-tree; depends on 7.3) The conditions each participant sees are counted, with the number of trials per condition (or of days, when a condition lasts for days), and the session estimate, from welcome to debriefing with consent, questionnaires and moving between tasks included, is as short as the design allows and fits the time available. For participation on more than one day, give each day's duration in place of the single-session estimate. Also give the elapsed time from the start of the first attendance to the end of the final attendance, including the time between days. Keep both durations as short as the design allows and within the time available.
- **2.3** (draft-checked; design-tree; depends on 2.2) The pilot plan says how many people take part, what the pilot will refine, and whether its data will be reported; pilot data stay out of the main sample unless the pilot runs exactly as the proposal describes.
- **2.4** (draft-checked; design-tree; depends on 2.3, 8.5) A timeline names what each later phase delivers (pilot, data collection, analysis, write-up) and when, within the time available; the proposal includes it when the template asks for one.
- **2.5** (draft-checked; design-tree; depends on 2.4) Each expected challenge, such as too few sign-ups, a manipulation that fails in the pilot, or running short of time, has a planned response stated in the section it affects; a confound or validity threat is item 7.9's and is not a challenge here.

## Step 3: document

- **3.1** (attested; review-only; depends on none) The template's requirements are identified and recorded: its section list and order, its word bounds and whether references, appendices and captions count toward them, or that the user turned the length check off, its abstract limit, when it sets one, its reference bounds, when it sets any, its citation style, and the supervisor's name, when the study has one; the default template's values apply when the template leaves one unsaid, except that a section list without an Abstract has no abstract limit.
- **3.2** (draft-checked; review-only; depends on 3.1) The draft has a heading for every section the template lists, in the template's order, with Design separate from Procedure, each in its place in the template, a subsection of Method included; hypotheses and research questions need a heading of their own only when the template lists one.
- **3.3** (draft-checked; review-only; depends on 3.2) The draft follows the conventions throughout: a short, to-the-point title; an abstract, if there is one, within the template's limit, when it sets one (150 words or fewer in the default template); the future tense; every borrowed idea cited and every cited work listed under References in the required style; "statistically significant" written in full; every Method section replicable from its own text; and, in the default template, a main text understandable without the Appendix.

## Step 4: introduction

- **4.1** (draft-checked; review-only; depends on 1.1) An opening overview names what will be compared, what will be measured, the task, and who takes part.
- **4.2** (draft-checked; review-only; depends on 5.1) The section states the motivation (why this project), the problem, and its significance with citations.
- **4.3** (draft-checked; review-only; depends on 4.2) The section lists the contributions as bullets, each saying what a reader will get from the final report.
- **4.4** (draft-checked; review-only; depends on 1.1) The section says why an experiment, rather than a survey or observation, answers the question.
- **4.5** (draft-checked; review-only; depends on 3.2) The section previews the rest of the proposal.

## Step 5: literature review

- **5.1** (draft-checked; review-only; depends on none) The review cites work that motivates the problem, work that justifies the approach, and similar studies, and the Literature Review cites the number of references the template asks for when the template sets reference bounds; measurement papers cited only in Design or the appendices are extra.
- **5.2** (attested; review-only; depends on 5.1) Snowballing from at least one recent key article has stopped turning up new relevant work; the `lit-search` skill's stop rule is the usual evidence.
- **5.3** (draft-checked; review-only; depends on 5.1) The review ends by stating the gap and how the study fills it.

## Step 6: research questions and hypotheses

- **6.1** (draft-checked; design-tree; depends on 1.1, 5.1) For each question about an effect, the section states a hypothesis wherever the independent variable's effect on the dependent variable can be predicted, as a direction or as a "no worse" or "equivalent" claim, and a research question where it cannot.
- **6.2** (draft-checked; design-tree; depends on 6.1) Each hypothesis names its independent and dependent variables and its prediction: a direction, or a "no worse" or "equivalent" claim against a stated bound. It cites the Literature Review sources that justify the prediction, and it can be tested: a directional one against a null hypothesis of no difference, a "no worse" or "equivalent" one against its bound, which a non-significant difference never supports.
- **6.3** (draft-checked; review-only; depends on 6.2, 7.1) Each hypothesis is scoped to the levels tested: a two-level experiment supports claims about those two levels only.
- **6.4** (draft-checked; review-only; depends on 6.1) Each research question about an effect names the independent and dependent variables it concerns.
- **6.5** (draft-checked; design-tree; depends on 6.1) Each "it might depend" idea is stated as an interaction hypothesis that names the interacting variables.
- **6.6** (draft-checked; review-only; depends on 6.2) Each hypothesis's possible outcomes appropriate to the stated analysis are listed, and each is interpretable: include a non-significant result when testing for statistical significance, or inconclusive and practically small estimates when appropriate to estimation.
- **6.7** (draft-checked; design-tree; depends on 6.2, 6.5, 6.8, 11.14; since 0.5.0) Decision rule: each hypothesis says which result supports it, which contradicts it and which is inconclusive.
- **6.8** (draft-checked; design-tree; depends on 6.2, 11.12; since 0.5.0) Smallest effect: each confirmatory outcome, the primary one included when it tests a hypothesis, has a smallest effect of interest, with its source, which may be the researcher's own judgement with the reason for it; for a "no worse" or "equivalent" claim it is the bound of item 6.2.
- **6.9** (draft-checked; design-tree; depends on 1.1, 6.1; since 0.5.0) Applies when the study asks a question that is not about an independent variable's effect: each such question is listed in the user's words with a label (descriptive, exploratory or qualitative) and the data that answers it, and none is restated as a hypothesis. The labels are for questions; item 11.12's confirmatory and exploratory are for outcomes, and an outcome that answers only questions listed here is exploratory, whichever label the question has. In a draft, the question may be reworded as long as it asks the same thing.

## Step 7: design

- **7.1** (draft-checked; design-tree; depends on 1.1) Each independent variable has an operational definition, named levels and a within- or between-subjects label with a reason specific to this experiment. When the levels are existing real-world alternatives, their relevance to the study justifies the comparison. When a range or levels are chosen by the researcher, the literature or the pilot justifies a contrast wide enough to show an effect and realistic enough to matter in practice.
- **7.2** (draft-checked; design-tree; depends on 7.1) Each within-subjects variable has carry-over expected to be symmetric; a variable with asymmetric carry-over, such as a tutorial that cannot be unseen, is between subjects.
- **7.3** (draft-checked; design-tree; depends on 7.1, 6.5) The overall design is named (for example, 2 × 3 × 3 mixed factorial); every interaction hypothesis has its variables crossed factorially, and every variable on which participants are asked which condition they prefer is within subjects.
- **7.4** (draft-checked; design-tree; depends on 7.1) Each between-subjects variable has a random assignment procedure that names a truly random source, such as a random-number generator, a shuffled list, a coin, or a die; with no between-subjects variable, the section says so.
- **7.5** (draft-checked; design-tree; depends on 7.2) The order of within-subjects conditions is counterbalanced (with a Latin square for many conditions) or randomized by the same kind of procedure within constraints such as equal numbers per condition.
- **7.6** (draft-checked; design-tree; depends on 1.1) Each dependent variable has an operational definition with its unit, how it is recorded, a reliability statement, a construct-validity statement, and its measurement scale; each speed measure is paired with an accuracy measure, and the two will be reported together.
- **7.7** (draft-checked; design-tree; depends on 7.1) Each control variable has an operational definition (how it is set or checked) and a justification that weighs the internal validity it buys against the external validity it costs.
- **7.8** (draft-checked; design-tree; depends on 7.1) The random variables are listed.
- **7.9** (draft-checked; design-tree; depends on 7.1) Each confound, including history, maturation and instrumentation, is listed with how it will be prevented.
- **7.10** (draft-checked; design-tree; depends on 7.6; since 0.5.0) Applies when a person or a model codes or labels data for the study, not as a participant's task: the coding scheme and its source, who codes, the agreement statistic and its minimum, and how much is coded twice are stated. When a model codes, its result is reported as agreement with human coding, never as inter-rater reliability.
- **7.11** (draft-checked; design-tree; depends on 7.1, 7.6; since 0.5.0) Applies when a model is a stimulus, a coder or a labeller in the study: the model and its version, the project files that hold the saved prompts and settings, and how its output is checked before the study are stated. When a model produces the manipulation, that check shows that the conditions differ as intended. AI used to design the study is item 11.18's, and a statistical model is item 11.13's.

## Step 8: participants

- **8.1** (draft-checked; review-only; depends on 2.3, 8.3) Recruitment, screening and the number describe the full experiment; if the pilot sample differs, one sentence says how, and the section says whether the pilot's data will be reported.
- **8.2** (draft-checked; review-only; depends on 8.3) The recruitment method is stated, with how candidates can decline without consequence.
- **8.3** (draft-checked; design-tree; depends on 7.7) Each eligibility criterion is listed with how it will be screened, and none selects people for an extreme score on a measure of the behaviour studied.
- **8.4** (draft-checked; review-only; depends on 8.3) The section says whether the sample is randomly selected or a convenience sample, and names the population the results will cautiously describe.
- **8.5** (draft-checked; design-tree; depends on 6.7, 6.8, 7.3, 7.6, 11.14) The number is pre-specified and justified by one named reason: similar experiments and a stated reason for the count; power for the smallest effect of interest (item 6.8); a target precision; how often the decision rule (item 6.7) would be inconclusive; or feasibility, with what the sample can show. A calculated number names its script and the result it gave. The entry says how the pilot will refine it; a sensitivity analysis, when the proposal reports one, states the planned comparison, the sample size, alpha, the target power, the minimum detectable effect with its scale, and the source or method of the calculation.
- **8.8** (draft-checked; review-only; depends on 7.5, 8.5) The between-subjects groups, if any, are equal in size, and each group (the whole sample, in a within-subjects design) is a multiple of the number of counterbalanced orders, if any, so every group and order is used equally often.
- **8.9** (draft-checked; review-only; depends on 8.5) The number of extras for people who do not show up, do not fit the profile or, when a participant takes part on more than one day, sign up but do not start is stated.
- **8.10** (draft-checked; design-tree; depends on 8.5; since 0.5.0) Applies when a participant takes part on more than one day: the planned number of starters and the expected number of completers are stated, with the reason for the difference.

## Step 9: materials

- **9.1** (draft-checked; review-only; depends on 7.1) Every item participants interact with is listed: each piece of hardware, each program with what it presents and records, and each questionnaire.
- **9.2** (draft-checked; review-only; depends on 7.6, 9.1) Every dependent variable in the Design section has an item here that records it.
- **9.3** (draft-checked; review-only; depends on 9.1) Each program written for the study logs every trial automatically, so nothing is copied by hand; its logged fields are listed; and the section says how it will be confirmed to run and log correctly before anyone uses it.
- **9.4** (draft-checked; review-only; depends on 9.1) Each questionnaire is a named standard instrument, or a custom one with the reason no standard one fits, and every self-report measure is described as what participants reported; each standard scored instrument has its source citation, its scoring rule, every departure from the source's wording or item set, and its permission status, a pending request included.

## Step 10: procedure

- **10.1** (draft-checked; review-only; depends on 9.1) The section names where sessions run and whether participants are tested alone or in groups.
- **10.2** (draft-checked; review-only; depends on 2.2, 9.1) A session, or each kind of day when a participant takes part on more than one day, is described phase by phase in order (welcome, consent, instructions, tasks, questionnaires, debriefing), with the number of trials per condition and an estimated duration for each phase; the durations sum to the session estimate, or to each day's duration (item 2.2). A kind of day has the phases that fall on it, and a condition that lasts for days has a number of days in place of trials. For participation on more than one day, the schedule accounts for the elapsed time in item 2.2, including the time between days.
- **10.3** (draft-checked; review-only; depends on 10.2) Every Materials item appears at the point in the session where it is used.
- **10.4** (draft-checked; review-only; depends on 10.2) The section says how every participant hears the same instructions and how cues that could differ between conditions are held constant.
- **10.5** (draft-checked; review-only; depends on 10.2) The section says what happens if the experimenter falls ill or the equipment breaks down.
- **10.6** (draft-checked; design-tree; depends on 2.2; since 0.5.0) Applies when a participant takes part on more than one day: what counts as a valid day and as a compliant participant is stated.

## Step 11: planned analysis

- **11.12** (draft-checked; design-tree; depends on 6.2, 7.6; since 0.5.0) Outcome roles: one outcome is named primary, and each other outcome is labelled confirmatory or exploratory.
- **11.13** (draft-checked; design-tree; depends on 6.1, 6.5, 7.3, 11.12; since 0.5.0) Model or test: each hypothesis and each research question about an effect has an analysis method that fits the design and its outcome's measurement scale; for repeated measures a mixed-effects model is the suggested default, and no package, model family or inference method is required.
- **11.14** (draft-checked; design-tree; depends on 11.13; since 0.5.0) Inference: the plan states its inference method and how its result is read: for significance testing, its significance level and multiplicity policy; for estimation, how the intervals are read; or for another method, its stated result and interpretation criteria.
- **11.15** (draft-checked; design-tree; depends on 11.12; since 0.5.0) Exclusions and missing data: the exclusion, trimming, missing-data and dropout rules are fixed in advance.
- **11.16** (draft-checked; review-only; depends on 11.14; since 0.5.0) Preregistration: the draft says where and when the plan is preregistered, and what is frozen with it.
- **11.17** (attested; review-only; depends on 11.13; since 0.5.0) Dry run: the analysis code has run on simulated data, or is scheduled to before data collection.
- **11.18** (draft-checked; review-only; depends on none; since 0.5.0) AI in the design: the Method section describes in detail each use of AI in designing the study, this plugin included; help with writing needs no statement.
- **11.19** (draft-checked; design-tree; depends on 11.12, 11.15; since 0.5.0) Applies when a participant takes part on more than one day: the rule for replacing the primary outcome if it proves too sparse is stated before data collection, with the point at which it applies; a stated decision not to replace it, with the reason, is such a rule; missing-data and dropout rules are item 11.15's.

## Step 12: appendix

- **12.1** (draft-checked; review-only; depends on 1.2, 9.4, 10.2) The Appendix holds every recruiting material, such as flyers; the informed consent form; the verbatim script; every questionnaire named in the Materials section; and the ethics-review documentation: an approval letter, a completed review form, or a statement that the study falls under an existing approval.
- **12.2** (draft-checked; review-only; depends on 12.1) The section that uses each Appendix item refers to it.
- **12.3** (draft-checked; review-only; depends on 1.3, 2.2, 12.1) The consent form and the script cover every disclosure: who runs the study, their affiliation and, when there is one, the supervisor; why the study is run; its purpose, expected duration (the elapsed time in item 2.2, when a participant takes part on more than one day) and procedures; the right to decline and to withdraw after starting, and the consequences of either; foreseeable risks or discomfort, benefits and incentives and, when a participant takes part on more than one day, how their safety is monitored (item 1.4); limits of confidentiality, who will see the data and results, and how long the raw data are kept; and a named contact for questions about the research and one for questions about participants' rights. The stated duration matches the session estimate, or the stated daily and elapsed durations match item 2.2, and, when the study has a supervisor, the consent form states that the study is under the supervision of the named person.
- **12.4** (draft-checked; review-only; depends on 12.1) The consent form says how consent is recorded.
- **12.5** (draft-checked; review-only; depends on 12.1) The script includes a point where participants can ask questions.
- **12.6** (draft-checked; review-only; depends on 8.3, 12.1) Every demographic question serves a need stated in the Participants section (data minimization) and has space for its answer.

## Step 13: review and defend

- **13.1** (attested; review-only; depends on 13.5) The proposal has been reviewed against the seven reader questions (importance, credibility, ethics, novelty, external validity, assumptions, readability) and revised where it fell short.
- **13.2** (defend-stage; review-only; depends on 13.5) The experiment has been presented at least once to a critical listener; research-wayfinder's defend stage is that listener, and `review` hands off to it instead of checking this item.
- **13.3** (defend-stage; review-only; depends on 13.2) Each piece of feedback, and each question that could not be answered, is recorded with what was done about it, and every revision is in the draft; research-wayfinder's written record serves this item, and `review` does not check it.
- **13.4** (attested; review-only; depends on 7.1) The reason for every choice in the Design section can be given; the brief's rationale entries are the record.
- **13.5** (draft-checked; review-only; depends on 3.3) The draft to be submitted satisfies every item of steps 1 to 12, uses the required template with its section list in order, describes the full experiment rather than the pilot, follows the step 3 conventions (item 3.3) throughout, and is within the word bounds excluding references, appendices and captions, or the user has turned the length check off.
- **13.6** (draft-checked; review-only; depends on 4.3, 5.3) Delta: the proposal states precisely what the study adds beyond the work it cites, what it confirms, refutes or extends; contributions that read as a feature list or restate the field fail.
- **13.7** (draft-checked; review-only; depends on 6.2, 6.6, 6.7) Falsifiability: every hypothesis and every research question about an effect can come out negative; one whose every conceivable outcome counts as success fails.
- **13.8** (draft-checked; review-only; depends on 4.1, 6.2) Swap: the overview, the hypotheses and the contributions could not equally describe ten other studies in the area; text that stays plausible after swapping the technique, the task or the population fails; a named device, system or domain passes when it is what the study is about, constrains the method, or supplies data or access no comparable alternative offers, and fails otherwise; a dependence counts only when the draft states it, and a sentence saying only that the study uses the name states use, not dependence; the test replaces or drops the name and compares claims, not nouns; instruments and prior work are not judged here; the title is in scope.
- **13.9** (draft-checked; review-only; depends on 3.3) Necessity: every sentence, citation and technical term serves a hypothesis, a research question, the gap or the method; material that is true and well-sourced still fails if removing it would not weaken the argument.
- **13.10** (draft-checked; review-only; depends on 7.6, 11.13) Method fit: the Design, Materials and Procedure sections concretely answer each hypothesis and research question; method prose that never touches them is boilerplate and fails.
- **13.11** (draft-checked; review-only; depends on 2.4, 11.15) Executability: the proposal names the population, the task and the apparatus, states how each dependent variable is measured, fits the time available with its timeline (item 2.4), and makes clear what the author would do first; a choice the pilot can settle without changing a hypothesis does not fail it.
