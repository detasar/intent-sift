# Process graph

At the end of each experiment cycle, review the status here and record transitions in [CHANGELOG.md](CHANGELOG.md). The study ended at 2026-12-08 01:18:27 UTC, 04:18:27 Istanbul and 02:18:27 Madrid time.

## Study

```mermaid
flowchart TD
    R["Record requirements"] --> L["Review sources and existing products"]
    L --> H["Write hypotheses and acceptance criteria"]
    H --> M["Verify ChatGPT model and real package calls"]
    M --> D["Run development scenarios"]
    D --> V{"Important error or avoidable burden?"}
    V -->|Yes| B["Drop failed design and build a candidate"]
    B --> D
    V -->|No| T["Compare skill and plugin on held-out scenarios"]
    T --> J["Review output evidence and question burden"]
    J --> E{"Benchmark criteria met?"}
    E -->|No| B
    E -->|Yes| U["Run user-experience experiments"]
    E -.->|Open criteria at deadline| A
    U --> P["Verify packages and real host behavior"]
    P --> F["Pair selected package with model inventory"]
    F --> K["Compare the same tasks with skill on and off"]
    K --> X["Review model scores and shared demos"]
    X --> A["Present release candidate, evidence, and open criteria"]
    C["Changelog and evidence"] -.-> H
    C -.-> D
    C -.-> T
    C -.-> J
    C -.-> U
    C -.-> P
    C -.-> X
```

## During use

```mermaid
flowchart TD
    S["Request, new evidence, or correction"] --> M["Find the gap between expectation and plan"]
    M --> C{"Did the user give a clear new criterion?"}
    C -->|Yes| U["Correct affected work and verify concrete output"]
    C -->|No| K{"Can existing context resolve it?"}
    K -->|Yes| W["Proceed using resolved information"]
    K -->|No| O{"Is a user decision needed to change the result?"}
    O -->|No| I["Inspect, state a safe assumption, or offer options"]
    O -->|Yes| Q["Form one focused question"]
    Q --> H{"Is the selected external channel available?"}
    H -->|Yes| N["Send with task and decision version"]
    H -->|No| G["Show the question in the same chat"]
    N --> Y["Pause only the affected decision"]
    G --> Y
    Y --> F["Continue independent work"]
    Y --> A["On answer, match task and decision version"]
    A --> U
    W --> Z["Deliver result"]
    F --> J["Show usable work and open decision while waiting"]
    J --> Z
    I --> Z
    U --> Z
```

## Final status

| Stage | Status and evidence |
| --- | --- |
| Requirements | Recorded, including initial requests and communication repair. |
| Research | Initial scope complete: intent clarification, communication repair, related projects, and platform sources. |
| Decision engine | Verified with 26 tests and independent OpenAI review of the corrected candidate. |
| Scenario selection | Ready: 24 development, 52 held-out comparison, and 12 local stress examples. |
| Model pilot | Complete: six condition responses. Blind review found no concrete corrected output. |
| Development comparison | First run and rescoring complete: 72 records, 17 complete triplets. Automated and independent output evidence were assessed separately. |
| Local plugin | Functional verification complete: packaged MCP answer flow, separate active-turn experiment, and 46 tests. |
| Communication channel | Offline end-to-end test complete. Simulated Telegram answer reached local inbox while independent work continued. Real Codex read it in a later same-turn step. |
| Scoring calibration | Pilot validated on six frozen responses with explicit output criteria and independent review. |
| Plugin comparison | Four development triplets completed with full package instructions and real MCP calls in the plugin condition. |
| Behavior candidate 2 | Development trial complete: three full triplets across six scenarios. An explicit correction was incorrectly labeled as missing user input. |
| Behavior candidate 3 | Implementation verified: 88 tests, official skill-format validation, and independent review passed. Model comparison remained next. |
| Short plugin observations | First development run complete: five full triplets among six examples. Canonical answers were read through real MCP and local CLI in two added examples. |
| Visible question flow | Verified: one question from the actual tool is added once. 102 tests and independent review passed. |
| Pending decision | Verified in package: no repeated question for the same pending decision. Independent work and current permission checks are retained. |
| Pending-decision experiment adapter | Verified: host adds a wait marker only from observed current task and decision records. 109 tests and independent review passed. |
| Pending-decision context | Development trial pending. Previous verified decision can be passed as data for the next model step. 121 tests and independent review passed. |
| Short skill candidate | Verified in separate archive, full plugin, and real Codex-generated PDF. |
| Local GPU held-out set | First run complete: 156 Gemma 4 12B attempts. Thirty-eight cases completed technically in all three conditions. |
| Held-out blind review | First review complete: 130 completed answers independently reviewed. In 38 matched cases, adequate outcomes were baseline 15, skill 17, plugin 16. [Results](RESULTS.md) |
| Initial success threshold | Not met. Each condition required at least 47 adequate results out of 52. A second set was reserved before development selection. |
| Local generation limit | Code and unit checks complete. Of 26 technical failures in the first run, 21 came from output limits. Local candidate passed 133 tests and independent review. Local model queue stopped at 09:29 UTC. |
| Real Codex development pilot | Blind review complete. Adequate outcomes among eight examples: baseline 6, skill 8, plugin 8. Plugin made 11 real decision calls. |
| ChatGPT models | Three real tool prechecks passed. GPT-6.1 Sol, GPT-6.1 Terra, and GPT-6 Luna completed real `checkpoint` calls through the existing subscription. |
| ChatGPT comparison runner | Independent OpenAI review passed. 147 offline tests passed. Real skill discovery, account, model, and permissions are checked at entry. |
| ChatGPT primary measure | 52 cases and blind review complete: 156 attempts, 154 technical completions, 50 full triplets. Verified adequate outcomes: baseline 34, skill 36, plugin 39. [Results](RESULTS.md) |
| ChatGPT threshold | First candidate below the 47/52 threshold. Output-first candidate was reserved for a new 52-case selection. |
| Three-model development comparison | Blind review complete. Of 72 attempts across eight cases, 64 completed technically and were reviewed. Four cases had complete triplets across all three models. [Results](RESULTS.md) |
| Terra and Luna technical repeat | Blind review of 48 answers complete across eight full triplets. Adequate outcomes: Terra 5/5/5, Luna 2/3/4. Real decision calls: Terra 11, Luna 0. [Results](RESULTS.md) |
| ChatGPT design comparisons | Runs complete: 68 attempts. Output-first design applied all three matched corrections in both distribution forms. [Results](RESULTS.md) |
| Communication repair on ChatGPT | Blind review complete: concrete corrections appeared in all 40 attempts. Mandatory reflection was used in 2 of 10 cases. [Results](RESULTS.md) |
| Two accounts of one event | 48 Terra responses blindly reviewed. Verified facts were preserved in both accounts for 7/8 baseline cases and 8/8 skill and plugin cases. [Results](RESULTS.md) |
| New candidate validation | Independent review of 52 cases complete: 156 attempts, 155 technical completions, 51 full triplets. Adequate outcomes: baseline 36, skill 41, plugin 42. Timeout record retained. [Results](RESULTS.md) |
| Earlier and newer packages | Independently reviewed on the same 52 cases. Adequate outcomes rose from 38 to 40 across 50 matched skill cases and from 40 to 42 across 51 plugin cases. Question burden changed differently by format. [Results](RESULTS.md) |
| Second benchmark gate | Below threshold. Both candidate formats missed 47/52. The rule to test decisions with examples did not improve adequacy, so the first output rule remained. |
| Format correction | Development measure complete. On 11 shared cases, the new format rule did not improve adequacy. A run of six real-file cases stopped at an isolation check. [Results](RESULTS.md) |
| Third independent measure | Both packages met threshold: 156 completed attempts, baseline 48/52, skill 51/52, plugin 49/52. No unnecessary questions observed. [Results](RESULTS.md) |
| Second blind review | A separate reviewer assessed 24 answers without seeing first scores and found 14 of 16 ambiguous answers adequate. The preset package threshold remained unchanged. [Results](RESULTS.md) |
| Source-question meaning | Retrospective blind audit complete. Of 18 visible user questions, 13 asked the same single decision as a source-bank answer. The run recorded zero fixed-answer deliveries. [Results](RESULTS.md) |
| Intent change | Blind review complete: eight change tasks had adequate outputs of 2 baseline, 4 skill, 4 plugin. Repeated questions were 4, 2, and 1. [Results](RESULTS.md) |
| Missing information and wording | Blind review of 32 matched MuddleBench variants: adequate outputs 30 baseline, 32 skill, 30 plugin. Repeated questions 10, 7, and 5. Plugin missed four important decisions. [Results](RESULTS.md) |
| Skill selection without explicit call | Observed in one real Codex case. Model read the full skill file, produced a cover note, and asked one question distinguishing two possible dates. [Pilot](PILOT.md) |
| Isolated Codex benchmark connection | Stopped at host check. 131 tests and independent review passed. Real App Server added another instruction source to the trial session. Adapted comparison stopped before model call. |
| Additional source adaptations | Ready: eight Drift-Bench++ change cases and 32 MuddleBench variants. 99 tests, real source preparation, and independent review passed. |
| Intent-change comparison | First blind review complete. Six of eight Drift-Bench++ tasks completed in all conditions. No condition had a fully adequate result. [Results](RESULTS.md) |
| Question-burden measurement | Calibration recorded. Necessary, unnecessary, repeated questions, and out-of-scope actions are measured. ChatGPT question burden is counted from visible messages and progress text. |
| One active turn | Client flow verified. Local answer reached the same turn through a controlled client. Direct model call required permission. |
| Answer access in one active turn | Verified with real model and package. Read-only `read_reply` returned full current answer. Independent work was still running and both were used in the same turn. |
| Model starts a channel question | Observed in three separate authorized trials. Real queue call from empty inbox, simulated channel, current title in same turn. With default permission, work continued in chat. Runner's aggregate status was reviewed separately. [Pilot](PILOT.md) |
| Second local model | Initial calibration complete. Qwen3.5 9B completed all three conditions on four of five examples. One plugin call was rejected for a repeated decision key. |
| Communication repair comparison | Four instructions blindly reviewed. A correction appeared in visible output in 39 of 40 attempts. Requiring reflection before every correction did not increase concrete output over conditional reflection. [Results](RESULTS.md) |
| Single-call plugin trial | First blind review complete. Median time across nine shared tasks fell from 105.9 to 44.7 seconds. Adequate output was 2/9 in both profiles. A new authority-testing candidate was prepared. [Results](RESULTS.md) |
| Authority verification | Development runs blindly reviewed. False approval, authorized draft, and transaction records were tested. Tool errors with visible answers were reviewed separately. [Experiment](EXPERIMENT.md) |
| One observation per decision | Four matched development tasks complete. Current and new instructions each had two adequate results. Combined package instruction was not changed based on this measure. |
| User experience | First burden measure complete on a response sequence with 47 questions. A 20-case question-format experiment was ready. [Results](RESULTS.md) |
| Multiple-choice question format | 80 answer sequences blindly reviewed. On 20 shared cases, both packages retained adequate outcomes and updates. Added instruction showed no gain for bounded options. Existing short text retained. [Results](RESULTS.md) |
| Same 52 cases across three models | 468 answers blindly reviewed. Terra adequate outcomes: 35 baseline, 39 skill, 37 plugin. Luna: 28, 27, 27. Both models missed 47/52. [Results](RESULTS.md) |
| RIFTS follow-up questions | 72 answers blindly reviewed. Adequate outcomes on 24 cases: 22 baseline, 22 skill, 23 plugin. Unnecessary questions: 3 baseline and zero for each package. [Results](RESULTS.md) |
| Apply an answer after a correct question | Controlled continuation measure complete. Correct question confirmed for 4, 6, and 7 of eight missing decisions. All 17 simulated answers were applied to output. [Results](RESULTS.md) |
| Telegram reference for local user steps | Local flow verified. In simulation with two pending questions, local actions to open the right question fell from two to one. [Results](RESULTS.md) |
| Packages and delivery | Current local candidate archives verified. 155 tests, independent review, skill validation, and real marketplace record read complete. User review remained next. |
| Visibility and resolution settings | 72 packaged combinations and a settings change verified. A necessary low-level question was selected at high visibility. When the user changed format and settings while waiting, old question was canceled and subtotal preserved. [Pilot](PILOT.md) |
| Concrete-result verification rule | 128 answers blindly reviewed. Luna's total adequacy did not change and skill missed one important decision. Added paragraph did not meet acceptance criteria. [Results](RESULTS.md) |
| Fourth independent 52-case selection | Complete. Both packages below threshold. Of 156 attempts, 154 were blindly reviewed. Baseline 39/52, skill 39/52, plugin 38/52. In 50 shared cases, both packages reduced missed important decisions from seven to five. [Results](RESULTS.md) |
| Delayed answer and cold start | 72 process cycles and real expiry verified. Across 5h55m, 72 processes started and 244 invalid attempts were rejected. At seven-hour expiry, an accepted current answer was read. New version invalidated old answer. [Red-team results](RED_TEAM.md) |
| First Terra/Luna active-turn pilot | Five model turns verified. In authorized simulation, Sol and Terra used the current title in the same turn. In this first Luna pilot, independent work and chat output completed. Later Luna repeat is recorded separately. [Pilot](PILOT.md) |
| Follow-up after partial answer | 48 answers blindly reviewed in three conditions. Adequate outcomes: 16 baseline, 13 skill, 12 plugin. Correct follow-up on six open decisions: 4, 1, 1. Final format errors are separately documented. [Results](RESULTS.md) |
| Decision-tool example | 16 controlled turns complete. Candidate rejected. With current package Luna used the answer in two of three permitted turns. With added example it fell to one. Sol remained 3/3. [Pilot](PILOT.md) |
| Continue from published source answer | Eight real model continuations blindly reviewed. Dual independent matching tied one source answer to 1 baseline, 3 skill, and 4 plugin questions. All eight answers were used and seven final outputs were adequate. [Results](RESULTS.md) |
| Ask only for the remaining decision | 64 answers blindly reviewed. Both candidate formats achieved correct follow-up in 8/8 and adequate output in 15/16. Held-out 52-case validation was prepared. [Results](RESULTS.md) |
| Fifth independent 52 cases | Candidate below 47/52. 113 attempts and 108 independent scores. Both candidates had an optimistic ceiling of 46/52, so prior package was selected. [Results](RESULTS.md) |
| Local model coverage | 19 local comparisons and demos complete: 304 attempts, 276 technical completions, and 131 shared cases recorded. Three configurations with lower technical coverage completed 48 additional plain-text trials. [Model comparison](MODEL_MATRIX.md) · [Demos](MODEL_MATRIX_DEMOS.md) |
| Shared GPT run with current skill | Eight models, 128 technical completions, and independent review. Adequacy rose from 43 to 53 across 64 pairs. Open important decisions fell from 14 to 2. Two-condition Yelken demo recorded per model. [Scores](MODEL_MATRIX.md) · [Demos](MODEL_MATRIX_DEMOS.md) |
| Packaged plugin on eight GPTs | 47 of 48 conditions completed and blindly reviewed. Adequate outcomes stayed 17/17 across 23 matched cases. Open important decisions fell from six to two. Real tool calls were observed on eight models. [Results](MODEL_MATRIX.md) |
| Natural chat scope | Complete across 19 local configurations. All 304 conditions completed on the same eight cases, with 152 shared cases. Adequate outcomes rose 66 to 88. Necessary requests, unnecessary requests, and reading burden increased. [Model comparison](MODEL_MATRIX.md) |
| Preserve open constraints | Four local models compared. Added paragraph moved exact output from 15 to 17 of 24 and real conflict resolution from 0 to 1 of 7. Net gain missed threshold and one new scope error appeared. [Results](RESULTS.md) |
| Local plugin installation and removal | Verified offline on two Codex CLI versions. Two empty profiles, 13 files matched the archive, App Server discovered skill and tools, and installed `checkpoint` call worked. Removal cleared plugin and marketplace settings while preserving inbox bytes. [Pilot](PILOT.md) |
| SQLite interruption and shared inbox | Four interruption cases recovered correctly. 200 synthetic decisions completed with up to 12 threads: 186 answers, 14 cancellations, 20 old versions, and 16 single-winner conflicts. [Red-team results](RED_TEAM.md) |
| Two channels answer same decision | 24 offline scenarios complete. One current answer survived each conflicting pair. Six equal pairs converged on the same value. [Red-team results](RED_TEAM.md) |

The study window closed at 2026-12-08 01:18:27 UTC. The 0.1.0 archives, source repository, measures, and demos were ready for user review. See [installation and review](PILOT.md) and [results](RESULTS.md).
