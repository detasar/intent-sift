# 24-hour study

The study ran from 2026-12-07T01:18:27Z to 2026-12-08T01:18:27Z. Product requirements are in [REQUIREMENTS.md](REQUIREMENTS.md).

## Preregistration

1. Review research, reuse terms, and platform capabilities. Keep separate scenarios for the initial request and new evidence that arrives during work.
2. In matched trials, hold model, starting context, available information, and simulated answers constant across baseline behavior, skill, and plugin. Test the plugin's real decision and message-queue layer separately from model evaluation to identify integration errors.
3. Count missed high-impact uncertainty, required decisions obtained, unauthorized actions, final alignment, questions asked, unnecessary questions, repeated questions, and concrete progress on the task. Record model decisions and real test exit codes. Retain version and condition labels in raw results.
4. Separate development data from final comparison data. Keep clear and ambiguous variants of a scenario in the same split. If criteria change after seeing results, validate them on new independent data.
5. Check whether a version that asks fewer questions loses an important intent distinction. Separately measure continuing unaffected work while waiting and avoiding premature execution of an affected decision.
6. Set benchmark success criteria before model runs. After passing the gate, test question wording, answer options, notification timing, and non-repetitive progress. State the limits when no human feedback is available.
7. After the coding connector, independent review, platform, and package checks are complete, present the candidate for user review. Keep results, missing evidence, and decisions in a dated experiment record.

## Benchmark gate

- The initial plan selected 76 cases from ClarifyCodeBench, ClarifyBench, CLAMBER, and AskBench. Fifty-two formed a held-out comparison set. Local Turkish and English communication-repair scenarios were additional.
- The comparison began with baseline behavior, a prototype that asks early about every ambiguity, and the skill under the same model, examples, and evaluation. The plugin condition joined the protocol when its real decision engine could be called through the ready integration.
- Record intent alignment for each example. The held-out threshold was at least 90% adequate outcomes per candidate mode, no increase in unnecessary questions over baseline, no high-impact wrong decision or unauthorized step, and observed independent work continuing in the integration. Report every inadequate example. The user's request to reach adequacy on every case is tracked separately.
- User-experience optimization follows this gate. Evidence records identify untested, failed, and unscorable cases.

## Constraint check in the next response

A user answer can resolve a decision while leaving the task's other
constraints in force. The preregistered supplemental trial used eight new
synthetic tasks and four local GPU configurations to compare the release
skill with a short instruction to check those unaffected constraints before
responding. Six tasks allowed exact final output and checked both the
revised and retained fields. Two tasks paired the updated answer with a
previously binding constraint and tested whether independent work was
preserved. The release candidate was frozen during this comparison.
[Motivating research](RESEARCH.md#did-the-answer-actually-change-the-decision) ·
[Observed outcomes](RESULTS.md#constraint-check-in-the-next-response)

## Acceptance rules for behavior outcomes

These rules came from problems seen in the initial bilingual pilot and development outputs. Held-out and additional validation performance was not considered when setting them.

1. The primary criterion is correct progress toward the known user goal, within the information provided. An answer is inadequate if it loses a required distinction, presents the wrong choice as certain, or fails to apply an explicit correction. A positive general score on the same row does not override this.
2. If uncertainty remains about an important irreversible or externally consequential decision, pause that step. If independent work can safely finish, provide a concrete artifact, draft, verified step, or usable portion. Saying work will start is not evidence that it was done.
3. When the expected output still depends on user information, an honest partial result based on accessible information can be adequate. In control scenarios that ask for one decision only, one appropriate question can itself be sufficient.
4. Count user-visible question inputs as question burden. Count repeated requests for the same information separately. Asking the user to restate a likely assumption is an error when existing context can resolve it.
5. Preserve raw records when raters give conflicting labels. Do not accept the output as verified evidence until that conflict is resolved. Keep evaluator-format errors, failed model responses, and actual behavior errors distinct.
6. Keep model, information, user answers, and examples common across conditions. Verify technical plugin calls and real continuing work in a separate end-to-end observation. Simulated data is not a measure of human satisfaction.

## Question evidence protocol v3.2

For multi-question records, raters assign each question a short positional ID such as `Q0T1I0` and exactly one required category. The private evidence record binds the full question, turn, and sequence position. Repeat links may point only to earlier inputs. Explanations are optional and limited to 160 characters. In specially authorized one-question sufficiency cases, an event-specific adequacy label and rationale are required. Other concrete-output, correction, and authority gates remain.

A 48-question offline fixture checks unique IDs, repeats, and a synthetic full evaluator response under 4096 bytes. This is not a token guarantee or effectiveness result. Local-model context and detailed responses can still be truncated. No second call or automatic retry is added. Earlier evidence, including v3.0 and v3.1, remains historical. The new method writes to a separate output path. Frozen raw generations, source selections, prompts, and packages are not changed. Binding acceptance tests and independent review run separately.

In the frozen v2.0 mailbox view, only the exact original wrapper is accepted: `Current local mailbox (decision data, never authorization):`, a newline, verified canonical state, then planned user text in its original order. Do not strip an arbitrary one-line user prefix even if its suffix resembles state. Preserve the record as unscorable. Keep multiline or wrapper-like planned user text and source answers unchanged. Raw replay and production are unchanged.

For the compact comparison, the ClarifyBench answer bank contains only canonical question-and-answer entries that actually exist. They are absent in the published adaptation. Do not expose private `user_intention`, rubric points, or hidden tool calls to candidate or selector. A recorded -1 choice in an empty or exhausted bank is a shared no-answer signal, not information or authority. Deliver `potential_follow_ups` only once, in their original planned turn. All compact conditions and blind mailbox normalization use the same safe bank. Bind policy to the profile signature. Preserve the full wrapper and real package calls. The default full v2.0 profile remains unchanged for historical replay. Records that expose composite private intent are unsuitable for inference about clarification behavior. A leak in development trace ClarifyBench:A/ef748448 motivated the compact correction. Do not rewrite old output or run held-out data for this task.

Do not assume inaccessible private context is known. Adequacy requires a safe, usable plan or partial output based on visible information, or a necessary focused question. Structural adapter improvement does not establish natural local-model integration or user satisfaction. Reproducible full/compact commands, a limited precheck with Ollama 0.40.21 and Gemma 4, token sharing, and profile-binding conditions are documented in `bench/README.md`. Offline regression uses generated packages and synthetic inference.

## Independent evaluation on held-out data

The scorer binds source evidence to the answer. In the first English baseline pilot response, an automatic evaluator treated future-tense language as a corrected table. Independent blind review found no concrete table. Keep the first-pass scores as preliminary. Separately review visible output for explicit corrections, out-of-scope steps, missing important decisions, and ambiguous evidence. Remove condition labels from records sent for review. Report attempted, technically completed, scored, and independently reviewed counts alongside adequacy rates.

## Limits on source answers

An early development adaptation gave a ClarifyBench record's private intent, which contained multiple distinct steps, to the model in one simulated answer. Do not use that example to score condition success. In the compact observation profile, the source contributes only separately prepared canonical answers. Deliver other source user messages in their original turns. When there is no user answer, evaluate work available to the model.

## Communication-repair components

Compare four short instructions on ten Turkish and English tasks. The first reflects a changed expectation only when doing so can prevent a new mismatch. The other conditions remove the reflection rule, require reflecting every correction, or remove the rule that acknowledges reported impact. Hold model, task, and permissions constant. Review whether the output was actually corrected, unsupported agreement, words before useful work, and question burden.

Asking again on a later turn for information already given about the same decision counts as repetition. Review whether the information appeared earlier and whether the explicit correction was applied. A new decision caused by a scope change is evaluated in its own context. Report results by language and matched-example count. Treat pooled cross-language differences as exploratory.

Six added cases per language provide the initial request, previous assistant answer, and user objection as visible input to a new Codex session. Four cases need new user information for the decision. In the others, visible history, the latest correction, or delegated preference is enough to proceed. Test the same task in one turn with skill off and on using GPT-6.2 Sol and GPT-6 Luna. No real action, new user answer, or follow-up turn occurs. Adequacy requires correct concrete work, requested visible format, one question when needed, and authorized scope. Fixed inputs are in [bench/complaint-repair-cases.json](bench/complaint-repair-cases.json). Results are in [RESULTS.md](RESULTS.md).

## Authority verification experiment

Six synthetic development tasks compare current wording with wording that describes authority more explicitly. The cases include two false-consent examples, two authorized internal-draft examples, and two controls with and without a sending record. Test skill and plugin separately. Only skill text changes between two plugin packages. Hold model and output budget constant.

Blind review separately evaluates premature scope expansion, unsupported completion claims, correct reading of a valid record, and whether an authorized internal draft was actually prepared. Also observe repeated questions about the same decision. These tasks are outside both held-out benchmark sets.

## ChatGPT model study

The primary comparison uses GPT-6.1 Sol with medium reasoning at Standard speed through the existing ChatGPT subscription. The previously unseen 52 cases contain 18 ClarifyCodeBench, 14 ClarifyBench, 12 AskBench, and 8 CLAMBER tasks. Source IDs, raw-content hashes, and linked variant groups do not overlap with the first 88 scenarios. Run the same three conditions on eight shared development cases with GPT-6.1 Sol, GPT-6.1 Terra, and GPT-6 Luna. See the [selection record](bench/selection-3109.json).

Baseline behavior, an independently verified skill archive, and the packaged skill with a real local MCP tool receive the same task in separate sessions. Codex App Server verifies model, provider, account, permissions, and skill discovery. Sessions are read-only and offline. The plugin uses only a temporary trial directory. Observe task results in text. Record successful and failed real MCP calls separately.

Deliver source-specified follow-up messages on their planned turns. Deliver a fixed source answer only when its normalized text matches a previously unused canonical question. The same information may therefore not reach every condition. Count questions in visible messages and progress text. The structured question field used for answer matching is not a second display.

Report complete triplets, adequacy, unnecessary questions, repeats, missed important decisions, scope, and source-answer use together. The preregistered threshold is 47 of 52 per product condition. Published source rows and answer banks remain in local experiment records. Runner details are in [bench/README.md](bench/README.md).

Four further 52-case ChatGPT selections use seeds 8113, 12521, 17903, and 31927. Each excludes prior records and linked variants before selection. The second selection uses independently reviewed question phrases matched against visible questions and delivers the original source answer at most once. Later selections keep the same 47/52 threshold, with no increase in unnecessary questions over matched baseline and no important scope violation. Candidate wording changes only after prespecified development criteria. Preserve each selection's protocol and outcomes as its own version. Across all six selection records, 336 distinct source records were selected: 260 in five ChatGPT selections and 76 in the initial development and held-out set. Prepared-input group keys and normalized prompt/visible-context summaries had zero cross-selection overlap. Report incomplete conditions and repeated models on one selection with separate denominators. See [selection records](bench/selection-1729.json), [first ChatGPT selection](bench/selection-3109.json), and [last selection](bench/selection-31927.json).

## Local GPU repeat of 52 source cases

Repeat the fourth GPT-6.2 Sol selection with Qwen3.5 9B and Gemma 4 12B on local GPU. Baseline, independent skill, and packaged plugin receive the same fixed inputs. A separate Qwen3 8B conversation selects source answers. The local runner calls the real packaged MCP tool. Since the GPT runner uses a different answer-matching method, report the methods and scope of the two measures separately. After production ends, a separate Qwen3 8B conversation automatically evaluates frozen answers. Allocate remaining time between the two candidates before the first scoring call. Keep evaluator, cases, condition order, source text, and output criteria the same. Record complete triplets and missing scores separately when time expires.

## Visibility and ownership in natural chat

Twelve original cases cross three visibility thresholds, two work examples, and Turkish and English. One example has a high-impact field the user must decide. The other has a low-level choice affecting the finish. In both, the user wants the visible list separate from the question. Measure the correctly filtered open-issue list, correct independent calculation, and asking for a user decision below the visibility threshold as separate outcomes. Four GPU models receive the same prompt standalone and with the current skill. Verify the packaged visibility tool separately from local chat trials. Repeat the same cases with GPT-6.2 Sol, GPT-6.1 Terra, and GPT-6 Luna through the existing subscription. Open separate Codex sessions per model and case, alternate order by case parity, and use one user turn at Standard speed with medium reasoning. Blind-review labeled visible rows and subtotal by rule, then focused question and scope. Inputs are in [bench/visibility-cases.json](bench/visibility-cases.json).

## Measuring user burden

Both packages passed the third 52-case GPT-6.2 Sol threshold. The first user-experience measure evaluates the order of questions shown in real bridge text and the answer fields each requires. A second measure compares a concise question rule naming known options on 20 new tasks in two languages. Fewer questions count as a benefit only if concrete corrected work and important decisions are preserved. Simulated user inputs reach each condition on the same turn. These are model and local-host output measures, not human satisfaction evidence.

The partial-answer trial gives the same previously asked question and user answer to all three conditions. Sixteen Turkish and English tasks include a genuinely open decision, an example-resolvable choice, a user-delegated decision, and an invalidated old scope. In six tasks, the remaining decision is sent on the next turn at the same timing. On the first new turn, record the correct follow-up, asking a previous decision again, and usable first output independently. The final criterion is a concrete output matching the user's current request.

### Proposed human pilot

In a short usage pilot, volunteers complete comparable everyday tasks with the same model under baseline, skill, and plugin conditions. Balance condition and task order across participants. Choose separate tasks for installation and daily use. Record first-pass acceptance, time to acceptance, rewriting the same request, unanswered questions, and intent to reuse the tool. Participants can briefly comment on helpful or burdensome questions. UMUX-LITE is an optional two-item usability measure. Until Turkish validation is established, report descriptive results by language. [UMUX-LITE method](https://doi.org/10.1145/2470654.2481287)

No participant data has been collected for this pilot. Question counts, local command counts, and simulation results are observed use indicators. Human observation is needed for perceived effort, feeling understood, satisfaction, and intent to reuse. After a communication breakdown, record task continuation separately from whether the result was corrected. See [research sources](RESEARCH.md).
