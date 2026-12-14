# Distribution

- Identity: few-pdf2label, maintained by few few soft; fork of Carson's Labelizer4x6. Preserve the GPLv3 license, credits, historical links, and About this fork section of the English README.
- Source-based distribution with uv, Python 3.11 or 3.12, pyproject.toml, and a tracked uv.lock. Installation: uv sync --locked --no-dev. Launch: uv run --locked --no-dev few-pdf2label.
- Single GUI entry point [project.gui-scripts] few-pdf2label = "app.main:main". No argparse CLI, aliases, PyInstaller, standalone installer, or binary distribution infrastructure.
- Hatchling: verifiable wheel and source distribution; include modules, icon, required resources, and license. Preserve the icon and its reproducible generation; prefer native Qt icons where appropriate.
- Original artwork in assets/references is CC BY 4.0 with attribution to FewFewSoft, subject to the scope in its LICENSE. Preserve that notice in distributions containing runtime artwork or derived icons; keep the root GPLv3 license intact. Generate application icon variants reproducibly from elfew-pointing.png, not the historical parcel icon; include required runtime resources in wheel and sdist and verify installed startup.
- Development tooling: uv Dependabot, tag-triggered Release workflow creating a GitHub draft release, pre-commit configuration, and quality tools. Do not describe these mechanisms as test CI if no such CI exists.
- Current inherited version: 2.0.0. First planned fork-specific release: 1.0.0, with a fork-specific changelog. Preserve GitHub fork lineage and attribution; origin points to the fork and upstream to the original project during authorized preparation. No implicit publication or remote changes.
- Windows is the primary target; cross-platform desktop support is not guaranteed. Before release, validate native Windows and printing through an external reader, including revealing the file in Explorer and verifying barcodes.
