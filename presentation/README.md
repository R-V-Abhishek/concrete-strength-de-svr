# Project presentation

`concrete-strength-de-svr-presentation.pptx` contains 27 editable slides adapted from the professor's example, told in four sections: Background (problem, dataset, existing solutions), Why DE, Experiments (Exp 1 raw features, Exp 2 ln(age), Exp 3 ARD hyperparameter space and replication) and Conclusion. It has a slide-numbered table of contents, section tags in each footer and speaker notes on every slide. `concrete-strength-de-svr-presentation.pdf` is the offline preview, rendered through Keynote. The reference file in `../references/examples/` remains unchanged.

From the repository root, rebuild with `uv run --script presentation/scripts/build_presentation.py`. Its inline metadata pins python-pptx in an isolated environment without changing the experiment dependencies. It reads the frozen final result JSON and plots; it does not rerun experiments. The reusable `bmsce-presentation-template.pptx` is included alongside the project deck.

Confirmed faculty/course metadata, structural and visual checks, and remaining administrative tasks are recorded in `../docs/deliverable-validation.md`. The metric comparison is an editable table; plot images reproduce the original evidence. All mandatory PPT headings are covered, with Advantages and Limitations on separate slides.

`concrete-strength-de-svr-speaker-script.pdf` is the presenters' script: per-slide speech, a reading guide for every figure and table, and likely examiner questions with answers. Rebuild it with `uv run --script presentation/scripts/build_speaker_script.py` after re-exporting the deck PDF; it reads the deck PDF for thumbnails and the saved results for every number.
