# IntentSift for AGENTS.md

This is a self-contained, policy-only integration for hosts that discover
`AGENTS.md`. It needs no Python runtime, MCP server, account, subscription or
external queue. This installation route has not been benchmarked; measurements
of the standalone skill or plugin do not establish results for this route.

Extract `intent-sift-agents-md.zip` into a temporary directory. Merge the
`## IntentSift task decisions` section from its `AGENTS.md` into the appropriate
project instruction file. Keep the project's existing instructions; do not
replace its file with the archive's file. If there is no instruction file,
create one in the scope documented by your host. Resolve conflicts with the
project's governing policy before use. Keep the accompanying license.

To verify discovery, consult your host's documentation for instruction lookup,
scope, precedence and reload behavior, then open a fresh session in the intended
project directory. Inspect its loaded instruction sources when available and
confirm that the target file and IntentSift section were loaded. If the host
does not expose sources, ask it to identify the loaded heading as a smoke check;
this is not independent proof of discovery or a quality benchmark. Do not assume
that every host discovers this filename or loads it on every turn. No particular
discovery command or automatic reload is promised.

To uninstall, remove only the `## IntentSift task decisions` section and its body,
leaving the project's other instructions intact. Start a fresh session or follow
your host's documented reload procedure. This route creates no background
service, database or queue to remove.

The repository-root `AGENTS.md` governs IntentSift development. It is separate
from this installable section and is not included in this archive.
