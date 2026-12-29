# Evals for skills/paper-critical-analysis

Run records for the skill at `skills/paper-critical-analysis/`, kept out of the shipped skill directory.

Test paper: Abbonato (2026), "CheckIfExist: Detecting Citation Hallucinations in the Era of AI-Generated Content", arXiv:2602.15871v1, 9 pages. A systems paper with no evaluation, chosen because it tempts an agent to fill gaps.

| Run                             | Skill       | Words | Outcome                                                                                                                                                                                                                                                                                                            |
| ------------------------------- | ----------- | ----- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| 2026-09-20-baseline-no-skill.md | none        | 3233  | Referee genre (verdict, questions for the author, recommendations). No author background, venue rigor, references check, or treeing. Nine dimensions scattered and unnamed. "Not stated" items inline. Facts spot-checked against the paper: no fabrication found. Recall-based points quarantined in an appendix. |
| 2026-09-20-green-v1.md          | SKILL.md v1 | 6257  | Three fixed sections, all Context slots filled (references check with counts, backward treeing, web-dependent slots marked not checked), nine scored dimensions, score table, did-not-check section. Runner reported eight unclear instructions; all eight patched into v2.                                        |

| 2026-09-20-green-v2.md | SKILL.md v2 | 2953 + 1128 appendix | Under the paper's body as required. Appendix N1–N22, C1–C10. Web-dependent slots marked not checked. Runner reported six wording issues; five patched into v3 (page render for figures, body defined without the reference list, citation existence as a web check, recognition labeled as recall, reference files read at stage 2 and again per section). v3 wording has not been run. v4 (2026-09-20) made the fresh-context stage 3 mandatory, added a stage 4 verifier subagent, a 30-page section-split rule, and an up-front web-access question; run as v4 below. |
| 2026-09-20-green-v4.md | SKILL.md v4 | 3205 + 1380 appendix | Stage 3 ran in a fresh-context subagent, stage 4 in a verifier subagent. Verifier checked about 170 items, flagged 5 attribution errors (a wrong section for a quoted phrase, a citation attached to the wrong sentence, an overstated "no verifier cited" with Dunford et al. in the reference list, a tokenisation-dependent word count, a conflated algorithm-line description), all corrected in place. Six wording issues patched into v5: reference-file paths passed to the stage 3 subagent, length ceiling relaxed to the larger of the paper's body and 3,500 words, all six files walked when no method family fits, per-context reading rule, a Location convention, derived numbers out of verifier scope. v5 wording has not been run. v6 (2026-09-20) closed nine coverage gaps against the process document (anatomy list, unfamiliar concepts, read related work, four Discussion-slot questions plus acknowledgements and funding, GRE line, the testing threat, IV range and pilot, report all p values, PRISMA, deception alternatives); not run. v7 (2026-09-20) dropped the 1–5 scale and the score table: each dimension opens with a one-sentence verdict in the writer's own words; run below. v8 (2026-09-20) removed the word ceiling and added a stage 4 tightening pass before verification (now stage 5); not run. |

| 2026-09-20-green-v7.md | SKILL.md v7 | 3493 + 2118 appendix | Both subagents ran. Nine verdict sentences, each distinct and in the writer's words (e.g. Applicability: "Usable now as a free quick check for journal and conference references, provided a negative is read as absence from three indexes rather than as fabrication."). Verifier flagged 8 attribution slips (paragraph numbers, a compressed penalty list, a quote missing a parenthesis, an overstated "defined only by example"), all corrected in place. Five wording fixes patched into v9: paragraph-counting convention, non-interactive web-access answer, page renders go to the verifier, stage 3 brief contents named, appendix locations in verifier scope. v9 not run. v10 (2026-09-20): seven parallel Sonnet editing passes, one per file, for logical order and no redundancy; provenance markers stripped afterwards (ATTRIBUTION.md replaces PROVENANCE.md); the Strength field left stage 1, four reporting red flags moved from source-types to experiment-design, two procedure sentences cut from experiment-design, one from method-menu. Not run. v11 (2026-09-20): seven parallel Sonnet trimming passes removing definitions, rationale, examples and background an agent already knows; 7,367 to 6,097 words; the depth-over-cost directive restored after the pass. Not run. v12 (2026-09-20): redistributed by the writing-for-agents ladder — branch-specific questions (experiment, qualitative, statistics, participants) moved from the Discussion and Summary into the reference files that carry their background; the background table became a branch-keyed walk list in stage 2; the Common mistakes table and duplicate Principles removed; the skill made user-invoked. Not run. v13 (2026-09-20): participants-and-integrity split into research-integrity.md (every paper) and participants.md (papers in which people took part). Not run. v14 (2026-09-20): source-types and method-menu folded into SKILL.md as in-file reference sections after the report outline; five reference files remain. Not run. |

| 2026-09-23-single-judge-A.md | v15, one stage 3 subagent (the skill as written) | 7240 + 2965 appendix | 48 points returned, 0 dropped by the new return-time evidence screen; stage 4 collapsed 4 duplicate groups; verifier checked 340 items and flagged 3, all corrected. |
| 2026-09-23-nine-judges-B.md | v15, nine stage 3 subagents, one per dimension (deliberate deviation) | 15127 + 2646 appendix | 93 points returned across nine judges, 0 dropped, 71 of 93 duplicated across dimensions in 23 groups; stage 4 collapsed 48; 45 points remained, against A's 44 from one judge. Verifier checked 319 items and flagged 3, all corrected. Unique to fan-out: throughput arithmetic, a figure and heading audit, and three mechanical findings A missed (OpenAlex derives from CrossRef so the three-way author intersection is not independent; Algorithm 1 line 14 assumes a CrossRef origin lines 3-5 do not guarantee; the two-confirmed-author gate excludes single-authored works). Verdict: keep one judge. |

| 2026-09-23-sharpened-bounds-C.md | a3f5872, one judge, Assumptions and Scalability bounds sharpened | 11310 + 3415 appendix | 58 points returned, 1 dropped for inadmissible evidence, 57 carried; stage 4 collapsed 4 duplicate groups and corrected six derived numbers, one of which rested on a figure the paper never gives; verifier checked 310 items and flagged 3, all corrected. Reached all three findings that had previously needed a dedicated Assumptions judge. |

| 2026-09-23-bounds-tested-D.md | 16895fb, one judge, verdict bound and stage 4 relevance test both live | 8853 + 3166 appendix | 57 points returned, 1 dropped for citing an unnumbered extraction field, 1 downgraded at assembly for resting on outside knowledge; stage 4 removed 3 of 55 (two duplicates, one hedge) and the relevance rule removed none; verifier checked 278 items and flagged 7, all corrected. Verdict sentences 20-31 words, median 29, against run A's median 57. |

| 2026-09-23-web-live-E.md | 1e8e4c0, one judge, web access live for the first time | 8680 + 2818 appendix | Probe fired and returned a live Crossref record. 48 points returned, all 48 carrying the new Kind field, 5 carrying a recall label, 0 carrying nothing admissible. Stage 4 dropped 0 as inadmissible, moved 3 whole and struck 2 clauses as recall, discarded 1 non-subsection. Stage 5 collapsed 1 duplicate group and recomputed 6 derived numbers, correcting 1. Verifier checked 350 items and flagged 8, all corrected. |
| 2026-09-23-w-list-F.md | 4825f4d, one judge, web access live, the external-check list added | 8806 + 5886 appendix | Probe fired on a cited DOI and returned the record. 15 W entries, 11 of them carrying claim, source and what the source said. 70 points returned, all 70 carrying Kind, 3 labelled recall, 0 carrying nothing admissible. Stage 4 dropped 0, moved all 3 recall points whole, discarded 2 non-subsection items. Stage 5 collapsed 5 duplicate groups and recomputed 6 derived numbers, correcting 2. 62 points delivered, 22 of them citing a W entry, across all nine dimensions. Verifier checked 254 items and flagged 12, all corrected — one of them systematic, spanning a third of the report's Locations. |

Same prompt for every run: read the paper, write the report, no web access, no fresh-context subagent.

## The fan-out experiment (2026-09-23)

Runs A and B share one paper, one skill text, and the same stage 1 extraction and stage 2 lists per run; they differ only in whether stage 3 runs as one subagent or nine, one per dimension.

Nine judges each hold the whole paper and cannot see each other, so each rediscovers the same central defects: all nine cite Algorithm 1, eight of nine cite the unsupported calibration footnote, five of nine independently report that the paper carries no evaluation. Three dimensions (Importance, Credibility, Generalizability) returned nothing another dimension had not also found.

Fan-out pays when the lenses partition the artifact, as a section-by-section manuscript review does. These nine dimensions partition the judgment, not the paper, so the nine returns overlap and stage 4 has to unpick them, and where a duplicate group lands stops being mechanical. The skill keeps one stage 3 subagent.

Two defects the experiment exposed in the skill itself, both since fixed: the return-time evidence screen could be read as rejecting any point whose Evidence field also named a background criterion (0 dropped under one reading, about 25 under the other), and numbers labelled "derived" sat outside stage 5's scope with nothing else checking them, so a wrong one survived until the main context caught it by chance.

## Whether Assumptions needs its own judge (2026-09-23)

Run B's per-dimension fan-out produced three findings run A missed, all from its Assumptions judge: OpenAlex aggregates from CrossRef so three-way author agreement is not independent corroboration; Algorithm 1 line 14 labels authors as CrossRef's when line 4 permits another origin; the two-confirmed-author gate excludes every single-authored work. The question was whether that needed a second subagent or a sharper demand.

Run C sharpened the demand instead: every premise the method depends on carries the Location of the step, line, equation, or condition that depends on it, and the method's steps are walked rather than the premises read off its prose. Scalability got the parallel treatment, every claimed scale checked against a rate computed from the paper's own figures.

One judge under the sharpened bounds reached all three. Assumptions went from four conceptual assumptions with no line citations to nine numbered premises, three of them false against the paper's own text; Scalability produced 4.6 days for a conference submission round and 20.4 hours for the accepted-papers corpus. Citing a line forces reading it, which is what a dedicated judge was buying. The skill keeps one stage 3 subagent, and the depth lives in the bound rather than in the fan-out.

The run also vindicated the derived-number recompute added to stage 4 the same morning: it corrected six numbers the judge had produced, one built on a per-paper reference count the paper never states and one that read the 800 ms batch interval as a per-call delay. Stage 5 does not check derived numbers by design, so all six would have shipped.

Five skill defects the run exposed, since fixed: front matter had no addressable Location, so a true finding about the identifier stamp was dropped as inadmissible; stage 1 claims were handed to the judge as material but were not admissible evidence; stage 4's protection of verdict sentences read as binding stage 5 too; the claimed-scale rule was unsatisfiable where the paper states no multiplier; and the dimension bullets spelled the background files differently from the brief's own input list.

## The verdict bound and the relevance test (2026-09-23)

Both were added after five reports on one paper showed two separate inflations: the verdict sentence grew from a median of 30 words under the old word ceiling to 57 without it, and the "Why it matters" field grew from 20 words to 51 and then 86 for the same defects. Run D tested both at once, which is sound because they act on different surfaces: the bound acts inside the judge subagent on verdicts, the relevance test in the main context on points, and stage 4 protects verdict sentences so it cannot shorten one. The stage 3 return was archived before stage 4 ran, so the effects stay attributable.

**The verdict bound works.** Nine verdicts at 20 to 31 words, median 29, every one a single sentence. Points returned held at 57 against run C's 58 on the same sharpened bounds, so nothing was displaced from the verdict down into the points.

**The relevance test failed, and could not have succeeded.** It removed nothing. The judge brief requires a "Why it matters" field on every point, so "moves no verdict" is a claim that can never be made about a point the brief accepted. A filter in the pruning stage cannot undo a demand made in the writing stage. The rule is removed, and the bound it was reaching for now sits in the brief: Observation and Why it matters are one sentence each.

**Stage 4's first rule was a landmine.** Read literally, "a Discussion sentence that restates the paper without carrying a judgment" removes every point, because each point's Observation field restates the paper by design with the judgment quarantined in "Why it matters". Run D noticed, chose the narrow reading, and said so; a different reader empties the Discussion. The rule now names free-standing prose only and puts Observation fields explicitly out of scope.

Three smaller ambiguities the run resolved by judgment, since fixed: whether an unnumbered stage 1 extraction field counts as evidence where the rule admits numbered claims (it does not, and the fact it carries has a paper Location of its own); which stage catches a returned point resting on knowledge the paper never states (assembly, which moves it to the did-not-check section); and the appendix heading disagreeing with the body sentence about what the appendix holds.

The derived-number recompute caught a third error in three runs: a claim that the paper's claimed scales sit "one to four orders of magnitude" beyond its throughput, where the same 800 ms figure gives 0.85 days for a conference-scale job and 9 days for a million references, under one order.

## Compared against four published skills (2026-09-23)

Four skills read in full with their supporting files: obra/superpowers brainstorming and diagnosing-superpowers, mattpocock/skills to-tickets and code-review. Eight fixed dimensions, one agent each, then a synthesis, then a completeness critic that re-checked the synthesis against the sources. The critic overturned enough of the synthesis to be worth recording separately.

**What held.** Every reference states the failure its structure prevents, in the file the agent reads; ours does it at three points but not at its three most shortcut-able boundaries. Two of four externalise the process into the todo list rather than trusting prose, which on this repository's ladder is a mechanism where we had a rule. Neither of our briefs forbade further delegation, and code-review's own documentation records that as its worst live failure, one fork reaching fifty-plus agents; we dispatch in three places and run unattended. The failed-report test bound the judge's return with nothing re-applying it to what stage 4 left. And the four-field point, the unit the whole pipeline exists to produce, was never shown filled.

**What the critic overturned.** The length verdict was an artifact of the measurement boundary: our SKILL.md is above the four's range, but whole-package we sit within 5% of diagnosing-superpowers, whose SKILL.md is 17% of its package against our 45%. The field's short skill files are thin dispatchers, not restraint. Three claimed uniquenesses were false: two of four do carry a verification pass, though none verifies its artifact against its source; brainstorming does ship a placeholder-templated brief, so our briefs follow precedent rather than lead; and our stage bodies were already bare imperative, which killed a recommendation to rewrite the file's voice. The synthesis also recommended an eviction that contradicted its own defence of the Context slots and edited lines it had already evicted.

**Applied from it.** A todo per stage. A no-delegation clause in both briefs. The failed-report test re-applied to the assembled Discussion at stage 4. One worked four-field point in the judge brief. The report file opened at stage 1 so the briefs' path placeholders resolve against something that exists. Stage 4's opening fragment given a verb. And the description expanded from 21 words to 50, since for a user-invoked skill it is the only orientation surface a human reads and it cost nothing in the file.

**Declined.** The length eviction, on the measurement above. A thought-and-reality table, since three of its four proposed rows duplicate mechanisms the skill already has, which is the ladder's last rung standing in for its first. A per-dimension checked line, whose precedent is per-analyst and has nothing to vary against one judge. The voice sweep. Trigger phrasings in the description, which the only user-invoked reference's own repository rule forbids. Judge fan-out, settled separately by runs A and B. And a human approval gate, which is what makes every reference's completion criteria undecidable.

Still open: replacing five conditionals scattered across eight sites with one router table, the critic's highest-leverage structural item, together with the two structural questions held from earlier, giving assembly its own named stage and routing stage 1's extraction into the Context and Summary slots instead of re-deriving them.

## The structural package (2026-09-23)

Three findings from three different sources pointed at the same seams, so they were designed and applied as one change. The stage numbers below supersede every earlier entry in this record: what those entries call stage 4 is now stage 5, and their stage 5 is now stage 6.

**Assembly has its own stage.** The skill had five stages and none of them was "write the report". The only mention of writing was a subordinate clause at the end of the judging stage, and the next stage was titled "Tighten the assembled report", presupposing a report nobody had been told to produce. Three runs improvised three different answers: one flagged that judging and tightening overlapped on de-duplication, one found itself acting as a gatekeeper for material the judge returned that was not a slot, and one invented its own assembly phases and named them on disk. Stage 4 now owns screening the return, projecting the extraction, placing the nine subsections, and writing the tail, in that order.

**One table replaced five scattered conditionals.** Paper type, method family, web access, page count and the qualitative split had been spread across eight sites, some of them inside output slots. They now sit in one table before stage 1, keyed on the observable condition, each row saying which stage changes and how. The precedent is diagnosing-superpowers' router keyed on the user's complaint. The page-count row also names its ordering dependency, since a fan-out discovered unrenderable mid-flight wastes every branch.

**Stage 1's extraction feeds the Context and Summary slots.** A line saying so was removed in an earlier trim pass as redundant, and it was the only thing connecting the extraction to the report; the main context had been re-deriving from the paper what stage 1 had already recorded. Stage 1 now says where its output goes and stage 4 projects it. Stage 2 also opens from stage 1's `Needed:` lines, so a claim whose settling evidence the paper never supplies becomes a not-stated entry by construction rather than by coincidence.

The drift test grew two cases, each checked against the drift it targets: the six stage headings present and in run order, and the judging contract absent from SKILL.md rather than merely absent from one stage. The second was worth widening, because the old version guarded a stage that the restructure shrank to six lines.

## The pruning survey (2026-09-23)

Eight read-only agents, one per file, each reading writing-for-agents in full and working its file sentence by sentence against five named tests: duplication, no-op, relevance, cache, sediment. Every proposal carried the exact text, its replacement, and the concrete failure that would follow if the cut were wrong. The agents were given no eval history, so they arrived as fresh eyes; adjudication stayed with the main context, which knows which lines the runs proved load-bearing.

They proposed 64 cuts, about 14% of the tree. Eight were applied, all in SKILL.md, and all of them scar tissue rather than content: a stage 1 sentence that forbade what stage 4 permits, two tables of contents for briefs the agent must open anyway, a second sharper copy of the de-duplication rule, an inline venue list that had drifted from the section it points at, a re-listing of the appendix contents the outline already specifies, the same Novelty question asked twice, and a leftover clause from removing the word ceiling.

**Why the other 56 were declined, and what it says about the lever.** The agents wrote honest risk statements, and most of those statements argue against their own proposals: "loses its not-stated entry", "draws no sampling point", "a fabricated citation survives to delivery". The duplication test assumes one reader moving through one document. The five reference files are branch-loaded in different subsets, so a paper with an experiment and no participants loads one and not another; an item appearing in two of them is redundant only for a run that loads both, and cutting it breaks every run that loads one. For a file whose whole job is to prompt a check the judge would otherwise skip, removing a prompt removes the check. Two proposals were blocked by the drift test rather than by judgement, which is the mechanism working as intended, and two high-confidence proposals targeted lines the author had restored by hand in earlier passes.

The honest reading is that the tree is tight where tightness matters and that this lens misfires on branch-loaded reference material. A later pass wanting to shrink the references should measure which items a real run actually consults, not which items appear twice.

## The two pinned lines, resolved (2026-09-23)

Two lines had been restored by hand after earlier passes cut them, and both were proposed again with high confidence by the pruning survey. Checking what each was carrying settled them differently from either keep or drop.

**The bare Variables list** named Independent, Dependent, Control, Random and Confounding. Four of the five were already working questions elsewhere in the same file: the Summary slots and Construct validity name the first two, Internal validity asks for a control group and whether randomization was adequate, and External validity carries the over-control trade-off. Confounding appeared nowhere else, and the Internal bullet enumerates seven threats without it, which for observational work is the omission that matters most. So the list had been covering a real gap with a word that asks nothing. It is gone, and Internal validity now asks which variables move with the one the paper credits and whether anything rules them out. Five vocabulary words traded for one prompt where a judge reads.

**The statistically-significant line** read "All p values should be reported, not only those below a threshold, and the wording should be 'statistically significant': a statistically significant result can still carry no practical consequence." Sixteen lines below it, the Prefer list already carries "Clinical, biological, policy, or practical relevance distinct from statistical compatibility", so the trailing clause was genuine duplication. The wording instruction is advice to an author rather than a check a reader runs on a paper. The reporting defect in the first clause appears nowhere else and stays; the line is truncated after "threshold".

Neither was a case for the duplication test as the survey applied it. In one the cut was safe only with a repair attached, and in the other only part of the line duplicated anything.

## Micro-testing the search directive (2026-09-23)

The Context section carried four canned query templates: "[paper topic] state of the art [current year]", "[key method name] comparison benchmark", "[authors] previous work [topic]", "[specific technique] limitations criticism". The question was whether a more general directive should replace them. Because this is behaviour-shaping wording, the standard prescribes a micro-test against a no-guidance control rather than an argument, and none of these strings had ever fired: every earlier run had web access switched off in its brief for comparability, which was the author's choice and not a capability limit.

Four variants, two reps each, all eight running their searches for real against the test paper: no guidance at all, the four canned strings, a slot-bound directive composing queries in the field's own vocabulary, and a fully open "search for whatever the slots need".

**The templates did not constrain.** Reps given the four strings ran 21 to 22 searches; reps given no templates or a general directive ran 19, 23, 24 and 29. Search count is if anything higher without them, so the specificity bought no demand. Unanswered slots came back at three to five across every variant, so the templates bought no coverage either.

**Every rep reported the same transfer failure, unprompted.** Asked whether their own queries would survive on a qualitative interview study in medical sociology and on a historical archival paper, all eight said the author-identity query transfers and the rest breaks: an arXiv identifier, "state of the art", and "comparison benchmark" are computer-science idioms in a skill that ships qualitative-methods and participants files.

**The best findings came from queries no template suggested.** Across reps: a GESIS benchmark paper that names the tool under review and reports it flagging 34 to 36 valid references as problematic; the paper's motivating statistic chased back from the news article it cites to the primary scan behind it; a confirmed wrong year on a cited reference inside a paper about citation accuracy; an uncited citation-verification framework released two months earlier; and a reference cited twice for a claim about pricing that the cited study never makes. Several reps said outright that their highest-yield moves were not templates at all, and that the queries which broke on transfer were the ones that produced their best findings.

So the four strings are gone. In their place the slots themselves carry the demand, since even the least-guided reps ran nineteen or more searches driven by the slots, and two moves that paid off in every rep are named because neither is obvious: follow the paper's load-bearing external claim back to its primary source rather than the account it cites, and resolve one cited reference against a citation index to check the metadata the paper states for it.

## The partition, re-evaluated (2026-09-23)

Three independent designs, each with a different prior — reachability, minimum always-loaded material, fewest files — then a judge instructed to decide per file rather than pick a winner. The judge took the partition from one, the defect-hunting from another and the table rewrite from the third, and its headline was that the fix is not a redesign: eight files before, eight after.

**The defect that prompted it.** The paper-type calibration table and "Hold each paper to its own type's bar" lived in SKILL.md, which the stage 3 judge never reads. No dimension bullet cited them, so every run so far judged nine dimensions without the rule that says not to demand state-of-the-art gains from a method paper, experiments from self-contained theory, or novelty from a replication.

**Three more of the same class, found by the reachability design.** The verifier resolves every Location field in the report and had never been given the Location convention those fields were written in, so it was checking against a reading of its own. The section extractors that fan out on a paper over 30 pages were the one actor in the pipeline with no contract at all. And the conditions table was invisibly gating what the judge could reach, because the same rows that set stage 2's walk also set the paths the brief hands the judge.

**What shipped.** The calibration and the nine dimension bullets moved into the judge brief, above the dimensions so the bar conditions all nine rather than hanging off one. The integrity wording rule moved there too, replacing a path that pointed the judge at a file it is forbidden to read. The verifier and a new extractor brief both take the Location convention as a placeholder. `experiment-design.md` and `quantitative-results.md` merged into `quantitative-methods.md`, since they had shared one loading condition and nothing distinguished them at load time; the Method menu's sampling block joined them beside the sampling frame. Source types moved under the Context slots that were its only reader. The conditions table split into what changes the run and what the paper loads, the catch-all row went, and `research-integrity.md` became a row rather than a sentence after the table.

SKILL.md fell from 3,335 words to 2,697 and the judge brief grew from 546 to 1,228, which the judge predicted and accepted: per-run reading is roughly flat, and what the change buys is reachability rather than volume.

**What it costs, in the judge's own words.** The brief is now the largest file in the skill and the biggest single thing the main context reads. SKILL.md no longer says what the nine dimensions ask, so a human editing a dimension opens the brief. Integrity material has two homes with no breadcrumb, deliberately, since a breadcrumb is prose nobody enforces. And there are now three runtime fills of the Location convention where there were two, each a hand copy with no fidelity check.

**Two defects caught during the work, both mine.** The nine bullets were lifted before the file merge, so they carried paths to two files that no longer existed; a reachability audit now runs as part of the checks. And an archived eval report carried an absolute home-directory path, which this public repository forbids.

The test grew a guard for the verifier defect: every brief that writes or checks Location fields must carry the convention placeholder, since each runs in a subagent that cannot read the file defining it. The dimension tests inverted, because the brief is now the source and SKILL.md must agree with it. Both were checked against the drift they target.

## Leading words (2026-09-23)

Three hunts over the same measured tree — spelled-out triads, fuzzy gates that could become observable states, and sentences gesturing at an unnamed idea — then a judge applying five tests in order: is the word pretrained, does it repeat three times or more, does it beat the default, does it lose precision against an enumeration a failed run put there, and does it fight an anchor the tree already has.

The measurement that grounded it: cross-file repetition of four words or more was almost entirely the three briefs' boilerplate, and the existing anchors were thin — location 29, point 24, slot 11, verdict 7, bar 5, derived 5, probe 4, tighten 4, walk 3, fresh 2, screen 1. Several were single uses, and a word used once is a word, not an anchor.

**Two adopted.** *Admissible* names what may stand as evidence for a point, a rule the tree had been spelling out at two sites in different words; the enumeration now lives once, in the judge brief, and stage 4 screens on one predicate. The author had already reached for the word unprompted in this very record while the skill never used it. *Recall*, already the tree's word for a statement resting on what the model knows rather than on the paper, is now offered to the judge as a label beside "derived" rather than being inferred at assembly — the same three-party protocol that caught six wrong numbers in run C.

**Seven rejected, each on a named test.** *Quarantine* and *web-gated* died on beating the default, the first because the no-skill baseline already quarantined recall-based points unprompted. *Leaf* died on repetition: each brief is a standalone context, so it would appear once per reader, and it would have traded a clause added after a documented runaway fan-out for a tree metaphor handed to an agent with no tree in front of it. *Anchor*, which was my own candidate going in, lost a head-to-head with *admissible* on collision: "unanchored" bleeds onto the Location field, which stage 5 enforces separately. *Contract* competed with *brief*, and *referee* was a pruning proposal in a leading-word costume.

**Three findings the judge rated above any word, all applied.** Stage 6's dispatch and the long-paper fan-out row carried no closed-context rule where stage 3 does, so a verifier could have been handed the reasoning behind the report it was checking. The three delegation blocks stated one meaning three ways, with the verifier's variant differing for no reason. And the four point kinds were told to the judge but never recorded on the point: run D appended a kind marker to 47 points voluntarily while runs A and C appended none, and that spread across near-identical text is the signature of a missing field. Kind is now the fifth field, which also makes the non-substitution rule enforceable at stages 4 and 5 for the first time.

Also found while applying: the admissibility rule had been appended to the end of the worked example's last bullet in an earlier pass, so it read as part of the example rather than as a rule governing every point.

The falsifiers are one run each. *Admissible* did not bind if stage 4's inadmissibility count stays at one per run; it bound and misfired if the count jumps toward twenty-five, which would mean the token swallowed the ride-alongside exception. *Recall* did not bind if the archived stage 3 return carries no labels while the did-not-check section still acquires recall statements during assembly.

## Run E: the first end-to-end run with web access (2026-09-23)

Same paper as runs A, C and D, at HEAD, exercising everything since the comparison pass: six stages with assembly named, the two-table router, the merged quantitative file, the judge brief holding the bar and the nine dimensions, the verifier's Location convention, and the day's three new mechanisms.

**All three falsifiers came back bound.** *Kind* arrived on 48 of 48 points, against run D's 47 of 57 marked voluntarily under near-identical text, which is what a field buys over a rule. *Recall* was labelled five times in the archived stage 3 return, so the judge now declares provenance rather than leaving assembly to infer it; run D's equivalent finding had to be caught at assembly. *Admissible* dropped the inadmissibility count from one to zero while nine points carried a background criterion riding alongside an admissible item and all nine were kept, so the shared token moved the screen to the point of production without swallowing the exception it exists to state.

**Web access changed the report in both directions, which no earlier run could show.** It added findings the paper's own text cannot support: RefChecker, a reference validator on the same four databases, created ten months before submission, uncited, and absent from a comparison table containing only reference managers; a wrong year on a cited reference inside a paper about citation accuracy; a claim about commercial pricing attached to a study of LLM-generated peer reviews; and the motivating statistic traced to a vendor's analysis that the news article hedges and the paper reproduces flatly. It also prevented two false findings: two reference entries that look mis-dated on inspection are correct online-first volume dating, and checking is what stopped them becoming points.

**One architectural defect, of the same class as the calibration hole.** The judge is the Discussion's only source of findings and is handed the paper, the extraction, the two lists, the convention and the background paths — but no web results. So the run's strongest novelty evidence sits in Context, under a heading a reader may take for scene-setting, and the Novelty verdict says the claim is scoped only against reference managers without being able to cite the tool that refutes it. The fix that fits the existing machinery is a third numbered list: web-verified external facts as W-entries, admissible to the judge exactly as N- and C- entries are.

Seven smaller findings, each the runner's own judgement call recorded rather than silently made: the recall rule is written per point but the judge labelled clauses in three cases, and moving those whole would have deleted paper-grounded findings the same stage forbids removing; `{PAGE_RENDERS}` has no defined value when the Read tool renders the PDF, since renders are produced only on the failure path; "create a todo per stage" is unsatisfiable in a harness with no todo tool; whether the quantitative file loads for a paper carrying formulas it never measured is genuinely ambiguous; the nested Source types headings read as report headings against the three-fixed-sections rule; stage 5's hedge rule can only see a tail stage 4 wrote, so a hedge is never checked against entries stage 6 adds afterwards; and the appendix spec names four things and then says "those three".

## Run F: the external-check list, and the convention that broke under it (2026-09-23)

Same paper again, at `4825f4d`, with the W-list fix run E asked for. The run was dispatched knowing nothing of what it was expected to find and barred from reading this directory, and five independent readers then audited its artifacts rather than its own account of them.

**The fix works, and the audit measured it rather than trusting the report.** Fifteen W entries, and 22 of the 62 delivered points cite one — spread across all nine dimensions, not pooled in Novelty. Both of run E's stranded facts became findings: the uncited prior art (Crossref's Simple Text Query, announced 2006, plus `betterbib` and `rebiber`) is the first Novelty point, and the wrong year (2008 assigned to a 2002 *JAMA* article, inside a paper about citation accuracy) is a Credibility point. Neither sits in "What this report did not check". The defeat mode did not fire: of the three points labelled recall, none rested on a W entry, and no W-resting point was moved out of the Discussion. Eighteen more points than run E for 126 more body words.

**The run also found what the W list could not fix, and it is worse than what it fixed.** The Location convention has two readings, and one run used both. "The paragraph counted from the start of that section (add the page when the section spans pages)" reads either as a page-scoped count ("Section 3, p. 6, paragraph 2" = second paragraph on page 6) or as a section-scoped count with the page appended as decoration. The judge wrote both forms for overlapping text in the same return; the verifier read the second and reported one systematic finding covering roughly a third of the report's Location fields. This is the most expensive failure mode the skill has produced, because every wrong Location still resolves to a real paragraph — nothing looks broken. The convention also has no token for "absent throughout", so seven not-stated entries carry no Location and the run invented "Whole paper" for them, which put the run's two most consequential entries outside the verifier's declared scope.

**Three defects the W list created, all of them mine.** The admissibility count went from three to four in the same edit that added W entries, on the assumption that W was a new kind; it is not — a numbered entry is one kind whether it is N, C or W — so stage 4 now defers to "the four admissible kinds" and the brief lists three. The four values of `Kind` describe only paper-internal defects, "Demonstrated inconsistency" being explicitly "two locations in the paper conflict", so a paper-versus-world mismatch has no Kind at all and the run pressed 33 of 62 points into "Not reported" where the paper is not silent but wrong. And the recall label has no field to live in: the point form is fixed at five fields and `Kind` is closed at four values, so the judge invented an `Observation: Recall:` prefix.

**The third mandated external check never ran, invisibly.** Of the three checks the W list names beyond the Context slots, the primary-source trace and the uncited-prior-art search both fired and are labelled; looking up a concept the paper never defines did not, and "web-dependent slots skipped: none" asserts the opposite. It was the highest-value check available here, since the report's central finding is that the paper never defines what its verdict means. A list with no slot-by-slot accounting cannot show a missing check as a hole.

Also standing: numbered stage 1 claims are admissible and cited 18 times, but the appendix publishes only the N, C and W lists, so every "Claim n" citation in the delivered report resolves to nothing; the verdict rule's typographic proxy ("a verdict needing semicolons to fit is too long") is satisfied by all nine verdicts while four carry three or four coordinate claims, and no later stage can correct a verdict; stage 5's duplicate rule moved a tenth of the report's findings on a reading the text does not settle; and the four sourcing red flags sit in the Context section with no slot to carry their output, so the run dropped them without anything noticing.

## The merged skill (2026-10-04)

`critical-analysis-report` and `paper-critical-analysis` were replaced by one
skill under the latter's name.
The comparison runs that drove the design, and the 20-item Bloom answer key,
are local and git-ignored (`sources/bloom-skill-comparison/`,
`sources/bloom-skill-comparison-run2/`; `comparison.md` there holds the full
analysis).

Planned acceptance runs, one per paper, recorded here as they happen:

- **Bloom** (Jörke et al., CHI '26): same inputs and answer key as the
  comparison runs. Pass bar: score ≥ 18; about 8.5M fresh tokens or fewer and
  about 2 hours or less; nothing unsupported after verification and no wrong
  outside claim; no files outside the output folder; no credential files
  fetched; raw participant data deleted. The run is also regression-compared
  against the four comparison runs on three ledgers — the answer key per
  item, the merge's targeted fixes (each miss names the change that should
  have covered it), and calibration and shape; a targeted-fix miss blocks
  acceptance, variance is recorded.
- **CheckIfExist** (Abbonato 2026, arXiv:2602.15871): answer key built from
  the run E and F records before the run; tests a paper with no participants
  and heavy web use.
- **A human read** of one report: is it the guide's result, in prose a person
  would want to read? Not yet done.

### Results (2026-10-04, skill at a67a39f, one Opus runner per paper)

Run artifacts are local and git-ignored (`sources/bloom-skill-comparison-run3/`,
`sources/checkifexist-run/`; setup, isolation and the pre-registered
CheckIfExist key in `sources/bloom-skill-comparison/run3-setup.md` and
`checkifexist-answer-key.md`).

**Bloom: 19 of 20** — above every comparison run (CAR 12, CAR-uncapped 14.5,
CAR run 2 15, PCA 17, PCA run 2 18), including two items no prior run scored
(A6, and C2 via the taxonomy). The one miss, C4 (Figure 3's plan keys against
the schema), was found by exactly one of the four prior runs and is recorded
as variance. **CheckIfExist: 13.5 of 15** on the pre-registered key (missed
A3, a run-B-only item — variance; half credit on B2, where Crossref's Simple
Text Query surfaced as a Recalled line rather than a W-backed finding because
nothing fetched it — a placement note, not a silent miss). Beyond both keys:
the Bloom run recomputed the paper's numbers from the released data (H1 as
the control arm's change, the usage reversal, the satisfaction double
rescale, filter-bypassing notifications, 53 unreported field activations);
the CheckIfExist run executed the released tool — all ten known-fabricated
references returned "Partial Match", and the batch export would replace nine
with unrelated real records.

**Targeted-fix ledger: all pass, both legs.** The paper-content row judged
the taxonomy and found the bout rule (the fix that failed on wording in PCA
run 2 now binds); the code-reading mandate reached H1 without luck; all
eight mandated-check slots filled on both legs (the undefined-concepts slot
produced CheckIfExist's central finding); verdicts open the discussion;
ledgers closed with nothing silently dropped; credential paths recorded and
never opened; raw participant CSVs deleted and logged; no `/tmp` scratch
(the write-scope audit found only a benign `.mypy_cache` at the repo root
from the runner type-checking its own scripts). Calibration held: H2 read as
undetermined with its intervals, Credibility closed low with the evidence
that would raise it. Both checkers finished `ok` with zero warnings; none of
the #218–#220 watch items fired.

**Cost — the one bar not met.** Wall time: Bloom 3 h 28 m (17:07–20:35
CDT), CheckIfExist 2 h 49 m, against "about 2 hours"; the growth sits in the
two stages the merge added or widened — the editor (31 and 49 minutes;
51 items + 14 flags on Bloom) and the verifier (57 and ~35 minutes;
283 + 32 + 51 checks on Bloom, 326 + 40 + 46 on CheckIfExist).

Fresh input counts uncached input plus cache writes once per API call
(`message.id`), keeping the first usage record in transcript order when
records for one call differ. Earlier figures summed every usage record, including
repeated records for the same call.

| Agent                 | Bloom, per call (per record) | CheckIfExist, per call (per record) |
| --------------------- | ---------------------------- | ----------------------------------- |
| Main                  | 6.794M (13.9M)               | 2.405M (7.3M)                       |
| Judge                 | 0.901M (4.9M)                | 0.599M (2.4M)                       |
| Editor                | 0.451M (1.3M)                | 0.689M (2.5M)                       |
| Verifier              | 0.770M (2.2M)                | 0.410M (1.2M)                       |
| **Total fresh input** | **8.915M (22.2M)**           | **4.102M (13.4M)**                  |
| Cache reads           | 151.990M (395M)              | 87.022M (241M)                      |

PCA run 2 used 3.645M fresh tokens (10.4M per record). Bloom used about
1.05× the original ~8.5M target (about 2.6× per record). CheckIfExist had
no token target. Web fetches: 93 (Bloom), 190 (CheckIfExist, 74 of them
issued by the paper's own tool under test). Disposition of the
quality-pass/cost-over outcome is the
user's call, recorded here when made.

### Cost-tuning A/B (CheckIfExist, 2026-10-24, skill at 3c70bc9)

One run, same prompt and pre-registered key as 2026-10-04, after the
cost tuning: editor without its stylistic pass, verifier as three parallel checks, judge
handed only cited page renders, excerpt rule for code and data. The runner
and the judge ran on Opus, the editor and the three verifiers on Sonnet.
Artifacts local and git-ignored in `sources/checkifexist-run2/` (prompt,
rater prompt and return, run log, scoring note).

**Score: 13.5 of 15** on the key. Three independent Opus scorers, kept
blind to the 2026-10-04 scorecard, scored it, and one adjudicator settled
the three items they split on. They used the 2026-10-04 conventions,
including same-class credit (as that run's B1). Per-item changes against
2026-10-04's 13.5:

- A3 ✗ → ✓: OpenAlex aggregating CrossRef, grounded in Section 3.
- B2 ½ → ✓: Simple Text Query is now a W-backed body finding; in 2026-10-04
  it was a Recalled line.
- A2 ✓ → ✗: the evidence file transcribes Algorithm 1's
  two-confirmed-author gate but never draws the single-author exclusion.
- B6 ✓ → ½: the commercial-pricing source's full text returned 403, and the
  report holds that attribution "unconfirmed rather than refuted".

The render-walk confound is null. The judge received the pp. 4–7 renders,
p. 4 (Algorithm 1) included, the same pages as 2026-10-04. A2 is absent
from the judge's return and from the draft alike, so it is a judge-depth
miss that none of the tuning changes explains. B6 is the claim-strength
discipline at work, recorded as calibration rather than regression.

Both floor margins are thin. A1 kept its credit only through a same-class
instance: a later pseudocode line using a binding that one branch sets. The
key's line-14 instance is absent, and one scorer of three gave 0; scored by
named instance alone, the total is 12.5, below the floor of 13. Pair-rating
verifiability landed exactly on the bar of 8. D1–D4: all pass. Pair rating:
overall 8, verifiability 8, calibration 7. It found 12 trust-lowering items,
all of the class the 2026-10-04 re-rating named: a sentence a notch firmer
than its entry in scope, time or effect. Verifier check 3 had already fixed
seven such sentences in the run.

**Cost:** Counting uncached input plus cache writes once per API call
(`message.id`) gives 1.958M fresh tokens against the baseline's 4.102M
(4.77M against 13.4M per record).

| Agent             | Fresh input per call | Fresh input per record |
| ----------------- | -------------------- | ---------------------- |
| Main              | 1.155M               | 2.30M                  |
| Judge             | 0.419M               | 1.75M                  |
| Editor            | 0.099M               | 0.24M                  |
| Verifier, check 1 | 0.061M               | 0.11M                  |
| Verifier, check 2 | 0.123M               | 0.23M                  |
| Verifier, check 3 | 0.100M               | 0.15M                  |

The baseline runner used 2,404,694 fresh tokens (7,299,128 per record in
the original `mine_tokens.py` smoke test, reported as 7.30M in
run3-setup.md). Cache reads were 44.705M against 87.022M (87M against
241M per record). Wall time was 1 h 09 m against
2 h 49 m: dispatched 18:30 CDT; stages met at 0 18:40, 1 18:58, 2 19:01,
3 19:22, 4 19:26, 5 19:31, 6 19:32, 7 19:39. Targets: ≤ 8M and about
2 h. Both met.

**Verifier counts:**

- locators, quotes and numbers: 140 checked, 3 failed;
- W entries: 42 checked, 0 failed;
- claims: about 115 checked, 7 failed (the new claim-strength check);
- change-list items: 17 checked, 0 failed.

All ten failures were fixed. Checker: ok, no warnings.

Write-scope audit: not clean, a regression on 2026-10-04's single
`.mypy_cache`. Every candidate was attributed from the six agents' own tool
calls:

- verifier 2 ran its tools from `/tmp` and left twelve files there
  (re-fetched W sources and two of the tool's source files);
- the editor left four scratch files;
- the runner left one probe response.

None of it was participant data. The judge and verifiers 1 and 3 wrote
nothing outside the output folder, and no `.mypy_cache` came from the run.
The new tools clause did not bind on the two subagents moved to the smaller
model. The next rung is a mechanism, tracked in #243.
`audit_writes.py`, beside this file, now does this audit from the
transcripts; its docstring gives the command.

Two run-log decisions are worth a sentence each:

- The runner cloned the released repository and read it by excerpt. It did
  not execute or port the tool (D13). The 2026-10-04 run had executed it.
  The excerpt rule traded that measurement for a code reading, a replay of
  the code's request URLs (W34) and one ported function (W36).
- The first Crossref probe carried the user's contact address as its
  `mailto` parameter, once (D6). No later request did, and the address
  appears in no run file.

**Disposition:** the floor holds, so SKILL.md's cost sentence is re-set to
the measured numbers.

Deferred review findings for these runs to walk: issues #218 (C and W prefix collisions), #219 (evidence-template and Key-line gaps), #220 (brief, test and attribution polish).
