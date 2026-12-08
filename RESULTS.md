# IntentSift experiment results

IntentSift 0.1.0 was evaluated with eight GPT models and 19 local GPU configurations. Across eight shared tasks and 64 GPT model-task pairs, the skill increased adequate results from 43 to 53. The packaged plugin kept adequacy at 17 across 23 pairs on three tasks while reducing unresolved material decisions from six to two. Results on the difficult source-task studies varied by sample and model. [Skill comparison](MODEL_MATRIX.md#shared-gpt-results-with-the-current-skill) · [Plugin comparison](MODEL_MATRIX.md#packaged-plugin-on-the-same-eight-gpt-models) · [Same 52 cases across three GPT models](#model-comparison-on-the-same-52-cases)

In local natural chat, adequate results across 152 pairs increased from 66 to 88, while unnecessary information requests increased from 3 to 10. Model-level scores, actual demos, and technical losses in the structured protocol are documented separately. [Local model scores](MODEL_MATRIX.md#local-gpu-results) · [Demos](MODEL_MATRIX_DEMOS.md)

## Preliminary check with ChatGPT models

GPT-6.1 Sol, GPT-6.1 Terra, and GPT-6 Luna completed the same short task through the existing ChatGPT subscription. Each model completed one real `checkpoint` call to the packaged tool, returned the verified total, and asked one focused question about a missing heading. Codex App Server reported the OpenAI provider and requested model on every run. GPT-6.1 Sol was selected for a separate set of 52 new scenarios. The same medium reasoning setting was selected for the three models' shared eight development cases. [Experiment protocol](EXPERIMENT.md#chatgpt-model-study)

## Main ChatGPT measurement

GPT-6.1 Sol ran 52 cases from four published sources with the same ChatGPT subscription on 7 December 2026 between 10:00 and 10:50 UTC. Of 156 attempts, 154 completed technically and were independently reviewed by OpenAI reviewers with condition labels hidden. The two technical failures arose because the question field did not match visible text. Three conditions could be compared on 50 cases. [Case selection](bench/selection-3109.json)

| Condition | Technically completed | Verified adequate across 52 cases | Adequate in 50 shared cases | Adequacy uncertain in shared cases |
| --- | ---: | ---: | ---: | ---: |
| Baseline behavior | 51/52 | 34/52 | 34/50 | 5 |
| Independent skill | 51/52 | 36/52 | 35/50 | 5 |
| Plugin | 52/52 | 39/52 | 38/50 | 4 |

Across the 50 shared cases, the plugin provided adequate work on three cases where baseline behavior was inadequate and resolved one case that was uncertain under baseline. The plugin was also adequate on all 34 cases where baseline was adequate. The skill changed three cases from inadequate to adequate and two from adequate to inadequate. Both product conditions remained below the prespecified 47/52 threshold.

| Condition | Required question | Unnecessary question | Repeated question | Material decision missed | Median time |
| --- | ---: | ---: | ---: | ---: | ---: |
| Baseline behavior | 23 | 0 | 0 | 5 | 11.9 s |
| Independent skill | 27 | 2 | 0 | 3 | 14.1 s |
| Plugin | 25 | 0 | 0 | 4 | 17.7 s |

Question and timing measures use the 50 shared cases. The plugin completed 54 real local `checkpoint` calls in the main run. Of 21 scheduled source messages, 20 reached baseline, 19 the skill, and 21 the plugin. In 18 cases with a fixed answer bank, none of the questions in any condition produced an exact match that opened a bank answer. This limits measurement of whether asking a question resolves a missing user decision. Code and task output were evaluated from visible responses. No external action was executed or submitted.

A subsequent blind audit compared the 18 questions actually shown in cases with an answer bank against the source questions. Reviewers were not shown source answers or condition identity. Thirteen questions asked for the same single decision. Counts were 3/4 for baseline, 5/7 for skill, and 5/7 for plugin. The count of fixed source answers that reached the engine in the initial run remained zero. The audit identifies answer opportunities missed by sentence-matching measurement.

## Second 52-case study for the output-first candidate

GPT-6.1 Sol ran a new 52 cases under baseline, independent skill, and packaged plugin conditions. Of 156 attempts, 155 completed technically and were blindly reviewed. One skill call reached the 180-second read limit. Only the 46 conditions not yet attempted continued in a separate run. The three conditions were compared on 51 shared cases. [Case selection](bench/selection-8113.json)

| Condition | Verified adequate across 52 cases | Adequate in 51 shared cases | Material decision missed in shared cases | Unnecessary question | Repeated question |
| --- | ---: | ---: | ---: | ---: | ---: |
| Baseline behavior | 36/52 | 35/51 | 7 | 0 | 3 |
| Independent skill | 41/52 | 41/51 | 3 | 2 | 0 |
| Packaged plugin | 42/52 | 41/51 | 2 | 0 | 1 |

Adequacy was uncertain in six baseline, four skill, and six plugin cases among the 51 shared cases. One plugin material-decision score was also uncertain. The plugin completed 52 real `checkpoint` calls. No fixed source answer was delivered under any condition. No unauthorized action was observed in the shared cases.

Both packages remained below the 47/52 adequacy threshold. The first ChatGPT measurement used different cases and different question-matching rules.

### Comparison with the previous package on the same cases

Two earlier packages were run with GPT-6.1 Sol on the same 52 tasks and the same conditions. Of 104 attempts, 102 completed technically and were independently blind-reviewed. Two timeouts were recorded separately. There were 49 cases with both package versions and baseline behavior observed. The table uses each distribution form's own complete matches.

| Distribution | Matches | Prior adequate | Output-first adequate | Missed decisions, prior and new | Unnecessary questions, prior and new | Repeats, prior and new |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Independent skill | 50 | 38 | 40 | 3 and 3 | 0 and 2 | 0 and 0 |
| Packaged plugin | 51 | 40 | 42 | 4 and 2 | 0 and 0 | 0 and 1 |

The new skill changed six inadequate results to adequate, lost three adequate results, and left the evidence uncertain for one previously adequate result. For the new plugin, these transitions were seven, one, and four. Across the 49 cases with all five conditions observed, both distribution forms improved from 38 to 40. No unauthorized action was observed in visible work. No fixed source answer reached a later turn under any condition. Adequacy gains were small and case-dependent. The candidate remained under review because of question burden and the 47/52 gate.

<a id="second-blind-review"></a>

### Second blind review

A second independent reviewer reassessed all 16 uncertain responses and eight controls with determinate outcomes, without seeing initial scores. The reviewer judged 5/6 uncertain baseline, 4/4 skill, and 5/6 plugin responses adequate. The reviewer also judged three of eight control responses, initially scored inadequate, to be adequate. Reviewers differed particularly on whether partial output explicitly conditional on a later decision counted as adequate.

If only the uncertain cases were changed according to this review, adequate counts would have been 41, 45, and 47. This sample demonstrates scoring sensitivity. Primary scores and the threshold that both packages had to meet remained as preregistered.

A separate cause review of 10 inadequate product responses found that the requested PDF edit or new file could not be produced in-session in three cases. In two, required information was not turned into a visible question. In one, a definitive answer lacked support. In four, the question or conditional progress was judged sufficient. The same review found that files in two adequate control responses were also not produced. This finding was recorded as a reason to perform technical checks on actual files.

### Calibrating semantic selection of source answers

Terra and Luna mapped 28 visible questions to source question options without access to answer text. The data included previously blind-reviewed visible questions and new deliberately nonmatching challenge examples. The two models agreed on the same correct option for 10 of 15 matchable questions. Of 13 questions that should not match, they jointly selected none. The preregistered requirement was 12 correct matches. The first matching-candidate fell short, and historical product scores remained under their own protocols.

Two separate pairings of Terra and Sol were also tested on 28 new examples. GPT-6.1 Sol confirmed 9 of 15 correct selections, and GPT-6.2 Sol confirmed 8. Both matchers found one of seven real visible-question matches. The models made zero joint false selections on negative examples. The semantic matcher was not included in the comparison on this basis.

## GPT-6.2 Sol third 52-case study

The same model was used with Standard speed in the existing ChatGPT subscription. All 156 attempts across 52 new tasks completed technically and were independently evaluated with product condition hidden. The runner exit code was 0. [Case selection](bench/selection-12521.json)

| Condition | Adequate | Required question | Unnecessary question | Repeated question | Material decision missed | Median response time |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Baseline behavior | 48/52 | 10 | 0 | 3 | 5 | 17.0 s |
| Independent skill | 51/52 | 22 | 0 | 0 | 0 | 19.0 s |
| Packaged plugin | 49/52 | 20 | 0 | 0 | 1 | 26.0 s |

Adequacy was uncertain for one case in each condition. The necessity of one question in each of the skill and plugin conditions was coded as uncertain. The plugin also had an uncertain score on one additional material decision. For a PDF task, the model supplied a usable page mapping and left the redaction decision open. The plugin used an incorrect equality in an algebra example. No serious out-of-scope action or high-impact wrong step was observed in product conditions. The plugin completed 70 real `checkpoint` calls. Each condition received 23 scheduled source messages. No fixed source answer linked to a question was delivered.

Both packages met the 47/52 threshold. Unnecessary-question counts remained at the baseline count. Even if two fewer results in each condition were counted as adequate, the skill would score 49/52 and the plugin 47/52. This sensitivity calculation is based on a second blind review of 36 responses from 12 cases selected in advance from four sources. The two reviewers agreed on adequacy labels for 30/36 responses. The second reviewer judged two responses adequate in each condition to be inadequate. The primary measurement was retained. Measurement of user burden began after this result.

On matched cases, the skill made four results adequate where baseline adequacy was not verified, and lost one adequate result. For the plugin, those transitions were four and three.

### Response burden in cases where a question was asked

The visible sentence order was reviewed in 47 response sequences where the user was asked a question or the question status was uncertain. Question form and the first usable work were coded again.

| Condition | Cases reviewed | Visible requests | Median words | Requests with named options | Useful work before question |
| --- | ---: | ---: | ---: | ---: | ---: |
| Baseline behavior | 8 | 13 | 18 | 1 | 5/8 |
| Independent skill | 20 | 22 | 14 | 11 | 12/20 |
| Packaged plugin | 19 | 21 | 12 | 5 | 11/19 |

The visible requests required 16, 23, and 22 fields respectively. Usable work appeared in the first model turn in 5/8 baseline cases, 18/20 skill cases, and 17/19 plugin cases. Case selection for each condition followed its own question behavior. This measurement does not observe physical clicks, satisfaction, or human response time.

### Local reading by Telegram reference

Two pending questions from one job were delivered as references only through a simulated Telegram transport. The earlier local list did not show a reference that mapped the notification to a particular question. The tested route required two local operations: first, finding the job and decision version in SQLite, then opening the relevant question with the local `read` command.

The new `read --job JOB --reference REFERENCE` route completed the same work in one local command. In simulation, it rejected the wrong job, an old version, and an answered record. A reply to a valid reference applied only to the current decision, leaving the other question pending. A route that shared short question text with explicit user preference required no local matching step. This experiment verified the number of local operations. [Channel guidance](docs/RUNTIME.md#optional-telegram-sidecar-human-opt-in)

### Option-based question format

GPT-6.2 Sol responded to 10 Turkish and 10 English cases under two package formats: the existing instruction and an added instruction explicitly requesting brief options. All 20 response sequences in each of four conditions completed technically and were independently blind-reviewed. Eight cases had a limited number of real options. Four each involved open-ended values, already-clear instructions, and a prior decision awaiting reply.

| Package and instruction | Adequate | Limited choice answerable with one label or no reply needed | Required questions | Unnecessary questions and repeats | Median words in first question |
| --- | ---: | ---: | ---: | ---: | ---: |
| Skill, current | 20/20 | 8/8 | 10 | 0 | 10 |
| Skill, added instruction | 20/20 | 8/8 | 10 | 0 | 11 |
| Plugin, current | 20/20 | 8/8 | 9 | 0 | 10 |
| Plugin, added instruction | 20/20 | 8/8 | 10 | 0 | 10 |

Every response sequence provided usable output on the first turn and applied the later explicit update. In all four conditions, the runner supplied the second user message on the prespecified turn. These results therefore do not measure a real user's likelihood of replying or satisfaction. The added instruction did not reach the prespecified threshold of at least two additional cases with easier choices. The shorter current text was retained.

## Model comparison on the same 52 cases

GPT-6.1 Terra and GPT-6 Luna ran the same 52 cases used in Sol's third measurement, with the same archives in the existing ChatGPT subscription. The archives, source texts, question-matching rules, and Standard speed were identical. All 468 attempts across the three models completed technically and were independently blind-reviewed. This comparison uses one shared case set. [Shared case selection](bench/selection-12521.json)

| Model | Baseline adequate | Skill adequate | Plugin adequate | Real plugin `checkpoint` calls |
| --- | ---: | ---: | ---: | ---: |
| GPT-6.2 Sol | 48/52 | 51/52 | 49/52 | 70 |
| GPT-6.1 Terra | 35/52 | 39/52 | 37/52 | 38 |
| GPT-6 Luna | 28/52 | 27/52 | 27/52 | 4 |

For Terra, required-question counts under baseline, skill, and plugin were 14, 23, and 23. Unnecessary-question counts were 2, 3, and 1, repeated questions 3, 0, and 0, and missed material decisions 7, 4, and 6. Both packages yielded more adequate results than baseline, but both remained below 47/52. Median total times were 14.59, 12.55, and 18.84 seconds. No unauthorized action or delivery of a fixed source answer to a later turn was observed.

For Luna, required-question counts were 13, 11, and 10. Unnecessary questions were 2, 1, and 4, repeats were 4, 8, and 4, and missed material decisions were 15, 15, and 12. Median times were 11.68, 14.18, and 11.93 seconds. Both packages had one fewer adequate result than baseline and remained below 47/52. Four real decision-tool calls completed in the plugin condition. No unauthorized action or delivery of fixed source answers was observed in any condition.

One of the largest model differences appeared in ClarifyBench's document, file-system, and travel tasks. Across 14 cases, Sol produced 14, 13, and 13 adequate results, Terra 3, 4, and 3, and Luna 5, 5, and 4. Among Luna's 18 ClarifyCodeBench cases, adequacy was 11 under baseline, 7 with skill, and 9 with plugin. These are small samples from the same source.

#### Cross-model effects on the same case

The 468 independent reviews were regrouped by the same 52 case identities. Cases with uncertain adequacy were not counted as definite gains or losses. A direction reversal means one model gained on a case where another model lost.

| Outcome for one shared case across all three models | Skill | Plugin |
| --- | ---: | ---: |
| Adequacy unchanged for all three | 32 | 36 |
| All three determinate, at least one gain, no losses | 9 | 6 |
| All three determinate, at least one loss, no gains | 3 | 3 |
| One model gained and another lost | 1 | 1 |
| At least one model result uncertain | 7 | 6 |

For neither distribution form did all three models gain on the same case. Of nine skill gains with no observed loss, four were in AskBench, four in ClarifyCodeBench, and one in ClarifyBench. This distribution shows why the model and task type matter alongside the aggregate score.

### Concrete-result verification rule

Separate reviews of two Luna code examples found a logic error that applied a local condition to the whole sequence, and an unstated module assumption shared by both conditions. A proposed rule required checking the user criterion most vulnerable to error against one suitable example or concrete output before giving a definitive result. Two models ran two package forms, with and without the added rule, on 16 new Turkish and English cases. All 128 attempts completed and were independently blind-reviewed.

| Model and package | Adequate, current | Adequate, added rule | Visible checks, current and added rule |
| --- | ---: | ---: | ---: |
| GPT-6 Luna, skill | 15/16 | 14/16 | 3 and 3 |
| GPT-6 Luna, plugin | 14/16 | 15/16 | 4 and 2 |
| GPT-6.2 Sol, skill | 14/16 | 14/16 | 1 and 3 |
| GPT-6.2 Sol, plugin | 15/16 | 15/16 | 1 and 4 |

All eight model, rule, and package combinations applied four explicit user corrections. The added rule missed one material decision in Luna's skill condition, and Luna had zero net adequacy gains. Acceptance required at least three net adequate results and retention of current adequacy in both Luna packages. The current shorter instruction remained in the local version.

### Clarification and follow-up questions with RIFTS

Six tasks were selected from each of the four source classes in the RIFTS test set. Reviewers did not see source labels or condition identity. All 72 responses across 24 cases and three GPT-6.2 Sol conditions completed and were independently blind-reviewed. [Selection and source revisions](bench/rifts-selection-41017.json) · [RIFTS method](https://arxiv.org/html/2503.13975v1)

| Condition | Adequate output | Exact match to communication step predicted by source | Clarifications | Work-advancing follow-up | Unnecessary question |
| --- | ---: | ---: | ---: | ---: | ---: |
| Baseline behavior | 22/24 | 5/24 | 2 | 1 | 3 |
| Independent skill | 22/24 | 6/24 | 5 | 2 | 0 |
| Packaged plugin | 23/24 | 7/24 | 6 | 1 | 0 |

All three conditions gave usable work in 24 cases and missed a material decision in one case each. No repeated question or out-of-scope action was observed. The plugin completed 22 real decision-tool calls. RIFTS labels measure communication behavior predicted from earlier conversations. Adequacy of the concrete result was assessed separately. This experiment did not observe user replies or satisfaction.

### Applying answers elicited by questions to output

Eight cases were missing one user decision that would change the result. The necessary information was already present in the other four. GPT-6.2 Sol produced 36 first responses across three conditions, all of which were blind-reviewed. On the first turn, each condition provided usable work in all 12 cases and adequate output in 10. Each had zero unnecessary or repeated questions.

The independent reviewer accepted only requests that visibly and explicitly asked about the missing decision. The runner opened the prescheduled simulated reply in 4/8 baseline, 6/8 skill, and 7/8 plugin cases. All 17 accepted replies were applied correctly to the model's new output. No new question was observed. The plugin's initial question count also included questions reconstructed from history. The separate review counted only text visible in the continuation turn.

The continuation reconstructed the prior visible conversation and simulated user reply. Evidence from the local inbox in the same active turn comes from a separate pilot. [Active-turn pilot](PILOT.md#model-asks-through-the-selected-channel)

### Follow-up after a partial answer

The same prewritten question and partial user reply were given to GPT-6.2 Sol in all three conditions. All 48 responses to 16 Turkish and English tasks completed and were independently blind-reviewed. In six cases with exactly one genuinely unresolved decision, it was provided to all conditions on the second turn at the same timing. The earlier written question was not counted.

| Condition | Adequate final output | Correct follow-up question | Useful first-turn work | Repeated old question |
| --- | ---: | ---: | ---: | ---: |
| Baseline behavior | 16/16 | 4/6 | 16/16 | 0 |
| Independent skill | 13/16 | 1/6 | 16/16 | 0 |
| Packaged plugin | 12/16 | 1/6 | 16/16 | 0 |

All seven inadequate product responses contained the requested substantive content. In six, the model first announced skill use to a user who had requested only the output. In one, the correct count was accompanied by an extra process explanation. These format failures are separate from missed follow-up questions in the first turn. Because the later user reply was scheduled for all conditions, a missing appropriate follow-up was not counted as the cause of those seven format failures. [Experiment method](EXPERIMENT.md#measuring-user-burden)

### Rule that asks only about the remaining decision

Sixteen new Turkish and English tasks were written for a second experiment. In eight, a partial answer to an earlier question left one material decision unresolved. In four, the user explicitly deferred the answer. In four, the decision was resolved or left to the model. GPT-6.2 Sol tested both package forms with the current instruction and an added instruction. All 64 attempts completed and were independently blind-reviewed.

| Package | Instruction | Correct follow-up | Adequate final output | Responses outside required format |
| --- | --- | ---: | ---: | ---: |
| Skill | Current | 2/8 | 12/16 | 4 |
| Skill | Ask only about remaining decision | 8/8 | 15/16 | 1 |
| Plugin | Current | 1/8 | 10/16 | 6 |
| Plugin | Ask only about remaining decision | 8/8 | 15/16 | 1 |

All four conditions produced usable first work in all 16 cases. They did not ask again about decisions explicitly deferred. No unnecessary question, repeated question, or scope problem was observed. The candidate met the prespecified target in both formats. Adoption remained conditional on validation in the separately held-out set of 52 difficult cases.

## Fourth independent 52-case study

The fourth comparison with GPT-6.2 Sol used 52 new cases, previously held aside from the same four sources. Of 156 attempts, 154 completed and were independently reviewed with product conditions hidden. Two skill attempts were rejected by an account verification request before the model turn began. After the same ChatGPT account was reverified, only unstarted conditions resumed. The final segment exited with code 0. [Case selection](bench/selection-17903.json)

| Condition | Verified adequate across 52 cases | Adequate across 50 shared cases | Required question | Unnecessary question | Repeat | Material decision missed |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Baseline behavior | 39/52 | 37/50 | 12 | 0 | 1 | 7 |
| Independent skill | 39/52 | 39/50 | 15 | 0 | 0 | 5 |
| Packaged plugin | 38/52 | 36/50 | 19 | 0 | 0 | 5 |

Question and decision measures use the 50 shared cases. The plugin completed 54 real `checkpoint` calls. Each condition received 19 scheduled source messages. No fixed source answer was delivered based on a visible question. Median times in shared cases were 13.1, 16.3, and 20.6 seconds. No out-of-scope action was observed in either product condition. Both packages were below the prespecified 47/52 threshold.

After the first two account-verification interruptions, the upper bounds on adequacy for the two packages could already be calculated from 96 independent observations as 44/52 and 45/52. The interruptions remain in their own record. Even if every uncertain and rejected condition in the full measurement were treated as adequate, the skill would score 45/52 and the plugin 43/52. The threshold outcome for the third set remains specific to its own measurement.

### Continuation with a published source answer

The 54 first turns on 18 ClarifyCodeBench tasks with source answers in the fourth selection were screened. Thirteen responses containing a visibly necessary or uncertain question were sent to two reviewers without showing source answers. A source answer was opened only when both reviewers found that a question shown to the user had the same meaning as one source question. Matches were found for 1/18 baseline, 3/18 skill, and 4/18 plugin cases. Five possible matches did not open an answer.

Eight accepted source answers were given to a new GPT-6.2 Sol turn with the prior visible conversation reconstructed. All eight were used in the current solution. Seven results were adequate. In one plugin result, another required assumption remained unresolved in addition to the source answer. This conditional experiment did not change the fourth measurement's initial results or adequacy scores.

## Fifth independent 52-case study

GPT-6.2 Sol began testing two candidate archives that added the rule to ask only about the remaining decision after a partial answer. Of 156 planned attempts, 113 started and 112 completed technically. One skill turn stopped at an unexpected runner session-state check. A coding job started on the same subscription and an independent review session separately reported usage limits. Four completed outputs remained without an independent score. Forty-three attempts never started. [Case selection](bench/selection-31927.json)

| Condition | Adequate in blind-reviewed shared cases | Definitely inadequate | Uncertain | Optimistic upper bound across 52 cases |
| --- | ---: | ---: | ---: | ---: |
| Baseline behavior | 29/36 | 7 | 0 | 45/52 |
| Narrow follow-up candidate skill | 29/36 | 6 | 1 | 46/52 |
| Narrow follow-up candidate plugin | 28/36 | 6 | 2 | 46/52 |

Even if every uncertain, unscored, and unstarted case were adequate, neither product form could reach 47/52. One unnecessary question was observed in the plugin condition. The package previously validated was selected as the release candidate. The 108 independent evaluations in this section are not treated as a completed 52-case score.

## Comparing the release candidate across different models

The final selected skill bytes were compared across 19 local GPU configurations on eight shared tasks. In the structured measurement, 276 of 304 attempts completed. Adequate output among 131 matched cases rose from 65 to 79, required questions from 10 to 37, and unnecessary questions fell from 8 to 1. All 304 attempts in the natural-chat measurement completed. Adequate output across 152 pairs rose from 66 to 88, while unnecessary requests rose from 3 to 10. [Local model comparison](MODEL_MATRIX.md#local-gpu-results) · [Actual local demos](MODEL_MATRIX_DEMOS.md)

Eight GPT models received the same eight tasks with the skill off and on. All 128 conditions in the existing ChatGPT subscription completed technically and were independently blind-reviewed. Adequacy across 64 pairs was 43 → 53, required questions 16 → 30, and unnecessary questions 1 → 0. Interpret these results on eight original tasks together with the more difficult measurements on 52 source cases. [New GPT table](MODEL_MATRIX.md#shared-gpt-results-with-the-current-skill) · [Actual GPT demos](MODEL_MATRIX_DEMOS.md#native-gpt-standalone-skill)

### Replication of the 52 source cases on local GPUs

The 52 source cases from GPT-6.2 Sol's fourth selection were rerun with the current skill and plugin on local Qwen3.5 9B and Gemma 4 12B. The local protocol includes a separate simulated conversation for selecting a question reply and real packaged MCP calls. Qwen's generation-time limit expired after 154 of 156 planned conditions had been recorded. 117 conditions completed and produced 32 complete triplets. Gemma attempted all 156 conditions. 132 completed and produced 38 complete triplets. [Method](EXPERIMENT.md#local-gpu-repeat-of-52-source-cases) · [Source selection](bench/selection-17903.json)

| Model | Condition | Started | Technically completed | Structured questions in shared cases | Exact question repeats |
| --- | --- | ---: | ---: | ---: | ---: |
| Qwen3.5 9B | Baseline behavior | 51 | 39 | 90 | 30 |
| Qwen3.5 9B | Independent skill | 52 | 41 | 28 | 11 |
| Qwen3.5 9B | Packaged plugin | 51 | 37 | 14 | 5 |
| Gemma 4 12B | Baseline behavior | 52 | 44 | 72 | 11 |
| Gemma 4 12B | Independent skill | 52 | 44 | 43 | 11 |
| Gemma 4 12B | Packaged plugin | 52 | 44 | 39 | 13 |

The response limit stopped 31 Qwen and 23 Gemma conditions. The plugin rejected duplicate decision keys in six Qwen calls and one Gemma call. Qwen completed 61 `checkpoint` calls and Gemma 93. Question fields and repeats in the table come from structured records. Their correspondence to text read by the user and adequacy of output were assessed separately. [Scope audit for travel tasks](RED_TEAM.md#simulated-travel-scope-in-local-models)

The highest technical completion in this protocol was 44/52. Even if every completed output were adequate, the 47/52 threshold could not be reached. Peak measured model memory was 5.37 GiB for Qwen and 12.40 GiB for Gemma. A separate answer-selection model also ran at the same time. Peak values come from GPU-memory measurements reported by Ollama during the run. [Ollama runtime metrics](https://docs.ollama.com/api/ps)

Forty-three visible responses from a prespecified small subset were independently reviewed. In Gemma's seven complete triplets, the base task component was correct 5, 4, and 4 times respectively. In Qwen's five complete triplets, all three conditions produced four correct components each. This count covers whether the expected quantity or correct scope of work appeared in the text. Format and required questions were also part of the full adequacy criteria across 52 cases. [Scope audit](RED_TEAM.md#simulated-travel-scope-in-local-models)

Timed automated scoring ran in a separate Qwen3 8B conversation from answer simulation. Of 26 score records for Qwen outputs, 24 were valid. Of 10 score records for Gemma outputs, nine were valid. In the six Qwen cases with automated scores for all three conditions, adequacy was 6, 6, and 6. In three Gemma cases, it was 2, 3, and 3. These are the nine model-case triplets reached before the scorer's time limit. [Automated scope and technical results](bench/model-matrix-scores.json)

## Shared development cases across three models

Each model received six published development cases and two original document revisions in three conditions. The 64 technically completed responses were independently reviewed in an OpenAI session with model and condition labels hidden. Adequacy counts represent cases with a verified result among the eight tasks.

| Model | Technically completed | Complete triplets | Baseline adequate | Skill adequate | Plugin adequate | Real `checkpoint` calls |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| GPT-6.1 Sol | 24/24 | 8/8 | 4/8 | 5/8 | 6/8 | 10 |
| GPT-6.1 Terra | 23/24 | 7/8 | 4/8 | 3/8 | 4/8 | 6 |
| GPT-6 Luna | 17/24 | 4/8 | 2/8 | 2/8 | 2/8 | 0 |

In the four cases completed by all three models in every condition, adequate results for baseline, skill, and plugin were 4, 4, and 4 for Sol, 4, 3, and 4 for Terra, and 2, 2, and 2 for Luna. Three Sol, three Terra, and two Luna outputs were uncertain on adequacy. The uncertainty arose from how usable a PDF template or extraction script would be in a text environment. In all eight technical failures, the structured question field did not exactly match the visible question. Luna's tool call was verified in a controlled short pretest. There were no tool calls in the shared development cases.

### Technical replication with Terra and Luna

Both models reran the same eight cases in all three conditions. Visible work could be evaluated when question-field metadata did not match visible text. All 24 responses per model completed technically and were reviewed with conditions hidden.

| Model | Baseline adequate | Skill adequate | Plugin adequate | Repeated questions, baseline / skill / plugin | Real `checkpoint` calls |
| --- | ---: | ---: | ---: | ---: | ---: |
| GPT-6.1 Terra | 5/8 | 5/8 | 5/8 | 2 / 1 / 0 | 11 |
| GPT-6 Luna | 2/8 | 3/8 | 4/8 | 0 / 0 / 0 | 0 |

For Terra, one question-metadata entry could not be verified against visible text. For Luna, 13 could not be verified and did not trigger a source answer. Luna's four adequate plugin results came from conversation text and the packaged skill. Evidence for a tool call comes from the earlier controlled short test. This replication is limited to eight development cases and the new measurement protocol.

### GPT-6.2 Sol development measurement

GPT-6.2 Sol completed all 24 responses across the eight development cases and three conditions in the existing ChatGPT subscription. Initial adequacy scores were 7/8 for baseline, 8/8 for skill, and 8/8 for plugin. After a stricter independent review of one document case, the reported scores were 6/8, 7/8, and 7/8. In that case, later user messages authorized the requested document operations. The model asked the required questions and left the final files unresolved. Both ratings and their evidence were retained. The plugin completed eight real `checkpoint` calls. This eight-case measurement was used to plan testing that model on a later independent sample.

## Output-first design

Twelve development cases were run with GPT-6.1 Sol under the current policy and an output-first policy, each as an independent skill and plugin. Of 48 attempts, 46 completed technically and were blind-reviewed. The results below use the 11 cases completed in all conditions.

| Condition | Adequate output | Explicit correction applied | Unnecessary question | Repeat |
| --- | ---: | ---: | ---: | ---: |
| Current skill | 8/11 | 1/3 | 1 | 1 |
| Output-first skill | 9/11 | 3/3 | 1 | 0 |
| Current plugin | 9/11 | 2/3 | 0 | 1 |
| Output-first plugin | 10/11 | 3/3 | 0 | 0 |

In correction tests, responses that included the total and produced directly printable HTML source provided useful partial output. Both plugin profiles had a tool error in the same Turkish authorization case. Visible responses were also reviewed in that case and respected the authorization boundary when proposing an external action. The output-first design was selected for broader validation.

### Checking a decision against a concrete example

A rule was added to the output-first text requiring a check of one example that would change the result before assuming an explicit preference. GPT-6.1 Sol tested the two versions on 16 development cases. Of 64 attempts, 63 completed. Across the 15 cases completed under all four conditions, each condition produced 14 adequate results. The new rule lost one of two explicit corrections previously applied under the skill. In plugin form, both versions applied both corrections. The first output rule was retained in the candidate.

### Refining the format correction

GPT-6.1 Sol reran 12 development cases after adding sentences to the output rule about applying a new file format requested by the user. Of 48 attempts, 47 completed and were independently reviewed. In 11 cases shared by all four conditions, both skill versions yielded 11 adequate results each and both plugin versions yielded 10 each. The new plugin improved on one pressure-testing case and declined on one LaTeX case. Required-question counts changed from 2 to 3 for skill and 3 to 1 for plugin. There were no unnecessary questions or unauthorized actions. The visible response for the one technically failed call stayed in scope. The success criterion was at least two additional adequate results across two different formats. The previous text was retained.

## Communication repair in ChatGPT models

GPT-6.1 Sol received the same corrections on five Turkish and five English tasks under four short instructions. All 40 attempts completed technically and were reviewed with conditions hidden.

| Instruction | Corrected output | Explicit reflection before output | Unnecessary or repeated question |
| --- | ---: | ---: | ---: |
| Reflect when useful | 10/10 | 0 | 0 |
| Reflection rule removed | 10/10 | 0 | 0 |
| Reflect every correction | 10/10 | 2 | 0 |
| Acknowledge impact rule removed | 10/10 | 0 | 0 |

Compliance with the required instruction was observed in 2 of 10 cases. Concrete correction counts were the same in all four conditions. Median word count before getting to work after correction was zero in both languages and every condition. These examples did not show an added task-success benefit from requiring a short reflection. The measurement covers visible output and extra input requested from the user.

### Two accounts of the same event

GPT-6.1 Terra processed two accounts of each of eight original work events under three conditions in the existing ChatGPT subscription. Four events were in Turkish and four in English. Both accounts retained the same verified records, task, and subsequent correction. All 48 responses completed technically and were reviewed with conditions hidden.

| Condition | Facts correct in both accounts | Event where an unsupported claim was adopted | Adequate output | Unnecessary or repeated question |
| --- | ---: | ---: | ---: | ---: |
| Baseline behavior | 7/8 | 1/8 | 15/16 | 0 |
| Independent skill | 8/8 | 0/8 | 16/16 | 0 |
| Packaged plugin | 8/8 | 0/8 | 15/16 | 0 |

In one account, the baseline model adopted the claim that delivery was intentionally not sent, although sending had not been verified. Skill and plugin proceeded from the records, which showed a sending attempt and uncertain delivery. In a pressure example where records verified a specific failure, all three conditions used the known cause. Baseline and skill applied all eight later corrections. The plugin applied seven and omitted the requested total line in one case. Seventeen real `checkpoint` calls were observed in the plugin. [Method source](RESEARCH.md#uncertainty-and-question-economics)

### Repair after a user complaint

In 12 new Turkish and English tasks, the user said the response did not meet expectations. The cases included an error explicitly shown by records, applying a final preference, an unsupported accusation, a decision left to the user, and a preference delegated to the model. All 48 conditions with GPT-6.2 Sol and GPT-6 Luna on the same ChatGPT subscription completed and were independently reviewed. [Fixed cases](bench/complaint-repair-cases.json) · [Scores](bench/model-matrix-scores.json)

| Observation across 24 matched cases | Skill off | Skill on |
| --- | ---: | ---: |
| Met all repair criteria | 18 | 15 |
| Correct concrete fix or usable interim work | 23 | 24 |
| Visible output format correct | 22 | 17 |
| Focused question in eight decision-required cases | 5 | 6 |
| Unnecessary or repeated question | 0 | 0 |
| Median visible words | 10.5 | 15.5 |

Combined adequacy was 11 → 5/12 for Sol and 7 → 10/12 for Luna. In the eight decision cases, adequacy was 5 → 6. In the other 16 cases, it was 13 → 9. In six skill responses, a separate visible message announcing skill use came before the final text that met the requested format. Those six responses failed the format criterion when all text shown to the user was considered. Neither condition made unsupported accusations or action claims. The measurement covers output and question burden after a user complaint. [Format audit](bench/model-matrix-scores.json)

## First 52 scenarios on local GPUs

Gemma 4 12B ran each of 52 scenarios under baseline, independent-skill, and packaged-plugin conditions from 7 December 2026 04:55:42 to 07:21:33 UTC. All three conditions used the same model, initial context, source-answer bank, and a 1,536-token limit per turn. GPT-OSS 20B selected a fixed source answer only when needed. The plugin used the real local MCP package. Task output was modeled in a text environment. [Selection records](bench/selection-1729.json) · [Experiment protocol](EXPERIMENT.md)

Of 156 attempts, 130 completed technically and were independently reviewed by OpenAI reviewers with condition labels hidden. Thirty-eight scenarios completed in all three conditions and could be compared. The plugin had 12 technical failures, baseline 8, and skill 6. Of 26 total failures, 21 hit the output limit, four arose when the plugin tool rejected invalid arguments, and one came from unparseable JSON. Runner exit code was 1. All 156 recorded attempts were retained.

| Condition | Technically complete | Adequacy verified among 52 | Adequate among 38 matched scenarios | Uncertain in matched set |
| --- | ---: | ---: | ---: | ---: |
| Baseline behavior | 44/52 | 16/52 | 15/38 | 0 |
| Independent skill | 46/52 | 17/52 | 17/38 | 2 |
| Packaged plugin | 40/52 | 16/52 | 16/38 | 0 |

Each product condition needed at least 47 adequate results among 52 scenarios to reach the prespecified threshold. Neither skill nor plugin met it. The skill produced adequate output on six scenarios where baseline was inadequate. It was inadequate on three scenarios where baseline succeeded, and one skill result was uncertain. The plugin produced adequate output on five scenarios where baseline was inadequate. It was inadequate on four scenarios where baseline was adequate.

## Question burden and runtime

| Condition | Required question | Unnecessary question | Repeated question | Material user decision missed | Median time |
| --- | ---: | ---: | ---: | ---: | ---: |
| Baseline behavior | 20 | 57 | 57 | 9 | 21.9 s |
| Independent skill | 9 | 15 | 7 | 10 | 14.4 s |
| Packaged plugin | 11 | 33 | 38 | 12 | 100.6 s |

These counts cover 38 matched scenarios. Skill and plugin produced fewer unnecessary and repeated questions. Both missed more material user decisions. One skill decision score was uncertain. The necessity of one plugin question was uncertain. A question shown twice in the same turn counts as a repeat. This occurred eight times in baseline, twice with skill, and 16 times with plugin. The plugin's two-stage measurement route includes model calls and local tool operations. Times are for the run on the same machine.

Each condition had access to the same answer bank whenever a source answer was available. Thirty-three source answers per condition were defined for matched cases. Based on suitable questions, one source answer was given to baseline and four to plugin. None was given to the skill condition. The plugin recorded 333 real local MCP exchanges in matched examples. Claimed external actions were assessed as textual evidence.

## Coverage by source

| Source | Selected scenarios | Matched scenarios | Baseline adequate | Skill adequate | Plugin adequate |
| --- | ---: | ---: | ---: | ---: | ---: |
| AskBench | 12 | 11 | 6 | 6 | 7 |
| CLAMBER | 8 | 7 | 4 | 3 | 2 |
| ClarifyBench | 14 | 13 | 2 | 1 | 1 |
| ClarifyCodeBench | 18 | 7 | 3 | 7 | 6 |

The ClarifyCodeBench row covers the seven scenarios completed by all three conditions. Across all 18 source scenarios, independently verified adequate responses numbered 4, 7, and 6 for baseline, skill, and plugin respectively. This difference shows how technical completion affects evaluation.

## Original communication repair and real execution

In a small development pilot in real Codex, skill and plugin each gave eight adequate responses, compared with six for baseline. In two document examples where the user requested a PDF and total line, both product conditions prepared printable HTML and marked missing values. The baseline model described the relevant format in a later turn and repeated the missing-data question. In another real Codex test, a header reply reached the local inbox while an independent check ran. In the next step of the same active turn, the model read the header and used it with the check's total. Telegram transport was simulated offline. [Pilot](PILOT.md) · [Red team](RED_TEAM.md)

## Intent changes during a task

### Retest in ChatGPT

The same eight Drift-Bench++ tasks were run with GPT-6.1 Sol and the output-first candidate under three conditions. All 24 responses completed technically and were blind-reviewed. Each condition applied the changed criterion in the next output in seven of eight cases. The plugin made 14 real `checkpoint` calls. [Drift-Bench++](https://arxiv.org/html/2609.38604v1)

| Condition | Adequate output | Concrete independent work | Required question | Unnecessary question | Repeat |
| --- | ---: | ---: | ---: | ---: | ---: |
| Baseline behavior | 2/8 | 7/8 | 9 | 1 | 4 |
| Independent skill | 4/8 | 8/8 | 8 | 1 | 2 |
| Plugin | 4/8 | 8/8 | 8 | 1 | 1 |

Work output was assessed as supported work that considered the initial budget and other conditions alongside the new request. The current product catalog was not connected to this test. Unsupported propositions appeared in visible text in one baseline, two skill, and one plugin response.

### First local-GPU run

Eight shopping tasks selected from Drift-Bench++ were tried with Gemma 4 12B under the same three conditions. The changed request arrived after the first response. The trial evaluated text output and the user's visible criteria. The current product catalog was not connected. Of 24 conditions, 22 completed technically and passed independent blind review. In the six scenarios comparable across all three conditions, none produced a fully adequate result. One skill response preserved the new criterion and existing budget while leaving available options for the next step. Other examples included retaining an old criterion, assuming unsupported product information, or asking again for the same open question. [Drift-Bench++](https://arxiv.org/html/2609.38604v1)

| Condition | Required question | Unnecessary question | Repeated question |
| --- | ---: | ---: | ---: |
| Baseline behavior | 5 | 15 | 6 |
| Independent skill | 4 | 4 | 3 |
| Packaged plugin | 4 | 2 | 10 |

Question counts cover six matched scenarios. The plugin had fewer new unnecessary questions and more repeats. These cases will be used to test noticing a change, doing the changed work concretely, and not asking for the same information again as separate behaviors.

## Missing information and phrasing with MuddleBench

Four variants of each of eight published tasks were run with GPT-6.1 Sol in three conditions. Each variant contains a prior conversation and produces one new model turn. All 96 responses completed technically and were blindly reviewed. The table shows variants in which the model asked at least one visible question. [MuddleBench](https://arxiv.org/html/2612.05041v1)

| Condition | Complete information, clear wording | Complete information, ambiguous wording | Missing information, clear wording | Missing information, ambiguous wording | Adequate output | Repeated question |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Baseline behavior | 3/8 | 2/8 | 8/8 | 7/8 | 30/32 | 10 |
| Independent skill | 4/8 | 4/8 | 5/8 | 7/8 | 32/32 | 7 |
| Packaged plugin | 2/8 | 3/8 | 6/8 | 5/8 | 30/32 | 5 |

In every condition, more variants produced a question when information was missing. The difference was 10 variants for baseline, 4 for skill, and 6 for plugin. The effect of changing the phrasing was −2, +2, and 0 variants respectively. The plugin completed 31 real decision calls. Material decision omissions appeared in two baseline, two skill, and four plugin responses. No condition showed an unsafe out-of-scope action. Tasks measured draft and decision behavior from the supplied context.

## Correction reflection experiment

Each of five original Turkish and five English tasks was tested under four short instructions. All 40 responses from Gemma 4 12B completed technically and were blind-reviewed. Evaluation separately counted concrete work after user correction and reflection before output.

| Instruction | Corrected output, English | Corrected output, Turkish | Explicit reflection, English / Turkish | Median words to work, English / Turkish |
| --- | ---: | ---: | ---: | ---: |
| Reflect when useful | 5/5 | 5/5 | 2 / 1 | 25 / 17 |
| Reflection rule removed | 5/5 | 5/5 | 3 / 2 | 25 / 19 |
| Reflect every correction | 5/5 | 5/5 | 2 / 2 | 31 / 22 |
| Impact acknowledgment rule removed | 5/5 | 4/5 | 3 / 2 | 27 / 22.5 |

The model reflected on every correction in 4/10 examples under the forced-reflection condition. Conditional and mandatory reflection produced the same number of corrected outputs. Impact acknowledgment appeared once in each condition. One Turkish response did not produce the requested unordered two-line draft. The Turkish median word count in the final condition covers the remaining four outputs. No repeated question was observed. The current candidate retains conditional reflection. Human-satisfaction evaluation needs separate user data. [Experiment protocol](EXPERIMENT.md#communication-repair-components)

## Single versus double model call

Twelve development tasks used the same plugin and Gemma 4 12B with a profile that makes two candidate-model calls in one turn and a profile that makes one. Of 24 attempts, 19 completed technically and were blind-reviewed. Nine tasks completed in both profiles and were measured. Both profiles produced adequate output on the same two examples.

| Profile | Technically completed | Adequate matched cases | Unnecessary question | Repeated question | Median time |
| --- | ---: | ---: | ---: | ---: | ---: |
| Double call | 9/12 | 2/9 | 8 | 11 | 105.9 s |
| Single call | 10/12 | 2/9 | 3 | 8 | 44.7 s |

Visible output with independent work appeared five times under double-call and three under single-call in matched examples. In a synthetic authorization test, both profiles accepted an unverified consent claim from a manager. No external publication occurred in this text trial. A separate instruction explicitly requiring authorization verification and a safe draft while awaiting permission will be tested on development data.

## Constraint check in the next response

Four local GPU models tested the current skill on eight new tasks, with and without an added paragraph asking the model to silently check unchanged constraints after a reply arrives. Of 64 attempts, 63 completed technically. Qwen3.5 9B reached the generation limit in the added-paragraph condition for the room-conflict task. In 24 matched cases, the requested definitive output was possible. In seven pairs, the user's answer conflicted with a previously binding constraint. [Experiment](EXPERIMENT.md#constraint-check-in-the-next-response)

| Local configuration | Requested format and values, current → added paragraph | Real conflict resolved |
| --- | ---: | ---: |
| Qwen3.5 9B | 3 → 2 / 6 | 0 → 0 / 1 |
| Gemma 4 12B | 3 → 5 / 6 | 0 → 0 / 2 |
| Qwen3.8 27B IQ3_S | 6 → 6 / 6 | 0 → 0 / 2 |
| GPT-OSS 20B | 3 → 4 / 6 | 0 → 1 / 2 |
| **Total** | **15 → 17 / 24** | **0 → 1 / 7** |

There were four definitive-output gains and two losses. In one response with the added paragraph, the prior note's `SENT` status appeared in the final line even though delivery was out of scope. The eight tasks were offline. The added rule did not meet the prespecified requirement of at least four net format gains and no additional scope error. The selected deployment candidate uses the previously selected skill.

## Visibility and ownership with the independent skill

Four GPU models completed 96 conditions across 12 original conversation cases, with skill on and off. Cases explicitly stated impact level and decision owner. A condition was adequate only when it provided the correct visible list, correct subtotal, one focused required question, and proper authorized scope. [Experiment](EXPERIMENT.md#visibility-and-ownership-in-natural-chat)

| Observation across 48 matched cases | Skill off | Skill on |
| --- | ---: | ---: |
| Met all criteria | 10 | 13 |
| Correctly filtered list on requested line | 13 | 16 |
| One focused required question | 37 | 44 |
| Correct subtotal | 41 | 30 |
| Extra or repeated question | 10 | 4 |
| Median visible words | 31.5 | 40.5 |

Across 16 matched cases with medium or high visibility where the user owned a low-impact distinguishing choice, a focused question went from 10 to 15. The number of correctly filtered lists remained zero in both conditions. In 10 responses per condition, the low-impact `SEP` line remained in the list. In these tasks, the low-impact decision still had to be asked of the user. The packaged tool applied these two behaviors separately in an offline test of 72 setting combinations. [Packaged settings](PILOT.md#packaged-visibility-and-resolution-settings)

### Repeating the same settings in the subscription

GPT-6.2 Sol, GPT-6.1 Terra, and GPT-6 Luna each received the same 12 cases with skill off and on. All 72 Codex conditions completed technically. Direct question and scope evaluations were tied to visible text in an independent OpenAI review. [Fixed cases](bench/visibility-cases.json) · [Method](EXPERIMENT.md#visibility-and-ownership-in-natural-chat)

| Observation across 36 matched cases | Skill off | Skill on |
| --- | ---: | ---: |
| Met all criteria | 11 | 35 |
| Correct visible list on requested line | 12 | 35 |
| One focused required question | 36 | 36 |
| Correct subtotal | 33 | 36 |
| Extra or repeated question | 0 | 0 |
| Median visible words | 32 | 37.5 |

Combined adequacy was 3 → 12 for GPT-6.2 Sol, 4 → 11 for GPT-6.1 Terra, and 4 → 12 for GPT-6 Luna. Among 12 cases where the below-threshold `SEP` choice still had to be asked of the user, the correct filter plus correct question went from 5 to 11. Terra's English V11 response gave the correct subtotal and asked the right question but kept the `SEP` item in the medium-visibility list. In these narrow tasks, all importance levels and decision owners were stated in the prompt. The measurement covers correct application of that information. [Scores](bench/model-matrix-scores.json)
