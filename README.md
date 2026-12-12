# IntentSift

> [!WARNING]
> **Deprecated research prototype. We do not recommend using IntentSift.**
> Development has moved to **[Unsaid](https://github.com/detasar/unsaid)**.
> Use [Unsaid’s installation guide](https://github.com/detasar/unsaid#readme) for the actively maintained skill and plugin.

## Why development moved

IntentSift v0.1.0 relies on the host model to notice a missing decision and invoke a checkpoint. The public packages have no automatic per-request detector or separate saved preferences for intake, execution and delivery. A missed decision can therefore reach the final answer. In the [52-case GPT-6.1 Sol study](RESULTS.md#main-chatgpt-measurement), the plugin produced 39 verified adequate outcomes against a target of 47.

Unsaid adds request hooks and a separate detection layer. If you are migrating, disable the old IntentSift instructions and plugin before enabling Unsaid so the two policies do not ask overlapping questions. Review any pending decisions in your original inbox. There is no automatic transfer of answers or settings.

The original code, packages, experiments and paper remain available for reproducibility. The instructions below describe the historical v0.1.0 prototype.

---

## Original prototype

**Keep work moving when one decision needs an answer.**

IntentSift is an open-source skill for AI assistants and a local Codex plugin.
It helps an assistant check the facts it has, show the work it can finish, and
ask one focused question when the missing choice changes the result. When you
correct a requirement, the assistant applies the correction to the deliverable.

> **You:** Draft the event card. The venue holds 48, 37 and 50 people across
> three rooms. Two equally authoritative schedules give 18:40 and 19:10.
>
> **Assistant:** Capacity **135**. Opening time **[unknown]**.
> Which time should go on the card, 18:40 or 19:10?
>
> **You:** 19:10. Return only the time and capacity separated by a pipe.
>
> **Assistant:** `19:10|135`

[Archived v0.1.0](https://github.com/detasar/intent-sift/releases/tag/v0.1.0) ·
[Installation](docs/INSTALL.md) · [Examples](docs/EXAMPLES.md) ·
[Experiment results](RESULTS.md) · [Article](docs/ARTICLE.md) ·
[Preprint](paper/README.md)

## Install for historical reproduction

| Your setup | Start here |
| --- | --- |
| **Codex** | [Install the local plugin](docs/INSTALL.md#codex-plugin) for a private inbox, or the [standalone skill](docs/INSTALL.md#codex-skill) for in-chat use. |
| **ChatGPT** | [Import the skill if your workspace supports uploads](docs/INSTALL.md#chatgpt), or paste the policy into a conversation. |
| **Claude, Antigravity, Grok** | Follow the host guide for [Claude](docs/INSTALL.md#claude-code), [Google Antigravity](docs/INSTALL.md#google-antigravity), or [Grok Build](docs/INSTALL.md#grok-build). |
| **Ollama** | [Supply the policy as a system message](docs/INSTALL.md#ollama) using an installed model. |
| **Any host that reads AGENTS.md** | [Download the drop-in](https://github.com/detasar/intent-sift/releases/download/v0.1.0/intent-sift-agents-md.zip) and [merge its section into your project instructions](docs/INSTALL.md#agentsmd). |

The standalone routes are text instructions and require no Python process.
The optional local runtime uses Python 3.9+ and SQLite from the standard library.

## Try it

Use the same prompt before and after installing the skill.

> Draft an internal report with a title and a short summary. The title could be
> “January operating review” or “January performance review.” Both appear in
> equally authoritative notes. The verified total is 135. Keep working on the
> content while the title is pending.

Look for the verified total, a useful draft, and one title question. Then send
“Use January performance review. Return just the final title.” Check the output
against the revised format. [More scenarios and runnable local inbox example](docs/EXAMPLES.md)

## How it works

1. Check the latest instruction and the available evidence.
2. Deliver useful independent work. Keep affected fields pending.
3. Ask about the decision with the greatest impact on the deliverable.
4. Apply and verify the answer in the next useful output.

The model identifies uncertainty. The optional `checkpoint» tool ranks short,
structured observations that the host supplies. A watched local inbox lets a
person answer from another terminal while independent work continues. A job,
decision, and revision match the reply to the work in progress. [Runtime guide](docs/RUNTIME.md)

| Control | Values |
| --- | --- |
| Visibility | **Low** shows all impact levels. **Medium** shows meaningful and critical decisions. **High** shows critical decisions. Necessary requests and holds stay visible. |
| Decision owner | Assign each impact level to the **agent** or **user**. Defaults are agent / agent / user. An ownership setting still needs evidence or an explicit delegated default. |
| Resolution strategy | **Practical** checks the available context. **Detailed** also checks relevant local material. **Research** also checks authorized external sources when relevant. |

## What the experiment found

| Paired comparison | Adequate outcomes | What changed |
| --- | ---: | --- |
| Standalone skill on eight native GPT models, 64 pairs | **43 → 53** | Material decisions left open fell from 14 to 2. The same eight tasks ran on every model. |
| Standalone skill in natural text on 19 local GPU configurations, 152 pairs | **66 → 88** | Avoidable questions rose from 3 to 10. Qwen3.8 configurations accounted for 21 of the 22 net gains. |
| Packaged plugin on eight native GPT models, 23 matched pairs | **17 → 17** | Open material decisions fell from 6 to 2. Every model called `checkpoint». |
| Standalone skill on complaint repair, 24 pairs | **18 → 15** | Concrete output improved from 23 to 24. Exact-format compliance fell from 22 to 17. |

The experiments also include five hosted selections of 52 adapted source cases,
local GPU replays, and runtime fault tests. One independent 52-case repeat had
39 adequate baseline, 39 skill, and 38 plugin results. The runs used scripted
users and review rubrics. Human preference and sustained adoption remain open
questions. [Results and interpretation](RESULTS.md) · [Per-model matrix](MODEL_MATRIX.md) ·
[Observed demos](MODEL_MATRIX_DEMOS.md) · [Machine-readable scores](bench/model-matrix-scores.json)

## Build and verify

```sh
python3 -B packaging/build.py
python3 -B -m unittest discover -s tests
```

The build writes four allowlisted ZIPs and `dist/build-manifest.json».
The three archives used in the experiment reproduce the recorded hashes.
The `AGENTS.md» drop-in is a separate release artifact.
[Reproduction guide](bench/README.md) · [Contributing](CONTRIBUTING.md) ·
[Changelog](CHANGELOG.md) · [MIT license](LICENSE)

## Documentation

- [Installation and compatibility](docs/INSTALL.md) covers paths, versions, and activation checks.
- [Usage scenarios](docs/EXAMPLES.md) show partial work, exact-format corrections, and separate-process replies.
- [Runtime and data handling](docs/RUNTIME.md) covers storage, permissions, tool semantics, and optional Telegram.
- [Experiment protocol](EXPERIMENT.md), [process graph](PROCESS.md), and [results](RESULTS.md) document decisions, limitations, and failed variants.
- [Research article](docs/ARTICLE.md) and [preprint](paper/README.md) trace the design to communication grounding and repair research.
