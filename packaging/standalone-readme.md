# IntentSift standalone skill

For a local Codex project, extract the `intent-sift/` directory under
`.agents/skills/` in that project. The resulting path is
`.agents/skills/intent-sift/SKILL.md`. Invoke `$intent-sift` from the project.
Other hosts use their own skill directory and invocation. [Codex skill discovery](https://learn.chatgpt.com/docs/build-skills#where-codex-loads-local-skills)

The standalone skill uses the host's question mechanism. The local plugin adds
the private inbox, its Python 3.9+ runtime and instructions for tool use. MIT is
the draft outbound license for user review.
