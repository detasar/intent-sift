# IntentSift preprint

**IntentSift: Proceeding Under Consequential Uncertainty in AI-Assisted Work**

IntentSift Contributors · Version 0.1.0 · December 8, 2026

[Read the PDF](intent-sift-preprint.pdf) ·
[Download the TeX source archive](https://github.com/detasar/intent-sift/releases/download/v0.1.0/intent-sift-preprint-source.zip) ·
[Read the companion article](../docs/ARTICLE.md)

This is the repository's preprint. It has not been submitted to arXiv or
peer reviewed. The manuscript reports a 24-hour study on original
bilingual tasks, adapted external benchmark cases, and local runtime
checks. It includes successful, failed, and incomplete evaluations.

## Build the paper

With TeX Live or an equivalent distribution containing pdfLaTeX, BibTeX,
and latexmk, run from this directory:

```sh
latexmk -pdf -halt-on-error -interaction=nonstopmode main.tex
```

The build produces `main.pdf». The release preview is named
`intent-sift-preprint.pdf». The downloadable source archive contains
`main.tex», `references.bib», the generated `main.bbl», and the two PDF
figures. It builds without network access, shell escape, or access to the
rest of the repository. The source package follows
[arXiv's TeX preparation guidance](https://info.arxiv.org/help/submit_tex.html).

## Find the evidence

| Evidence | Location |
| --- | --- |
| Methods, gates, and selection | [Experiment protocol](../EXPERIMENT.md) |
| Full counts and interpretation | [Results](../RESULTS.md) |
| Per-model, per-case, and protocol-level scores | [Model matrix](../MODEL_MATRIX.md) · [Frozen score file](../bench/model-matrix-scores.json) |
| Visible outputs from local and hosted models | [Observed demos](../MODEL_MATRIX_DEMOS.md) |
| Runtime checks and faults | [Pilot](../PILOT.md) · [Red team](../RED_TEAM.md) |
| Implementation sequence | [Process graph](../PROCESS.md) · [Changelog](../CHANGELOG.md) |
| Reproduction | [Benchmark guide](../bench/README.md) |

The hosted figure reads `new_hosted_study.model_results» from the frozen
score file. Its bars use `conditions.baseline.measured.adequate» and the
same field under `skill». The local figure reads
`natural_text_matrix.by_family» and plots `flags.adequate» in baseline and
skill order. Figure labels give paired episode counts. The underlying
fixture and score file remain in their original form.

Cite the versioned release using [CITATION.cff](../CITATION.cff). Original
project materials are distributed under the [MIT license](../LICENSE).
External datasets remain with their publishers and terms.
