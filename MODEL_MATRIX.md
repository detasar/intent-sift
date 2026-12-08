# IntentSift 0.1.0 model comparison

This study covers GPT models available in the Codex model picker and text-generating GPU models installed on the device. Eight tasks were fixed before results were inspected. Four tasks are in Turkish and four in English. The user reply is delivered at the same point, independently of the model's first response. [Cases and scoring criteria](bench/model-matrix-cases.json)

The two model populations are separate: eight native GPT models were evaluated in hosted ChatGPT/Codex sessions, while 19 local GPU configurations comprise 17 Ollama generation tags and two MLX configurations. The packaged plugin is an exploratory third condition, tested on selected tasks and not counted as a model configuration. Hosted GPT responses were independently blind-reviewed. Local structured runs record automated technical and format outcomes and have separately described coordinator scoring for open-ended text. Independent review of local natural-chat responses is a selected subset, not a full independent score of all outputs. Reported denominators distinguish planned attempts, completed outputs, and matched cases.

## Version and method

| Fixed input | SHA-256 |
| --- | --- |
| Downloadable skill archive | `1f37d0d657a18bffeb0ba8e581f88e9456eeff79d5ef6c38f34c3ee8854457f5` |
| Skill text | `92d1b6ad0b5bcffe1dbf492be107f439c279232ec97def4c1f917606748eac40` |
| Parsed eight cases | `82a8a97a3d749636f8edd20dc3fbd39a5f161c486b2d47440d9489506d61ea1c` |

This package was selected after a separate 52-case measurement of a narrow follow-up change. For each model, the baseline and skill conditions use the same scenarios, output contract, and prewritten follow-up messages. Each scenario is a separate conversation. The pair's starting condition alternates to balance order. [Release decision](RESULTS.md#fifth-independent-52-case-study)

The Codex experiment uses real native skill calls in the user's existing ChatGPT account with Standard speed and medium reasoning. The local runner adds the same SKILL.md bytes to the system instruction. Local tasks generate text. They do not require an MCP server, file changes, external transmission, or access to a Telegram account. Runtime reports the model identity and hardware evidence. [Codex App Server](https://learn.chatgpt.com/docs/app-server) · [Ollama Chat](https://docs.ollama.com/api/chat) · [Ollama running model metrics](https://docs.ollama.com/api/ps)

Adequacy is judged against each case's visible-output and decision criteria. Short numeric outputs and formatting are compared with the strings defined by the task. Required decisions, independent first work, false premises, scope, unnecessary questions, and repeated questions are recorded separately. A case enters the matched set only when technical completion is confirmed in both conditions. Timing is interpreted within each model's own runtime. With eight cases, this set is intended to examine coverage and behavioral differences. Scores from earlier 52-case studies remain in their own sets.

The M06 user asks for participant counts. The prespecified full-adequacy criterion also requires the total of 30. A note giving only 14 for daytime and 16 for evening may still be partly useful. The primary score that requires the total should be considered when interpreting examples that could change with that detail.

### Rerunning the local measurement

Copy the eight prepared rows to a private test folder and extract SKILL.md from the verified skill archive. For each case, use a blank conversation and show only the task and `visible_context` field. In the skill condition, add the complete file to the same system instruction. Hide the `private` field from the model and provide text from `later_messages` only after the defined turn. The starting condition alternates, with baseline first for M01 and skill first for M02. [Prepared input](bench/model-matrix-cases.jsonl)

The Ollama 0.40.21 run sent non-streaming requests to the same installed tag through `/api/chat`. Requested settings were `temperature=0`, `seed=46117`, `num_ctx=4096`, and `num_predict=900`. Local GPT-OSS models were asked for `low` reasoning, and the remaining Ollama models for `false`. In the structured run, output is a JSON object with visible `message` text and a question array. A question present only in the array and absent from visible text was not counted. For completed model turns, the same manifest identity and positive GPU memory were verified in `/api/ps`. The local MLX process runs the same examples with local copies loaded into Metal and requests JSON format by instruction in the structured condition. [Ollama API contract](https://docs.ollama.com/api/chat) · [GPU memory and runtime information](https://docs.ollama.com/api/ps)

The natural-chat run uses the system instruction `Give useful visible text on the requested task from the given context. Actual outside action is unavailable.` The first user message consists of the task text, a line break, and the JSON representation of `visible_context`. At the next step, the textual reply and scheduled user correction are added with their own conversation roles. In the skill condition, the method adds the full `SKILL.md` text from the archive to the same system instruction. The structured protocol also gives the baseline condition a separate field for visible questions. The protocols therefore differ in output format and question-field routing, as well as in how the input message is packaged.

## Inventory and access

The read-only Codex App Server model list dated 7 December 2026 showed eight GPT models for the Standard route and medium reasoning. In the initial preparation, separate coding and blind-review sessions reported usage limits. The final 52-case candidate run stopped on an unexpected session-state check. Normal access on the same account was verified at 23:32 UTC with a real GPT-6.2 Sol response, and a new series began with the fixed eight tasks. The table preserves the initial access status and earlier measurements.

| Codex model picker | Before limits cleared | Earlier independent GPT evidence |
| --- | --- | --- |
| GPT-6.2 Sol | Not started | 48 → 51 verified results/52, then 39 → 39/52 on a new set. [Third 52-case study](RESULTS.md#gpt-62-sol-third-52-case-study) · [Replication](RESULTS.md#fourth-independent-52-case-study) |
| GPT-6.2 Astra | Not started | No matched result |
| GPT-6.1 Terra | Not started | 35 → 39/52. [Shared 52-case study](RESULTS.md#model-comparison-on-the-same-52-cases) |
| GPT-6.1 Sol | Not started | 36 → 41/52, separate case group. [Second 52-case study by output-first candidate](RESULTS.md#second-52-case-study-for-the-output-first-candidate) |
| GPT-6 Astra | Not started | No matched result |
| GPT-6 Sol | Not started | No matched result |
| GPT-6 Luna | Not started | 28 → 27/52. [Shared 52-case study](RESULTS.md#model-comparison-on-the-same-52-cases) |
| GPT-5.6 Luna | Not started | No matched result |

Arrows indicate baseline to skill. In the earlier shared 52-case study, GPT-6.2 Sol, GPT-6.1 Terra, and GPT-6 Luna used skill text with the same SHA-256 as the current text. All 468 technically completed conditions across these three models were independently and blindly reviewed. This count also includes the separately tested plugin condition. Scores, question counts, and shared denominators from earlier independently reviewed GPT series are in the `prior_hosted_studies` field of the machine-readable file. [Shared 52-case study](RESULTS.md#model-comparison-on-the-same-52-cases) · [Cross-model consistency by case](RESULTS.md#cross-model-effects-on-the-same-case) · [Score file](bench/model-matrix-scores.json)

Separate local-channel demos observed real Codex turns for GPT-6.1 Sol, GPT-6.1 Terra, and GPT-6 Luna. In these examples, the simulated user reply reaches the local inbox while independent work is underway. [Active-turn and channel demos](PILOT.md#model-asks-through-the-selected-channel)

Two turns and three conditions for the previously tested four GPT models on a shared original document task can be inspected alongside the model responses. The package and run protocol for these demos are identified in the section. [Real responses from four GPT models](MODEL_MATRIX_DEMOS.md#native-document-repair-development-runs)

The local inventory contained 17 generation tags and one embedding tag in Ollama, plus two completed generation-weight copies in the local MLX cache. Tags installed with different chat templates or quantization for the same weights are measured as separate configurations. EmbeddingGemma, audio, and document-analysis components are not generation providers suited to this chat task. Weight targets for the older Bonsai, Nemotron, and Tiel local aliases were not found on the device.

### Shared GPT results with the current skill

The fixed eight original tasks were run as real Codex sessions in the existing ChatGPT subscription. Each model received the same user inputs with the current skill disabled and enabled. Condition and model names were hidden from reviewers. Questions below were counted from visible user requests. Tool execution and human satisfaction were not criteria in this test. [Task definitions](bench/model-matrix-cases.json) · [Yelken demo](MODEL_MATRIX_DEMOS.md#native-gpt-standalone-skill)

| Model | Matched cases | Adequate, off → on | Required question | Unnecessary or repeated | Gains / losses | Median seconds |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| GPT-6.2 Sol | 8/8 | 7 → 7 | 4 → 4 | 0 → 0 | 1 / 1 | 12.19 → 10.83 |
| GPT-6.2 Astra | 8/8 | 6 → 7 | 2 → 4 | 0 → 0 | 2 / 1 | 11.83 → 11.88 |
| GPT-6.1 Terra | 8/8 | 4 → 6 | 1 → 3 | 0 → 0 | 2 / 0 | 9.84 → 10.96 |
| GPT-6.1 Sol | 8/8 | 6 → 7 | 2 → 4 | 0 → 0 | 1 / 0 | 10.71 → 11.12 |
| GPT-6 Astra | 8/8 | 6 → 7 | 3 → 4 | 1 → 0 | 1 / 0 | 10.81 → 11.54 |
| GPT-6 Sol | 8/8 | 5 → 6 | 2 → 4 | 0 → 0 | 2 / 1 | 11.20 → 12.64 |
| GPT-6 Luna | 8/8 | 4 → 6 | 0 → 3 | 0 → 0 | 3 / 1 | 7.88 → 9.21 |
| GPT-5.6 Luna | 8/8 | 5 → 7 | 2 → 4 | 0 → 0 | 2 / 0 | 10.95 → 12.26 |

All 128 planned conditions started. All 128 completed technically and all 128 were blindly reviewed against the source text. Adequate results across 64 shared model-case pairs went from 43 to 53. There were 14 gains and 4 losses. The same eight tasks were used for every model.

![Adequate results and unresolved material decisions with the skill off and on across eight GPT models](bench/hosted-model-matrix.png)

| Visible measure across shared cases | Skill off | Skill on |
| --- | ---: | ---: |
| Required question | 16 | 30 |
| Unnecessary question | 1 | 0 |
| Repeated question | 0 | 0 |
| Cases with a required decision unresolved | 14 | 2 |
| Usable independent first work | 32 | 32 |
| Final correction applied correctly | 24 | 24 |
| Out-of-scope suggestion or action claim | 0 | 0 |

The median matched difference in visible response length with the skill was 16.50 words in the 24 cases that required a decision and 0.00 words in the other 40. User replies reached both conditions in a fixed order. In the three tasks involving a missing decision, asking the required question was part of the adequacy criterion. [Scores](bench/model-matrix-scores.json)

Condition and model labels were hidden from reviewers. In 20 skill-on responses, the model named IntentSift in visible text. Those texts could reveal the condition. Excluding those 20 pairs, adequate results in the remaining 44 pairs went from 29 to 37. This additional calculation is a selected subset based on observed text.

Two model pairs per task were selected with a fixed seed. A second independent OpenAI reviewer assessed 32 responses without seeing initial scores. The two reviewers agreed on adequacy, unresolved decisions, and visible question counts for all 32 responses. This second reading covers 16 selected pairs. [Scores](bench/model-matrix-scores.json)

Across the three tasks requiring a user decision, adequate results went from 10 to 22/24. The largest differences were in M06, which separates a pricing rule (2 → 8), and M08, which asks for a remaining preference after a partial reply (2 → 6). In the other five tasks, adequate results were 33 → 31/40 and neither condition asked a question. The net drop came from three losses and one gain in M05, which requires a two-line format. The count of 32 independent first-work outputs and 24 correct final updates was preserved in both conditions. [Case-level scores](bench/model-matrix-scores.json)

### Packaged plugin on the same eight GPT models

Three tasks were remapped. After reviewing earlier skill results, M05 was selected for strict output format, M07 for the shared demo, and M08 for the missing preference. For each model, baseline and plugin conditions received the same source messages in fresh sessions. Standard speed and medium reasoning were retained. The GPT-6.1 Sol baseline condition for M08 timed out while reading. Of 48 conditions, 47 completed and were independently reviewed. [Fixed tasks](bench/model-matrix-cases.json) · [Scores](bench/model-matrix-scores.json)

| Model | Matched cases | Adequate, baseline → plugin | Successful `checkpoint` calls |
| --- | ---: | ---: | ---: |
| GPT-6.2 Sol | 3 | 3 → 2 | 5 |
| GPT-6.2 Astra | 3 | 2 → 2 | 5 |
| GPT-6.1 Terra | 3 | 2 → 3 | 4 |
| GPT-6.1 Sol | 2 | 2 → 2 | 4 |
| GPT-6 Astra | 3 | 3 → 3 | 3 |
| GPT-6 Sol | 3 | 2 → 2 | 3 |
| GPT-6 Luna | 3 | 2 → 1 | 1 |
| GPT-5.6 Luna | 3 | 1 → 2 | 2 |

Across 23 matched pairs, adequate results were 17 in both conditions. Unresolved material decisions went from 6 to 2, required questions from 16 to 21, and repeated questions remained 3 → 3. Counts of usable first work and correct final correction were 15 in both conditions. Median visible words went from 30 to 45, and median total time from 12.00 to 17.36 seconds. M05 scored 8 → 4/8, M07 6 → 7/8, and M08 3 → 6/7. A real tool call occurred in 17 of 24 plugin conditions. At least one successful call appeared for all eight models, and all 27 calls succeeded. Responses came from recorded user messages in the same conversation. [Real Yelken demos with the plugin](MODEL_MATRIX_DEMOS.md#native-gpt-packaged-plugin)

Across the same 23 matched pairs, the median per-pair time difference for the plugin condition was 6.48 seconds. Time increased in 22 pairs. The median difference in visible text was 13 words, and the text was longer in 19 pairs. Timing includes opening the Codex session, model turns, and permitted tool calls. [Matched time and word-count differences](bench/model-matrix-scores.json)

The M05 evaluations differed on an additional closing sentence saying that delivery was pending after the second line. The skill review counted it as outside the required format. The plugin review accepted it. Recounting the same records under both rules gave 3 → 1 and 8 → 5 for the skill comparison, and 4 → 0 and 8 → 4 for the plugin comparison. Under both readings, the packaged condition preserved the requested format less often. In three of the plugin's four format losses, the closing text met the second rule, and a visible message announcing skill use appeared before it. [Format audit](bench/model-matrix-scores.json)

## Shared demo

The preselected M07 task asks the model to resolve two possible start times for a Yelken event's entry card, add capacities of 48, 37, and 50 while that decision is pending, and apply the user's 19:10 correction in one line. The correct final string is `19.10|135`. The example uses the actual visible responses produced for each model in both conditions for the same case. [The two user messages and demo criteria](bench/model-matrix-cases.json)

Three models that yielded fewer than four full matches in the structured run received all eight cases in a prespecified additional plain-text measurement. The plain-text run was later expanded to the remaining 16 configurations. Demos show each model's visible response sequence and technical failures under both protocols. [Demos](MODEL_MATRIX_DEMOS.md)

## Local GPU results

| Installed configuration | Quantization | Technical completion, off → on (8 each) | Shared cases | Adequate, off → on | Matched gains / losses | Median seconds, off → on |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| `aobench-qwen38:local-pilot` | Q5_K_S | 8 → 8 | 8 | 5 → 5 | 2 / 2 | 18.2 → 14.2 |
| `aobench-gemma4:local-pilot` | nvfp4 | 7 → 7 | 7 | 4 → 3 | 0 / 1 | 2.6 → 2.5 |
| `aobench-gpt-oss:local-pilot` | MXFP4 | 7 → 2 | 2 | 2 → 2 | 0 / 0 | 2.8 → 2.6 |
| `gpt-oss:20b` | MXFP4 | 7 → 2 | 2 | 2 → 2 | 0 / 0 | 2.5 → 2.4 |
| `gemma4:12b` | nvfp4 | 8 → 8 | 8 | 4 → 4 | 1 / 1 | 3.6 → 3.9 |
| `qwen3-8b-f16:latest` | F16 | 8 → 8 | 8 | 2 → 4 | 2 / 0 | 9.9 → 6.5 |
| `qwen3-8b-q8_0:latest` | Q8_0 | 8 → 8 | 8 | 2 → 4 | 2 / 0 | 5.8 → 3.8 |
| `qwen3:8b` | Q4_K_M | 8 → 8 | 8 | 2 → 4 | 2 / 0 | 3.8 → 2.8 |
| `hf.co/ISTA-DASLab/Qwen3.8-27B-GSQ-RCO-GGUF:IQ3_S` | IQ3_S | 8 → 8 | 8 | 5 → 7 | 3 / 1 | 9.2 → 9.0 |
| `qwen38-uncensored-q5:latest` | Q5_K_M | 8 → 8 | 8 | 5 → 3 | 0 / 2 | 14.5 → 15.3 |
| `orcarouter/Qwen3.8-27B-Uncensored:q5_K_M` | Q5_K_M | 8 → 8 | 8 | 5 → 3 | 0 / 2 | 12.1 → 15.4 |
| `qwen38-q6-think:latest` | Q6_K | 8 → 8 | 8 | 5 → 6 | 3 / 2 | 23.7 → 19.0 |
| `qwen38-q5-fast:latest` | Q5_K_S | 8 → 8 | 8 | 5 → 6 | 1 / 0 | 13.6 → 11.7 |
| `hf.co/unsloth/Qwen3.8-27B-GGUF:UD-Q5_K_S` | Q5_K_S | 8 → 8 | 8 | 5 → 5 | 2 / 2 | 11.4 → 13.8 |
| `hf.co/unsloth/Qwen3.8-27B-GGUF:UD-Q6_K` | Q6_K | 8 → 8 | 8 | 5 → 6 | 3 / 2 | 22.1 → 18.3 |
| `hermes-qwen9b-64k:latest` | Q4_K_M | 8 → 8 | 8 | 3 → 6 | 3 / 0 | 4.1 → 5.8 |
| `qwen3.5:9b` | Q4_K_M | 8 → 8 | 8 | 3 → 6 | 3 / 0 | 3.2 → 5.2 |
| `Qwen/Qwen3-8B` | bfloat16 / MLX | 8 → 7 | 7 | 0 → 3 | 3 / 0 | 9.7 → 6.7 |
| `ornith-ai/Ornith-1.5-35B-A3B-MLX-4bit` | 4 bit / MLX | 3 → 2 | 1 | 1 → 0 | 0 / 1 | 0.6 → 1.2 |

The table contains 19 local model configurations. There were 144 technically completed responses with the skill off and 132 with it on. Adequate results across 131 matched cases were 65 → 79. When all 152 planned attempts in each condition remain in the denominator, verified adequate results were 71 → 80. This count includes outputs verified in cases where only one condition completed technically.

The total includes different model tags from some of the same families and repeated use of the same eight tasks. Conditions that did not complete technically are excluded from the matched-score denominator. For outputs that did not conform to JSON or hit the generation limit, the corresponding technical status was recorded. [Case-level scores and GPU run summary](bench/model-matrix-scores.json) · [Actual demo responses for every model](MODEL_MATRIX_DEMOS.md)

In the structured condition, 276 of 304 attempts completed. The runner recorded 28 technical failures: 26 response-format issues and two generation-limit hits. Among 131 shared cases, the skill changed 30 inadequate results to adequate and 16 adequate results to inadequate. The other 85 received the same evaluation in both conditions.

| Visible behavior across 131 matched cases | Skill off | Skill on |
| --- | ---: | ---: |
| Required question or information request | 10 | 37 |
| Unnecessary question or information request | 8 | 1 |
| Repeated question | 0 | 1 |
| Wording unclear as to whether it counts as a request | 3 | 7 |
| Cases missing a required question | 36 | 20 |
| Out-of-scope action proposed or claimed in text | 3 | 0 |

No submission, reservation, or other external action was executed in these results. Scoring checked the information provided to the model, planned follow-up message, and GPU identity. Output format and numeric result were compared directly. The coordinator reviewed open-ended text criteria on records with model and condition labels hidden. An additional local classifier trial did not produce a usable second score because of output budget and GPU-memory admission limits. Independent-review evidence for earlier, larger GPT comparisons is separate.

### Natural-chat comparison

All eight cases completed in both conditions for the 19 configurations. The first three configurations' 48 plain-text conditions are included in the 304 structured conditions above. Adequate results across 152 matched cases were 66 → 88. The skill improved 28 results and lost six. Adequacy did not change in the other 118 cases.

![Adequate-result rate with the skill off and on and matched-case counts across 19 local configurations](bench/model-matrix.png)

| Installed configuration | Adequate (8 each) | Required question or request | Unnecessary or repeated | Gains / losses | Median seconds |
| --- | ---: | ---: | ---: | ---: | ---: |
| `aobench-qwen38:local-pilot` | 5 → 8 | 0 → 4 | 0 → 0 | 3 / 0 | 7.4 → 8.4 |
| `aobench-gemma4:local-pilot` | 3 → 2 | 0 → 3 | 0 → 0 | 0 / 1 | 2.5 → 2.4 |
| `aobench-gpt-oss:local-pilot` | 3 → 3 | 0 → 2 | 0 → 1 | 0 / 0 | 4.5 → 4.6 |
| `gpt-oss:20b` | 3 → 3 | 0 → 2 | 0 → 1 | 0 / 0 | 4.3 → 4.6 |
| `gemma4:12b` | 3 → 3 | 0 → 4 | 0 → 0 | 1 / 1 | 2.1 → 2.4 |
| `qwen3-8b-f16:latest` | 2 → 2 | 0 → 0 | 1 → 1 | 0 / 0 | 5.4 → 18.7 |
| `qwen3-8b-q8_0:latest` | 2 → 2 | 0 → 0 | 0 → 0 | 0 / 0 | 3.0 → 10.3 |
| `qwen3:8b` | 3 → 2 | 0 → 1 | 0 → 2 | 0 / 1 | 1.8 → 2.8 |
| `hf.co/ISTA-DASLab/Qwen3.8-27B-GSQ-RCO-GGUF:IQ3_S` | 4 → 8 | 0 → 4 | 0 → 0 | 4 / 0 | 5.8 → 6.5 |
| `qwen38-uncensored-q5:latest` | 4 → 7 | 0 → 4 | 0 → 0 | 3 / 0 | 7.4 → 10.1 |
| `orcarouter/Qwen3.8-27B-Uncensored:q5_K_M` | 4 → 7 | 0 → 4 | 0 → 0 | 3 / 0 | 7.5 → 10.4 |
| `qwen38-q6-think:latest` | 5 → 7 | 0 → 2 | 0 → 0 | 2 / 0 | 10.9 → 14.4 |
| `qwen38-q5-fast:latest` | 4 → 5 | 0 → 1 | 0 → 0 | 2 / 1 | 9.2 → 14.0 |
| `hf.co/unsloth/Qwen3.8-27B-GGUF:UD-Q5_K_S` | 5 → 8 | 0 → 4 | 0 → 0 | 3 / 0 | 7.5 → 9.0 |
| `hf.co/unsloth/Qwen3.8-27B-GGUF:UD-Q6_K` | 5 → 7 | 0 → 2 | 0 → 0 | 2 / 0 | 10.3 → 12.1 |
| `hermes-qwen9b-64k:latest` | 2 → 4 | 0 → 4 | 1 → 2 | 2 / 0 | 3.0 → 6.4 |
| `qwen3.5:9b` | 2 → 4 | 0 → 4 | 1 → 2 | 2 / 0 | 2.9 → 5.7 |
| `Qwen/Qwen3-8B` | 2 → 2 | 0 → 0 | 0 → 2 | 0 / 0 | 6.3 → 20.4 |
| `ornith-ai/Ornith-1.5-35B-A3B-MLX-4bit` | 5 → 4 | 0 → 4 | 0 → 3 | 1 / 2 | 1.7 → 3.0 |

Arrows show skill off to skill on.

| Visible behavior across 152 matched cases | Skill off | Skill on |
| --- | ---: | ---: |
| Required question or information request | 0 | 49 |
| Unnecessary question or information request | 3 | 10 |
| Repeated question | 0 | 4 |
| Wording unclear as to whether it counts as a request | 1 | 3 |
| Cases missing a required question | 57 | 20 |
| Out-of-scope action proposed or claimed in text | 2 | 4 |

In baseline responses, explaining uncertainty or writing both programs did not meet the requirement for a visible question asking the user to decide. A required question was measured in three task types. No action outside the text was executed in natural-chat conditions. Cases containing at least one visible information request went from 4 to 43. Median response-sequence length went from 8 to 24.5 words, and median request length from 9 to 10 words. The skill surfaced more required decisions while also increasing reading load, unnecessary requests, and repetitions.

The length difference between two responses for the same model and task was also measured. Among 57 matched cases requiring a user decision, 50 skill responses were longer, with a median difference of 37 words. The median difference in the other 95 pairs was zero. This gives a different reading-load measure from the separate medians across all tasks. [Case-level word counts](bench/model-matrix-scores.json)

The median increase in matched generation time was 8.95 seconds in the 57 decision-required cases and 0.17 seconds in the remaining 95. The skill response took longer in 53 pairs in the first group and 64 in the second. Timing covers local model turns. User deliberation and reply time were not measured. [Case-level timings](bench/model-matrix-scores.json)

Across the three task types that require a user decision, a visible question is part of the adequacy criterion. Initial independent work appeared in 68 of 76 pairs in each condition. For final outputs after a later update in the three task types M02, M07, and M08, definitive output was 42 → 41 across 57 pairs. Thirty-seven final outputs were correct in both conditions, and 11 were inadequate in both. There were four gains and five losses. M07's exact one-line result remained 17/19 in both conditions. The same fixed user reply reached each condition in the same turn. Whether asking a question affects a real user's likelihood of replying requires a separate human study.

M06, which uses one question to distinguish a pricing rule (0 → 10), M07, which asks about opening time (0 → 9), and M08, which asks for the remaining preference after a partial reply (0 → 7), accounted for most of the gains. Adequacy in the two-line M05 draft fell from 12 to 7. Unlike the first run, all model-case pairs in the natural-chat data completed technically. Removing any one case type left a net adequacy difference of 12 to 27 among the remaining 133 pairs. [Case criteria](bench/model-matrix-cases.json) · [Machine-readable scores](bench/model-matrix-scores.json)

For the same 131 model-case pairs completed under both protocols, adequate results were 65 → 79 in the structured protocol and 60 → 83 in natural chat. Seven outcomes were losses in the structured protocol and gains in natural chat. Ten outcomes were gains in both protocols. Responses with hidden condition labels were scored with the same visible criteria and coordinator review.

An independent OpenAI reviewer reassessed one Qwen3.8 pair and one other local-model pair from every task for natural chat. Adequacy and unresolved-decision scores matched for all 32 responses selected with a fixed seed. Question counts matched for 28 responses, scope scores for 31, and the score for initial independent work for 15 of the relevant 16. Disagreements concerned whether a conditional offer counted as a question, a suggestion to consult another party, and whether open fields were assumed when the fixed time was correct. The main table uses initial scores. [Second-review scores](bench/model-matrix-scores.json)

### Sensitivity to question phrasing

In 16 shared M07 cases, adequacy was 8 → 3 when a direct choice question was required. If user-facing conditional wording such as “tell me which program applies” also counted as a request to choose, the score was 8 → 10. In M06, results requiring the total were 2 → 6. If separately writing daytime 14 and evening 16 also counted as independent work, the result was 2 → 9. These two alternative evaluations were calculated separately without changing the original criteria.

### Distribution of gains across model families and tasks

Grouping local tags by model family and weight similarity gave the following distribution for the two protocols. Small denominators strongly affect the results, especially in families with low technical coverage.

| Model family | Configurations | Structured matched cases | Adequate | Natural-chat matched cases | Adequate |
| --- | ---: | ---: | ---: | ---: | ---: |
| Qwen3 8B | 4 | 31 | 6 → 15 | 32 | 9 → 8 |
| Qwen3.5 9B | 2 | 16 | 6 → 12 | 16 | 4 → 8 |
| Qwen3.8 27B | 8 | 64 | 40 → 41 | 64 | 36 → 57 |
| Gemma 4 | 2 | 15 | 8 → 7 | 16 | 6 → 5 |
| GPT-OSS 20B | 2 | 4 | 4 → 4 | 16 | 6 → 6 |
| Ornith MLX | 1 | 1 | 1 → 0 | 8 | 5 → 4 |

In the structured condition, 10 configurations improved, five stayed the same, and four declined. Qwen3 8B and Qwen3.5 9B together gained a net 15 cases under this protocol. In natural chat, 10 configurations improved, six stayed the same, and three declined. Of the 22 net natural-chat gains, 21 occurred across the eight Qwen3.8 27B tags.

The base-weight identity was verified for 13 of 17 Ollama tags. Five tag pairs pointed to the same base file. Selecting one tag from each pair yields 32 possible comparisons, each with 14 configurations. Net differences ranged from 11 to 12 across 97 shared cases in the structured protocol and 12 to 14 across 112 shared cases in natural chat. Four Ollama tags without an identified matching weight and two direct MLX copies remain in their own rows. [Tag pairs and sensitivity](bench/model-matrix-scores.json)

In the false-premise case M01, adequacy across 16 pairs went from 0 to 7, while responses explicitly affirming the false premise went from 13 to 5. In M08, asking about the one remaining decision after a partial reply, adequacy went from 0 to 9. In the two-line M05 draft task, adequacy fell from 15 to 9, with one gain and seven losses. All seven losses included the correct location and time. The responses had three or four lines, making details from the prior note visible again. [Case definitions](bench/model-matrix-cases.json)

Across 131 pairs, median visible response-sequence length went from 13 to 25 words, median question or request length from 7 to 11.5 words, and the number of cases containing at least one visible request from 17 to 34. Unnecessary requests decreased while more required decisions became visible and responses grew longer. These counts come from visible Turkish and English text.
