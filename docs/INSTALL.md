# Installation and compatibility

Choose one instruction route first. Try the same [smoke scenario](EXAMPLES.md#quick-smoke-test)
with and without it. For the Codex plugin, the local runtime provides its own
additional tool check. The [release page](https://github.com/detasar/intent-sift/releases/tag/v0.1.0)
contains the archives, build manifest, and SHA-256 checksums. The three
measured ZIPs retain their original experiment documentation and exact bytes.
This guide accompanies their public release.

## Which route works where?

| Host | Artifact or configuration | Verification for IntentSift v0.1.0 |
| --- | --- | --- |
| Codex CLI | Skill directory or local marketplace | Native skill activation and matched model runs. Marketplace install, discovery, tool calls, local reply, and uninstall verified with CLI 0.149.0 and 0.174.0-alpha.17 on macOS. |
| ChatGPT | Skill ZIP if upload is available, otherwise paste the text | Workspace upload is documented by OpenAI. The hosted experiments used the GPT models through Codex. |
| Claude Code | Project skill and optional local MCP server registration | Project path and stdio registration follow host documentation. No Claude model benchmark in this release. |
| Google Antigravity | Workspace skill and optional workspace MCP entry | App and CLI paths and MCP syntax follow host documentation. No Antigravity model benchmark in this release. |
| Grok Build | Project skill | Project location and invocation follow xAI documentation and source. No Grok model benchmark in this release. |
| Ollama | System message with an installed model | Seventeen Ollama configurations were included in the local experiment. The optional derived Modelfile is a convenience route. |
| AGENTS.md-aware client | Merge the drop-in section into project instructions | Template and archive included. The drop-in has its own coverage and was outside the model comparison. |

## Codex plugin

Requires a local Codex CLI whose `codex plugin marketplace add --help» and
`codex plugin add --help» are available, plus Python 3.9+ in the local server
process's PATH. Use the
[marketplace ZIP](https://github.com/detasar/intent-sift/releases/download/v0.1.0/intent-sift-marketplace.zip).
Choose a new stable extraction directory and run:

```sh
mkdir -p "$HOME/intent-sift-marketplace"
unzip -n intent-sift-marketplace.zip -d "$HOME/intent-sift-marketplace"
codex plugin marketplace add "$HOME/intent-sift-marketplace"
codex plugin add intent-sift@intent-sift-local
codex plugin list
```

Start a fresh local Codex session. Select the bundled IntentSift skill or ask
Codex to use the installed IntentSift `checkpoint» tool on the quick smoke
task. The full marketplace layout and App Server discovery details are in the
[runtime guide](RUNTIME.md#build-and-install-locally). The plugin includes five
tools and a bundled supplement that explains when to call them. Keep the default
`$HOME/.intent-sift/inbox.sqlite3» path for the packaged marketplace. For a custom
path with manual stdio registration, set `INTENT_SIFT_DB» in the **server process**
and the human CLI. See [database configuration](RUNTIME.md#human-inbox-and-work-checkpoints).

To uninstall the plugin and its marketplace registration:

```sh
codex plugin remove intent-sift@intent-sift-local
codex plugin marketplace remove intent-sift-local
```

The inbox persists after uninstall. See [retention and cleanup](RUNTIME.md#human-inbox-and-work-checkpoints).

## Codex skill

From the root of a project where you want the skill, use the standalone ZIP.
For Codex, `.agents/skills» is a project discovery location. Extracting this ZIP
places `intent-sift/SKILL.md» directly under it.

```sh
mkdir -p .agents/skills
unzip -n intent-sift-skill.zip -d .agents/skills
```

If you cloned this repo, copy its `skills/intent-sift/» directory instead. Open a
fresh session and select `intent-sift» from the skills menu or invoke
`$intent-sift» in the prompt. Remove only the installed `intent-sift/» directory
to uninstall. [Codex Skills](https://developers.openai.com/codex/skills/)

## ChatGPT

Download the [standalone skill ZIP](https://github.com/detasar/intent-sift/releases/download/v0.1.0/intent-sift-skill.zip).
If your workspace shows **Skills**, go to **Plugins › Skills › Add** and
choose **Upload from your computer**. Upload the ZIP and mention IntentSift
in a new supported conversation. OpenAI lists eligible
Business, Enterprise, Healthcare, and Edu workspaces, with administrative
availability controls. The skill uses conversation context and available host
tools. The desktop marketplace, local inbox, and Telegram sidecar require a
separate local process. This GitHub release does not add a ChatGPT directory
listing. [ChatGPT skill upload and eligibility](https://help.openai.com/en/articles/20001066-skills-in-chatgpt)

If **Skills** is unavailable, paste the body of
[SKILL.md](../skills/intent-sift/SKILL.md) as the first message and ask the assistant
to follow it for the current task. Use the same approach in general-purpose
chat clients with a user-supplied instruction field.

## Claude Code

Requires an installed and signed-in Claude Code client. From the project root,
extract the standalone skill to `.claude/skills»:

```sh
mkdir -p .claude/skills
unzip -n intent-sift-skill.zip -d .claude/skills
```

Start Claude Code in the project and invoke `/intent-sift». For a personal
installation, use `$HOME/.claude/skills/» under the client that will run the
session. For cloud and Cowork, check the host's project or account skill rules.
A local personal directory by itself does not sync to cloud sessions.
[Claude Code skills](https://code.claude.com/docs/en/skills)

For Claude chat or Cowork, use the account's **Plugins** or **Customize › Skills**
page, choose the skill upload, and enable the standalone ZIP. This route depends
on cloud code execution and any workspace or role controls. The release does not
assume that account-side imports are enabled.
[Claude skill setup](https://support.claude.com/en/articles/12512180-use-skills-in-claude) ·
[Current Plugins page](https://support.claude.com/en/articles/17740565-manage-plugins-skills-and-connectors-from-one-plugins-page)

For optional MCP tools, extract the
[plugin ZIP](https://github.com/detasar/intent-sift/releases/download/v0.1.0/intent-sift-plugin.zip)
to a stable local directory with Python 3.9+ available. From the Claude Code
project, set both paths below to private local paths:

```sh
PLUGIN_DIR="/absolute/path/to/intent-sift-plugin"
INBOX_DB="$HOME/.intent-sift/inbox.sqlite3"
claude mcp add --scope local --env "PYTHONPATH=$PLUGIN_DIR" \
  --env "INTENT_SIFT_DB=$INBOX_DB" --transport stdio intent-sift \
  -- python3 -B -m intent_sift.mcp_server
claude mcp list
```

Start a fresh session and inspect `/mcp». Use the standalone skill plus the
[checkpoint guidance](../packaging/plugin-supplement.md) for manual tool use.
The standalone skill alone does not invoke the tool automatically. To remove
local server registration, run `claude mcp remove --scope local intent-sift»
from the same project. Follow your client's trust and tool permission controls.
[Claude Code MCP](https://code.claude.com/docs/en/mcp)

## Google Antigravity

Requires a local Antigravity client with workspace skills. Put
`intent-sift/SKILL.md» under the workspace's `.agents/skills/» directory.
[Download and extract the standalone ZIP](#codex-skill) using the same directory
layout. In the app or current CLI TUI, invoke `/intent-sift». If the CLI is
already running, use `/skills reload» or start a new session. Current App and CLI
documentation also list `$HOME/.gemini/config/skills/» for personal installation.
For the IDE, follow the skills location documented for your installed version.
[Antigravity skills](https://antigravity.google/docs/skills/) ·
[Customization discovery](https://antigravity.google/docs/customization-discovery/)

For optional local tools, use Python 3.9+ and the extracted
[plugin ZIP](https://github.com/detasar/intent-sift/releases/download/v0.1.0/intent-sift-plugin.zip).
Merge this entry into `.agents/mcp_config.json» for the workspace. In the IDE,
use **Manage MCP Servers** to discover the active configuration if necessary.
Replace all example paths, including the Python executable:

```json
{
  "mcpServers": {
    "intent-sift": {
      "command": "/absolute/path/to/python3",
      "args": ["-B", "-m", "intent_sift.mcp_server"],
      "env": {
        "PYTHONPATH": "/absolute/path/to/intent-sift-plugin",
        "INTENT_SIFT_DB": "/absolute/private/path/intent-sift.sqlite3"
      }
    }
  }
}
```

Restart the local session, check MCP server discovery, and explicitly test
`checkpoint». Remove the `intent-sift» entry to unregister it. The
[checkpoint guidance](../packaging/plugin-supplement.md) applies to manual tool
use. [Antigravity MCP](https://antigravity.google/docs/mcp/)

## Grok Build

Use the official xAI Grok Build client with access under your account's plan.
From a Git project's root, put the standalone skill at
`.grok/skills/intent-sift/SKILL.md»:

```sh
mkdir -p .grok/skills
unzip -n intent-sift-skill.zip -d .grok/skills
```

Start Grok Build from the project and select `intent-sift» in the slash menu.
If two skills share the name, use the project entry shown by the client.
`$HOME/.grok/skills/» is the documented user scope. In general-purpose Grok chat,
paste the [skill instructions](../skills/intent-sift/SKILL.md) for that
conversation. Grok Build's CLI instructions apply to the coding agent.
[xAI Grok Build and access](https://x.ai/build) ·
[xAI Grok Build skill locations and invocation](https://github.com/xai-org/grok-build/blob/main/crates/codegen/xai-grok-pager/docs/user-guide/08-skills.md)

## Ollama

Requires a running local Ollama server and a conversational model in `ollama list».
Use a tag that is already present. Send the exact `SKILL.md» as a system message.
This is the portable policy route, with no automatic skill discovery or inbox.
From this checkout, the example uses Python only to encode the JSON safely:

```sh
ollama list
python3 - qwen3:8b <<'PY' | curl -fsS http://127.0.0.1:11434/api/chat \
  -H 'Content-Type: application/json' --data-binary @-
import json
import sys
from pathlib import Path

skill = Path("skills/intent-sift/SKILL.md").read_text(encoding="utf-8")
prompt = (
    "Draft a venue card. The three rooms hold 48, 37 and 50 seats. "
    "Two equally authoritative schedules give 18:40 and 19:10. "
    "Use the verified seat total and leave the disputed time pending."
)
print(json.dumps({"model": sys.argv[1], "stream": False, "messages": [
    {"role": "system", "content": skill},
    {"role": "user", "content": prompt},
]}))
PY
```

Replace `qwen3:8b» with the local tag you chose. Read `message.content» from the
JSON response. Preserve role order and the system message for follow-ups. Model
and chat template affect adherence. For an interactive derived tag, create a
Modelfile with `FROM <installed-tag>» and a triple-quoted `SYSTEM» containing the
skill text, then run `ollama create intent-sift-local -f Modelfile» and
`ollama run intent-sift-local». The derived tag uses local storage. Remove it with
`ollama rm intent-sift-local» if you choose.
[Ollama Chat API](https://docs.ollama.com/api/chat) ·
[Ollama Modelfile](https://docs.ollama.com/modelfile)

## AGENTS.md

Download the
[AGENTS.md archive](https://github.com/detasar/intent-sift/releases/download/v0.1.0/intent-sift-agents-md.zip)
or open the [integration template](../integrations/agents-md/AGENTS.md).
If your project already has an `AGENTS.md», merge the IntentSift section at the
scope where you want it. Preserve existing project rules. If there is no file,
create one at the project root using the template. Start a fresh session in that
directory and run the [quick smoke test](EXAMPLES.md#quick-smoke-test).
The template uses the current conversation and needs only a client that reads
the file. To remove it, delete the section you added.
[AGENTS.md convention](https://agents.md/) ·
[Codex project instruction discovery](https://developers.openai.com/codex/guides/agents-md/)
