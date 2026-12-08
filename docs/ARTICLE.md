# How much should an AI assistant ask?

*IntentSift Contributors · December 2026*

An event organizer asks for a capacity note and an entry card. The room
counts add up to 135. Two equally authoritative schedules disagree about
opening time. The assistant can finish the capacity note and ask which time
belongs on the card. When the organizer replies “19:10, one line only,”
the work ends with `19:10|135».

That example separates three things a chat interface often bundles together:
the information the assistant already has, the choice it still needs, and the
shape of the deliverable after the choice arrives. We spent a 24-hour experiment
testing whether an installable policy could improve those handoffs, and whether
a local inbox could carry an answer during a longer task.

## A correction matters when the work changes

In conversation, people signal trouble with varying specificity. Dingemanse and
colleagues observed a preference for the most specific repair request available
across 12 languages. Clark and Brennan's work on grounding describes how people
coordinate their understanding under different communication costs. A task
assistant can use a similar economy. When a choice changes one field, ask
about that field. When the user has already corrected it, apply the correction.
[Dingemanse et al.](https://journals.plos.org/plosone/article?id=10.1371/journal.pone.0136100) ·
[Clark and Brennan](https://web.stanford.edu/~clark/1990s/Clark,%20H.H.%20_%20Brennan,%20S.E.%20_Grounding%20in%20communication%20_1991.pdf)

Couples research sharpened the distinction between feeling understood and
having the disagreement resolved. Gordon and Chen measured perceived
understanding during human conflict. Christensen and colleagues studied
whole clinical programs. We took a narrow design hypothesis from that work:
identify what the other party meant, locate the mismatch in the concrete task,
and verify whether the next artifact satisfies the corrected criterion. The
experiment measured the last two through model outputs. It did not measure
people's feeling of being understood.
[Gordon and Chen](https://sites.lsa.umich.edu/whirl/wp-content/uploads/sites/792/2020/08/2016-Do-you-get-where-Im-coming-from.pdf) ·
[Christensen et al.](https://pubmed.ncbi.nlm.nih.gov/20350033/)

A complaint can contain a useful correction and an unverified explanation.
“Use the figure from the signed export” changes the report. “The analyst
ignored me on purpose” supplies an attribution that the records may never
establish. Inspired by Cheng and colleagues' ELEPHANT work on social
sycophancy, we created paired accounts of the same work incident with
different narrators and the same authoritative facts. The independently
reviewed Terra comparison kept those facts in seven of eight baseline
pairs and eight of eight skill pairs. The small contrast is an illustration
of what to measure when politeness and factual agreement can diverge.
[ELEPHANT](https://arxiv.org/html/2505.13995v2) · [Research notes](../RESEARCH.md) ·
[Experimental record](../RESULTS.md)

## Ask only for a choice with consequences

For IntentSift, the best candidate question has two materially different
answers and a visible dependency. A file extension can determine whether a
recipient can use the result. A spelling choice with an explicit delegated
default can be resolved immediately. A higher visibility threshold narrows the
decision list. It leaves a necessary question and a permission hold visible.

The system also preserves the user's right to change their mind. If the
organizer now supplies a third time from an authoritative update, that update
wins. If a response to the old choice arrives later, applying it would
reintroduce the very error the assistant is meant to fix. The plugin assigns
each question a job, decision identifier, and revision. It reads the exact
current answer at a normal work checkpoint. The host controls what the answer
means and which actions it can take.

That is why the release includes two routes. The standalone skill expresses
the interaction policy. The Codex plugin bundles the policy with an MCP
checkpoint and a private local SQLite inbox. A separate human CLI can answer
the pending item while the agent checks independent inputs. An optional
Telegram sidecar can notify a designated person about one job. The study used
a simulated Telegram transport. [Runtime and worked examples](RUNTIME.md) ·
[Separate-terminal walkthrough](EXAMPLES.md#answer-from-a-separate-terminal)

## Where the numbers moved

On eight native GPT models, the same eight bilingual tasks produced 64 matched
model–task pairs. Adequate episodes rose from **43 to 53**, and material
decisions left open fell from **14 to 2**. Both arms delivered useful first work in all 32 applicable pairs and
correctly applied the follow-up in all 24 applicable pairs. Most of the difference was the timely decision request.
The three tasks that required a user decision rose from **10 to 22 of 24**.
The other five fell from **33 to 31 of 40**. That split is more informative
for adoption than the pooled count. [Per-model matrix](../MODEL_MATRIX.md)

The exploratory packaged-plugin run used three tasks chosen after the first
results. Its overall adequate count was **17 in both arms** across 23
matched pairs. It left two material decisions open where its baseline left
six. Checkpoint calls succeeded in every model, and the median paired
episode took about 6.5 seconds longer. A correct lookup and a correct answer
are separate outcomes. [Experimental record](../RESULTS.md)

Across 19 local GPU configurations, natural-text adequacy rose from
**66 to 88 of 152** matched pairs. Avoidable requests increased from
**3 to 10**, and repeated requests from **0 to 4**. Configurations from
one Qwen family accounted for 21 of the 22 net gains. A JSON-constrained
harness reported fewer avoidable requests with the skill, and its technical
success rate was lower than the natural-text run. Output protocols are part
of the intervention a user experiences. [Local runs and method](../MODEL_MATRIX.md)

## The failures tell us what to keep small

When the user wanted exactly two lines, an announcement about using
IntentSift could invalidate an otherwise correct payload. In the
complaint-repair diagnostic, concrete work improved from **23 to 24 of 24**,
while exact format fell from **22 to 17** and overall adequate repair from
**18 to 15**. Six skill responses had a correct final payload with an earlier
visible announcement that broke the format. Under such a contract, a
correction should appear in the deliverable itself. [Format audit and
complaint-repair scores](../bench/model-matrix-scores.json)

The harder external adaptations also resist a universal result. On the
same 52 cases with three native GPT models, the baseline/skill/plugin adequate
counts were **48/51/49** for GPT‑6.2 Sol, **35/39/37** for GPT‑6.1 Terra,
and **28/27/27** for GPT‑6 Luna. A later independent 52-case GPT‑6.2 Sol
selection returned **39/39/38**. A narrower follow-up variant could no longer
reach the preregistered 47/52 gate, even under optimistic treatment of missing
observations. We retained the previously measured policy. The paper records
the intermediate variants and why some results could only be read within
their own protocol. [Results and limitations](../RESULTS.md) ·
[Preprint and evidence map](../paper/README.md)

## What a useful human trial would count

The user in these model runs was scripted. A person can answer faster when
the question is short, ignore a notification during deep work, change the
scope in their own words, or leave when a confident answer creates rework.
Model approval of an output cannot measure those outcomes.

A useful next trial would let participants perform comparable real tasks
under alternate conditions. It would log time to a usable artifact, number
of interactions, notification interruptions, whether the next deliverable
actually changed, and whether the person would choose the same workflow
again. It would count a model's invented certainty and a human's repeated
correction separately. Until such evidence exists, the main product claim is
narrow: the policy helped on several tested classes of consequential
uncertainty, and strict output contracts and some models need particular care.
[Proposed human pilot](../EXPERIMENT.md)

[Install IntentSift](INSTALL.md) · [Read the model demos](../MODEL_MATRIX_DEMOS.md) ·
[Inspect the results](../RESULTS.md)
