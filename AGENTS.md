# IntentSift development

These are contributor instructions for this repository. The installable policy
for other projects lives in `integrations/agents-md/AGENTS.md`; keep it distinct
from these instructions and do not distribute this file as the integration.

Use the Python standard library and keep changes scoped. Preserve existing user
edits. Do not change runtime behavior, the canonical skill, scoring, benchmark
inputs or experimental data as part of packaging or documentation work.

Run the offline test suite from the repository root:

```sh
python3 -m unittest discover -s tests
```

Build deterministic distributions and the local marketplace with:

```sh
python3 packaging/build.py --output dist
```

The targeted release regression can be run separately with:

```sh
python3 -m unittest discover -s tests -p test_packaging.py
```

The runtime uses Python 3.9+; CI covers supported Python 3.10 through 3.14 on
Ubuntu. Tests use offline synthetic fixtures and need no model access, secrets,
subscription or third-party Python packages. Do not run networked benchmarks or
billable model commands for ordinary tests. In a connector task, let the connector
run its specified acceptance checks once; run targeted checks only to debug.

Preserve benchmark inputs and release evidence byte-for-byte, including frozen
archives, logs, signatures and measured source inputs. Do not overwrite historical
results or imply new measurements from packaging checks. The three measured
v0.1.0 archive hashes are pinned in `tests/test_packaging.py`. Keep archive member
paths, deterministic ZIP metadata, allowlists and symlink/output safety checks.
`packaging/plugin-readme.md` is the frozen README used by the plugin and
marketplace, independent of future edits to the repository landing README.

Keep the portable integration policy-only and document its evidence limits.
Public release, publication, commits, pushes, account changes and billing changes
require their own explicit authorization; a successful local build is not a
published release.
