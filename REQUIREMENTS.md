# IntentSift software requirements

The 24-hour study began at 2026-12-07 01:18:27 UTC. Its review target was 2026-12-08 01:18:27 UTC, or 04:18:27 in Istanbul and 02:18:27 in Madrid. The study was called Uncertainty Plugin. The product name is IntentSift.

## Requested behavior

- **R01** Detect explicit and implicit uncertainty in context, including uncertainty that affects what the user wants and the form of the requested output.
- **R02** Improve alignment with the user's intent while reducing questions, unnecessary interruptions, and repeated requests for information.
- **R03** Ask a focused follow-up when information that would change a decision is still missing. Otherwise, proceed through research, context, reversible assumptions, or presenting options when those are sufficient.
- **R04** Handle uncertainty in the opening request and uncertainty that emerges while an agent such as Codex is working.
- **R05** Route uncertainty that arises during work through a channel independent of the ongoing task. Continue unaffected steps while waiting. When the user responds, associate the answer with the right task and current state.
- **R06** Let the user select and configure a communication channel. The same session is the default. Evaluate suitable integration paths for email, Telegram, WhatsApp, and similar channels. The user decides whether to use an external channel live.
- **R07** Let the user set a low, medium, or high visibility threshold. Low shows every level, medium shows medium and high, and high shows high. Classify uncertainties by importance and list them at the requested threshold.
- **R08** Distinguish uncertainty the agent can resolve from uncertainty requiring a user preference or decision. Let the user assign resolution ownership by importance. A resolution preference does not expand existing authorization.
- **R09** Offer practical, detailed, and research-oriented resolution methods. Where appropriate, the method changes steps attempted before asking, explanation depth, and research effort.
- **R10** Implement a model-independent behavior contract as a downloadable skill and an installable plugin. Verify behavior and integration capabilities separately across AI systems.

## Study and delivery

- **R11** Run the work as a 24-hour active target. Review relevant papers, benchmarks, open-source repositories, and ELEPHANT.
- **R12** Select at least 50 scenarios from challenging public benchmarks. Record sources, reuse terms, and adaptations.
- **R13** Test initial designs. Remove weak designs and replace them with alternatives based on measured problems. Record decisions, comparative results, and failed attempts.
- **R14** Test the skill and plugin separately against current behavior. Test assumptions and red-team challenging scenarios.
- **R15** Start user-experience work after benchmark results are sufficient. Measure useful progress, question frequency, repetition, clarity, and effort to answer. Human feedback is separately required to assess satisfaction.
- **R16** Prepare a suitable product name, an open-source first release candidate, a local repository ready for GitHub transfer, and downloadable skill and plugin packages. The user reviews the work at the end of the 24-hour study. Publishing on GitHub and uploading to ChatGPT are later steps.

## Communication repair and process tracking

- **R17** Measure collaboration and communication quality in addition to uncertainty detection. Detect mismatch among the request, expected result, and actual result.
- **R18** Review scientific evidence from couple communication and conflict resolution research. Record sources, evidence strength, assumptions for adapting methods to human-AI tasks, and testable measures.
- **R19** Understand a user correction or changed preference. Realign affected work and success criteria, continue independent work, and verify the current result.
- **R20** Compare how brief intent reflection, concrete description of mismatch, and applying corrections affect alignment and user effort.
- **R21** Maintain an updated changelog and readable process graph. At each experimental cycle, check current status, evidence, next step, and links to user requirements.
- **R22** Run main model experiments through the existing ChatGPT subscription. Compare baseline behavior, the skill, and the plugin on 52 new scenarios with GPT-6.1 Sol. Also run the same development examples on GPT-6.1 Sol, GPT-6.1 Terra, and GPT-6 Luna.
- **R23** After fixing the release candidate, inventory all available GPT models in the Codex model selector and text-generating GPU models on the device. Record access and technical blockers per model.
- **R24** Run the same task, context, and follow-up messages with the skill on and off for each model. Match conditions for adequate outcomes, necessary and unnecessary questions, repetition, duration, and technical completion. State whether each run is local or hosted.
- **R25** Before GitHub review, prepare model scores, a preselected shared demo flow for each model, and untested cases in the source repository. Keep results ready for release.

## Hypotheses to measure

1. A short question that explains how the answer changes the result produces a more accurate and shorter answer than a generic question in the same context.
2. When the expected result was misunderstood, briefly reflecting the affected criterion and applying the correction reduces the initial error and repeated questions.
3. Acknowledging the user's difficulty and assessing the claim against evidence reduces agreement with an unsupported assumption while remaining courteous.
4. Associating an in-conversation correction with the right task and decision version reduces the chance of applying an old answer to the wrong work.

## Evidence against requirements

| Requirement | Review status |
| --- | --- |
| R01 | The same source requests were compared in three conditions. Both packages passed the threshold in one GPT-6.2 Sol selection. In the next 52 cases, adequate outcomes were 39 baseline, 39 skill, and 38 plugin. [Results](RESULTS.md) |
| R02 | Unnecessary questions, repetition, missing high-impact decisions, and visible question length were measured. Results varied by model and case type. [Question burden](RESULTS.md) |
| R03 | In a controlled continuation test, the correct question enabled a prepared simulated answer. After a partial answer, both packages lagged baseline behavior when asking a second necessary question. [Follow-up and continuation](RESULTS.md) |
| R04 | In a real Codex turn, the model read a simulated user decision from the local inbox while an independent check continued. [Active-turn pilot](PILOT.md) |
| R05 | The current task, decision, and version were associated with the answer and applied in the same active turn for Sol and Terra. A later repeat confirmed the behavior in two of three permitted Luna turns with the current package. [Same-turn trials](PILOT.md) |
| R06 | Chat is the default channel. An authorized Telegram sidecar was tested with a local simulation. Live account setup and real messaging await a later review. [Channel guide](README.md) |
| R07 | The packaged tool applied low, medium, and high thresholds across 72 combinations. The required question stayed separate from the visible list. The standalone skill produced the correct list in 35/36 cases across three GPT models and 16/48 across four local models. [Packaged settings](PILOT.md) · [Model results](RESULTS.md) |
| R08 | Resolution ownership was evaluated at each importance level. Authorization boundaries and unaffected work were preserved. [Settings trial](PILOT.md) |
| R09 | Practical, detailed, and research-oriented settings were tested with the real packaged tool. The client performed research and local inspection steps. [Method pilot](PILOT.md) |
| R10 | The downloadable standalone skill and local Codex plugin are separate archives. Temporary installation and installed-tool calls were verified on two Codex CLI versions. Uploading to a ChatGPT account is a later distribution step after user review. [Package pilot](PILOT.md) |
| R11 | The 24-hour study start and end are recorded. ELEPHANT, communication repair, and similar open-source implementations were reviewed. [Research](RESEARCH.md) |
| R12 | Separate selections of 52 cases were made from published sources. Revisions, selection summaries, and source reconstruction methods are recorded. [Comparison data](bench/README.md) |
| R13 | Ineffective designs and instructions were dropped. Question selection, explicit output verification, candidate selection, and negative results appear in the changelog. [Changelog](CHANGELOG.md) |
| R14 | Baseline, skill, and plugin were compared. Tests included false authority, stale answers, explicit user corrections, and concurrent decisions. [Red-team tests](RED_TEAM.md) |
| R15 | Both packages passed 47/52 in one GPT-6.2 Sol selection. Question burden, repetition, usable first work, and local answer handling were then measured. Other models and selections fell below the threshold. Volunteer user data is still needed to assess satisfaction. [UX method](EXPERIMENT.md) |
| R16 | A local IntentSift 0.1.0 release candidate and GitHub-ready source directory are prepared. The MIT license is a draft. GitHub publication and ChatGPT upload await user review. [Package pilot](PILOT.md) |
| R17 | Accurate reflection of user preferences and correction of concrete output were measured separately. Shared verified facts were tested for cases in which people describe the same event differently. [Communication repair results](RESULTS.md) |
| R18 | Methods from couple communication and repair research were identified. Evidence for each method is recorded separately from the model hypothesis. [Scientific sources](RESEARCH.md) |
| R19 | A new user preference superseded an old inbox answer. The current version was verified and the independent check completed. [Technical results](RED_TEAM.md) |
| R20 | Intent reflection, question phrasing, and concrete output were measured separately. With a mandatory readback rule, the number of concrete corrections stayed constant. On new complaint cases, the skill supplied correct content in 24/24 matched pairs and preserved visible format in 17. [Reflecting corrections](RESULTS.md) · [Complaint cases](RESULTS.md) |
| R21 | Study and use graphs were updated with live work, failed trials, and archive decisions. [Process graph](PROCESS.md) · [Changelog](CHANGELOG.md) |
| R22 | Main comparisons ran through the existing ChatGPT subscription. Two 52-case selections were run with GPT-6.1 Sol. GPT-6.2 Sol, GPT-6.1 Terra, and GPT-6 Luna were measured on another shared set of 52 cases. Initial broad calibration ran on local GPU. [GPT-6.1 Sol study](RESULTS.md) · [Three-model comparison](RESULTS.md) |
| R23 | All eight GPT models in the selector were run on the existing ChatGPT subscription. Real GPU runs were completed for all 19 local generation configurations. [Model inventory](MODEL_MATRIX.md) |
| R24 | Eight GPT models completed and were independently reviewed on 128 shared conditions. Three plugin comparisons completed 47 of 48 conditions. Locally, 276 of 304 structured attempts across the same eight cases and all 304 natural-chat attempts completed. [GPT skill study](MODEL_MATRIX.md) · [GPT plugin study](MODEL_MATRIX.md) · [Local model comparison](MODEL_MATRIX.md) |
| R25 | Scores and actual two-condition demos for preselected M07 are ready for 19 local configurations and eight GPT models. Current packaged-plugin demos are also recorded for eight GPT models. [Local demos](MODEL_MATRIX_DEMOS.md) · [GPT skill demos](MODEL_MATRIX_DEMOS.md) · [GPT plugin demos](MODEL_MATRIX_DEMOS.md) · [Scores](bench/model-matrix-scores.json) |
