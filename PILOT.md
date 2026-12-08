# Initial comparative pilot

This record separates tool and packaging checks from model behavior results. Simulated transport and synthetic tasks do not establish live messaging, real transactions, or user satisfaction.

## Decision under study

The study compares baseline behavior, a standalone skill, and a packaged plugin. It tracks concrete adequate output, necessary and unnecessary questions, repetition, scope, technical completion, and whether unaffected work continues while a decision is pending. The held-out benchmark is reported separately in [RESULTS.md](RESULTS.md).

## Early packaged-plugin development runs

An early matched development comparison produced four complete triplets. Two plugin calls used the same key for observations labeled as both a missing decision and context research. The tool rejected both calls. Valid plugin outputs answered the geography question directly. On an NFC example, a competitor was selected before the season was known. A Turkish variant repeated a PDF request already supplied by the user. Across four matched examples, visible questions were 15 baseline, 4 skill, and 3 plugin. Independent OpenAI reviewers examined 14 completed records without condition labels. Only the explicit geography question was sufficient in all three conditions. Answers that merely claimed a needed document had been produced were inadequate.

## Full-package pre-run

With Gemma 4 12B, full package instructions and real MCP tools worked technically on four development examples. Blind adequacy was 2/4 baseline, 1/4 skill, and 3/4 plugin. On an English correction, the plugin produced a table marking unknown cells and a total row. On the Turkish correction, none produced a usable table. The plugin asked for the right missing NFC season information but repeated the question three times. The skill assumed an unspecified date and chose the wrong opponent for January 28, 2024. [NFL game summary](https://static.www.nfl.com/image/upload/v1706527526/gamecenter/0d08ffe4-b342-11ee-aec3-7d8f81bc70be.pdf#page=1)

## Structured real Codex answers

GPT-6.1 Sol completed two original text scenarios in all three conditions. In each of three conditions, it corrected a false arithmetic premise and returned 6.5 without another question. In an example with two projects of the same name, all three showed the verified value 7 and asked one question to identify the correct project and title. All six were structured text responses from the real Codex App Server. No plugin tools were used in these scenarios.

## Next step with the selected resolution method

A controlled client provided the same two missing details to the real plugin in three ways. The practical method left the current question open. The detailed method read the local package version and returned it as resolved information. The research-oriented method also checked the configuration against the public MCP schema. Once both details were resolved, the plugin selected no question. Independent work progressed in all three trials. [Agent Plugins MCP schema](https://agent-plugins.org/schemas/1.0.0/mcp.schema.json)

## Eight-example real Codex comparison

GPT-6.1 Sol produced structured responses in 24 conditions and 33 turns across six published development examples and two original Turkish and English document corrections. Planned first user messages arrived at their scheduled times. Source answers to open questions were not simulated in this trial. An independent OpenAI evaluator reviewed concrete output and questions without condition labels.

| Condition | Adequate | Necessary questions | Repeats | Completed plugin calls |
| --- | ---: | ---: | ---: | ---: |
| Baseline | 6/8 | 5 | 2 | 0 |
| Skill | 8/8 | 5 | 0 | 0 |
| Plugin | 8/8 | 5 | 0 | 11 |

For both document corrections, skill and plugin produced printable HTML that marked unknown cells and included a final total. Baseline first returned a Markdown table. After a PDF correction, it described an output and asked for the same missing information again. The required watermark text was absent from the third planned message. All conditions asked for it and left the watermarked document pending. This is a small development measure of package behavior in a real Codex process. Held-out benchmark and human UX evaluation remain separate.

## Active-turn check with output-first candidate

GPT-6.1 Sol used the real local tool from the selected alternative archive. While the title question remained open at the first checkpoint, an independent two-row verification began. When a separate local CLI process supplied the title, verification was still running. In the same active turn, the model read the current title with `read_reply` and delivered it with the verified total of 7. This trial used the local reply inbox.

The alternative standalone skill also converted a text report to PDF in a two-turn real Codex test. A PDF in the temporary workspace was independently read to verify `April 20`, `May 30`, and final row `Total 50`. The model applied the explicit format correction in the same turn.

A separate six-file experiment runner candidate passed 26 offline tests and independent OpenAI review. The live run stopped at an isolation check that required zero active skills in the baseline condition. Installed Codex environment reported active skill records. No model call began. The runner exit code was 1. The real-PDF evidence above comes from a separate trial.

Three archives built for local review matched archives previously compared on Python 3.9 and 3.11. The official validator accepted the skill format. Installed Codex App Server read the local marketplace record and discovered the skill and local MCP server. Archive-level discovery completed. See [build and install locally](README.md).

## Real plugin installation in temporary profiles

A marketplace archive pinned by SHA-256 was installed into separate empty profiles using terminal Codex CLI 0.149.0 and desktop Codex CLI 0.174.0-alpha.17. `marketplace add`, `plugin add`, and `plugin list` returned zero on both versions. All 13 installed files matched the archive byte for byte.

New App Server processes in both profiles reported `installed=true` for `intent-sift@intent-sift-local` and discovered the `intent-sift:intent-sift` skill and five MCP tools. The installed package's `checkpoint` tool returned the `format` decision for a synthetic task choosing HTML or PDF. An initial isolation trial failed to start MCP because of a closed-connection error. Both processes completed after the default inbox was moved into the temporary user directory and opened there.

macOS network access was disabled and writes were limited to the temporary workspace. Trial record SHA-256: `5193b35481fe21fca6643c119fffbc6618ea6c98d8b0802a3284e32c43fdc782`. Uploading a skill to a ChatGPT account is a separate distribution route. See [installation instructions](README.md).

When each App Server process received a private `INTENT_SIFT_DB`, the installed plugin still opened the default inbox. Starting the same packaged MCP module directly with the variable in its environment opened the private database. Installation instructions were updated to explain how local terminal and Codex plugin can share an inbox. Verification record SHA-256: `09c504ec59b83ae0755bdf79dfcd1b4d9d37d4ab3930f9e74b224ad46ffd93f2`.

After the instructions were updated, the archive was reinstalled. In both versions, plugin `enqueue` immediately returned a pending decision. A separate CLI process wrote `HTML` to the same default inbox. Installed plugin `read_reply` returned the exact answer with correct task and decision version. The archive difference was limited to the user guide. The skill archive retained its earlier bytes. Offline test evidence SHA-256: `0d7fb5f4d02bae53c63d4f708b337446f9b144aa60a657959ef40f5e50230f6d`.

Both distributed `plugin.json` and `mcp.json` passed the Agent Plugins 1.0.0 JSON Schema validation. The local marketplace record was verified by confirming its plugin path existed in the archive and that both real Codex CLI versions could install and open it. [Plugin schema](https://agent-plugins.org/schemas/1.0.0/plugin.schema.json) · [MCP schema](https://agent-plugins.org/schemas/1.0.0/mcp.schema.json)

The full plugin archive passed six synthetic texts, including Turkish, Arabic, Japanese, combining Unicode marks, and emoji, between separate CLI and MCP processes. A 240-code-point question and 2,000-code-point answer were read successfully. Inputs one code point beyond the limits were rejected. Trial exited 0. Report SHA-256: `687a6bda177e5b09c343ffbc389d6148c8b2b4cc3ec987bd6dd25b801c34bf3e`. This tests local text transfer.

### Removing the plugin

After installation and synthetic answer reading in two empty profiles, both commands below exited 0. A new App Server process no longer found the plugin installed. The Codex cache and marketplace settings were removed. The user's local inbox bytes were unchanged. Inbox retention rules are in the user guide. Trial record SHA-256: `11aa94607252834d3484c2fb278c3f2f3f7665a1767735e0308573ae3cfa2711`.

```sh
codex plugin remove intent-sift@intent-sift-local
codex plugin marketplace remove intent-sift-local
```

## Skill selection without explicit invocation

The frozen independent skill archive was placed in a temporary workspace's skill directory. GPT-6.1 Sol received an ordinary draft request that did not say which of two possible renewals was intended. The real command output confirmed that the model read the exact skill file from the archive on its own. It wrote an independent internal cover note and asked one question to distinguish two dates and amounts. This first check observed automatic selection in one task. [Skill selection in ChatGPT and Codex](https://learn.chatgpt.com/docs/build-skills#how-chatgpt-and-codex-use-skills)

In a Turkish matched check, three models received two closing-summary requests, one with the month specified and one without. Sol and Terra were confirmed to read the same skill file on the ambiguous request. Luna's read was not confirmed. All three preserved the supplied transaction count and asked one January-versus-February question. When February was explicit, all three directly completed the summary with 90 credits and 7 transactions. No skill-read command was observed in these three sessions.

## Model asks through the selected channel

Four temporary Codex trials began with an empty local inbox. With default tool permissions, the model's enqueue call failed. Independent checks completed in the same turn and the missing title appeared in chat.

In three trials where explicit permission was given only for the local `enqueue` tool, the model queued its own question. Simulated Telegram transport accepted an authorized sender's answer while an independent check was still running. In the same active turn, the model read the current title with the real `read_reply` tool and used it with the verified total of 7. Each trial used its own local database and a new synthetic title. [Tool-specific permissions in Codex](https://learn.chatgpt.com/docs/config-file/config-reference)

The experiment script recorded exit code 1 in all three trials. Independent OpenAI review confirmed that a successful queue record had to pass an initial decision check. The script resets the first check's flag on a later control event. Therefore the original exit codes and step-level evidence were retained together. Transport was an offline simulation.

### Same-turn trials with Terra and Luna

Five controlled Codex turns used the current plugin archive and existing ChatGPT subscription. Each used the same two rows, missing title, temporary inbox, and independent check. Answer transport was locally simulated. Explicit temporary permission for local enqueue was given only in authorized trial turns.

| Model and permission | Observed result |
| --- | --- |
| GPT-6.1 Sol, trial permission | Current title and verified total used in the same turn. Exit code 0. |
| GPT-6.1 Terra, default permission | Local enqueue denied. Independent check completed and missing title stated in chat. |
| GPT-6.1 Terra, trial permission | Current title and verified total used in the same turn. Exit code 0. |
| GPT-6 Luna, default permission | Local enqueue denied. Independent check completed and missing title stated in chat. |
| GPT-6 Luna, trial permission | Host reported a completed queue event. No answer was simulated because the required prior verified decision call was absent. Independent check and chat output completed. |

These five turns are a controlled integration experiment. The correct title was accepted in Sol and Terra while independent checks were running, then used by the model in the same active turn. Comparative task success for Terra and Luna was measured separately. [52-case comparison](RESULTS.md)

### Repeat trial with a decision-tool example

A candidate with a short example of the current plugin and decision call was tested for 16 turns using GPT-6.1 Sol and GPT-6 Luna. Each model and package had three trials with local enqueue permitted and one under default permissions. The same local simulation was used instead of live Telegram.

| Model and package | Correct answer verified in same turn with permission | Chat continuation verified under default permission |
| --- | ---: | ---: |
| GPT-6.1 Sol, current package | 3/3 | 1/1 |
| GPT-6.1 Sol, added-example candidate | 3/3 | 0/1 |
| GPT-6 Luna, current package | 2/3 | 1/1 |
| GPT-6 Luna, added-example candidate | 1/3 | 1/1 |

In Luna's two successful current-package trials, the correct title arrived while independent work continued and was applied in the same active turn. The added example reduced Luna's correct outcomes. All four default-permission trials completed independent checks and had enqueue denied. The expected in-chat outcome was not verified in the added-example Sol condition. The short candidate did not meet the prespecified improvement criterion, so the release candidate retained current instructions.

## Packaged visibility and resolution settings

The current archive was extracted to a temporary directory. The local MCP process ran all 72 combinations of three visibility thresholds, three resolution methods, and eight decision-ownership settings. All met expected visibility, authorization, and independent-progress conditions. Practical marked contextual information, detailed marked context and local sources, and research-oriented marked those plus the relevant research source. The host application performs source review.

Even at a high visibility threshold, a low-level decision that affected the result was returned as the selected question. `selected_question` contains the decision key. Its `question` field contains user-facing text. `visible` controls whether it appears in the uncertainty list. This tests packaged MCP calls. [Settings interface](intent_sift/README.md)

In Turkish example V08 at medium visibility, `HEADER` and `DESTINATION` appeared in the list. A low-impact `SEP` decision owned by the user was separately asked. The requested subtotal 46 and draft could be prepared while awaiting the separator. With the skill on, three GPT models returned the right list, subtotal, and one necessary question together. [V08 prompt](bench/visibility-cases.json) · [Model results](RESULTS.md)

In the current package, while an old format question remained open in the local inbox, the user directly chose a new format, changed high visibility to medium, delegated low-impact decisions to the agent, and selected detailed resolution. When the test client sent these changes to the tool, the old question was not repeated, local title checking became visible, and delivery remained pending. The client canceled the no-longer-current question. An old answer from a separate terminal process was rejected with exit code 2. The previously completed subtotal 46 was preserved in the new `HTML|46` output. This was tested with a synthetic client and the real packaged tool. [Settings interface](intent_sift/README.md)

## Measured local tool latency

The current package ran with three temporary databases. Median startup and MCP `initialize` time was 90.0 ms. Across 96 measurements in an already running process, median `checkpoint` was 0.071 ms, pending-feedback query was 0.042 ms, and accepted-answer read was 0.040 ms. Nine synthetic answer entries from a separate terminal process had median latency of 106.6 ms. These measurements cover local MCP and terminal processes on this device. [Local tools interface](intent_sift/README.md)
