# Explaining a household device with an analogy

## What we want to know

Does explaining a household device with an analogy, rather than literally, change how many of its ideas people can retell? Visitors to our energy-advice desk nod at the explanation and then cannot repeat it, so the retelling is what we care about.

H1: people retell more ideas after a text with an analogy than after a literal one. Desk Study C (internal report, table 4) found that difference for other devices, and H1 is tested against a null of equal numbers. Does the analogy change the reading time? We predict nothing there, because that report timed nobody. Those two are our only questions. We expect no interaction, because the report's difference was the same for tenants and owners.

## Approval and data

On 12 October our ethics committee confirmed that its standing approval for reading studies covers this study, because it involves only adults and everyday topics.

The retellings are sound-recorded, because counting the ideas needs the exact words, and signed consent forms hold names because the committee requires a signature. Only the two of us, Ines and Marek, can open either. Both are destroyed one year after the report, when its last checks are over. The web page's log holds a participant number and no name, and it is kept and opened under the same rules.

## Design

A one-factor, two-level within-subjects design is enough, because no interaction is expected. Each person gets both kinds of text, because memory for a text differs far more between people than we expect the texts to. The analogy text compares the device with something from daily life throughout; the literal text gives the same twelve ideas with no comparison. Those are the two kinds in Desk Study C and in the leaflets we hand out, so the contrast can show an effect and matters in practice. What carries over from the first text is practice at retelling, and that helps both kinds equally. Nobody is given one kind only, so there is no between-subjects variable.

Each person reads about two devices, a heat pump and an induction hob, one with an analogy and one without. A shuffled deck with equal numbers of four cards (which kind comes first, with which device) sets the order, so neither practice nor a device favours a kind. Interest in the topic, tiredness and time of day are left to chance, so that the sample is an ordinary one.

## The texts

A language model writes the four texts, so that both kinds have the same writer: Larch 2, release 2.1, on our own server. The prompts are saved in materials/prompts.md and the settings in materials/settings.json. We will read all four for typing errors and wrong facts before the first session.

## What we measure

Ideas retold is the number of a text's twelve ideas that a person says aloud in the two minutes after reading it, taken from the recording. It stands for what they took in, because the text is gone by then. Ines counts the ideas with the scoring guide of Desk Study C, which says when a wording counts as an idea. When she counted ten of that study's recordings again a month later, she got the same numbers. Marek counts some of the recordings too, and we will report Cohen's kappa between the two of them.

Reading time is the seconds from opening a text to a tap on Done, logged by the web page. It stands for the effort of reading, because people may take as long as they like, and on test visits it agreed with a stopwatch. Both are ratio measures and will be reported together.

## Sessions

A session takes 30 minutes from welcome to debriefing: 6 for welcome and consent, 8 for each text with its retelling, 3 to change texts and 5 for debriefing. That is as short as one text of each kind allows, and it fits our 45-minute room slots.

Two desk volunteers pilot the session to refine the wording of the retelling instruction. Their data will not be reported, because they know the devices.

## Participants

We recruit adults aged 18 or over who have never been advised at our desk, both asked on the sign-up form: the approval covers adults only, and someone we advised has heard an explanation already. Nobody is chosen for memory.
