# Contributing

Use Python 3.10+ and `python -m pip install -e ".[dev]"` in a virtual environment.
Read REQUIREMENTS.md and docs/status.md before choosing work. Open an issue for
substantial design changes. All Python files, including tests and benchmarks,
start with `# SPDX-License-Identifier: Apache-2.0`.

New contributors can start with the pinned
[community checklist](https://github.com/cnusrini/rx_arrow/issues/1) and the
[good first issues](https://github.com/cnusrini/rx_arrow/issues?q=is%3Aissue%20is%3Aopen%20label%3A%22good%20first%20issue%22).
Each task describes its scope, relevant files and acceptance checks. Comment on
the issue before starting so contributors can coordinate.

Create feature branches from `dev`. Include focused regression tests, typed public
APIs and documentation. Run the README development checks before opening a pull
request against `dev`. Maintainers merge reviewed work into `dev`; never force-push
shared branches. Do not pad source line counts or fabricate development history,
benchmarks, clinical data, contributors or publication claims.

Tests and benchmarks must run offline by default. Only synthetic or explicitly
redistributable records may be committed; document provenance and licensing.
Never submit patient data, access tokens, restricted NLM files or licensed WHO data.
For conduct concerns, contact a repository maintainer privately through their
GitHub profile; do not post private reports in public issues.
