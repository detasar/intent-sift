# Contributing to IntentSift

For a behavior report, give the host and version, model identifier, installation
route, and a minimal fictional prompt that reproduces the issue. Include the
expected visible result and the actual result. Omit tokens, chat IDs, inbox
files, private tasks, and third-party source questions. For sensitive findings,
use GitHub's private vulnerability reporting when it is available and avoid
posting the reproduction publicly.

## Local checks

```sh
python3 -B -m unittest discover -s tests
python3 -B packaging/build.py
```

Python 3.9+ and its standard library suffice for the runtime and offline
suite. The manifest records the archive contents and digests. An intentional
future policy or archive change needs a new version and a new evidence record.
Keep the original observations, including rejected and incomplete runs.

## Add an evaluation

Define the item, competing decisions, expected exact output, conditions,
and unit of analysis before running it. Use paired comparisons and keep the
scored text, transport failures, and denominators distinct. Cite public source
versions and distribute only material your contribution has rights to share.
[Reproduction guide](bench/README.md) · [Experiment protocol](EXPERIMENT.md)

Contributions are accepted under the project's [MIT license](LICENSE).
