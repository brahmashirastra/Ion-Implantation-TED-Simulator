# Agent guide: implant and diffusion repo
Today: ion implantation, diffusion and TED simulator, package `implant_diffusion` in `src/implant_diffusion/` (milestone I1: 14 modules, 13 self-test modules ported to pytest; distribution `implant-diffusion-sim`). Legacy wrappers of the 13 self-test modules live in `scripts/legacy/` (same names and output); figures (PDF and PNG, journal style from `paperstyle.py`, D-30) come from `scripts/make_figures.py` and `scripts/make_demos.py` into `docs/figures/` (D-27, D-28); notebook plot functions live in `interactive.py`, notebooks in `examples/notebooks/` (D-29). GitHub repo name: all lowercase, `ion-implantation-ted-simulator` (maintainer, 2026-12-03, D-33). Live slider page: `site/` (same files as the oxidation repo) with `scripts/make_site.py`, published by `.github/workflows/pages.yml`; never link or name private repos there.

Scope boundary
- No imports between suite repos (oxidation, implant, device); each runs standalone.
- Nothing here models oxidation or computes an oxide thickness: oxidation supplies only a supersaturation and a growth rate (`supersaturation_override`, segregation growth rate).
- I9 exports `structure.h5` + JSON sidecar, which the device repo reads.

Upstream (private repo `brahmashirastra/tcad-plan`)
- Vol I chapter 3 (implant); suite rules in chapter 1; milestones I1 to I9 with gates V1, V2, V5 in chapter 5; benchmarks in Appendix B.
- Open questions live in `notes/CONFLICTS.md` (register, C-xx). Never edit it here; propose entries in the report.
- Access: cloud chats attach the private repo (add_repo `brahmashirastra/tcad-plan`) and clone it as its own CLAUDE.md says; run `python3 tools/find.py "<query>"` and `tools/page.sh <key> <page>` inside that clone, and read numbers from the page image.

Work rules
- Load the `tcad-coding-assistant` skill, then read `.agent/always.md`. One module per task, named by milestone ID. If that skill is not available, read `vol1/coding_skill.md` in tcad-plan (same contract).
- `specs/` holds one spec per module (see `specs/README.md`); implement only specs with `Status: accepted`.
- No spec yet for a milestone: the first task is to draft it (`Status: draft`) from its Vol I chapter and ch05 rows. It becomes `accepted` only when every benchmark row has a source (Vol I ch06) and the maintainer sets it; no code before that.
- `DECISIONS.md` is append-only (D-n entries); `PROVENANCE.md` traces every number.
- Tests: an expectation cites a printed source or an independent derivation (PROVENANCE.md), never the code's current output or a value tuned until the test passes.
- Numbers: every number in a report, README or caption comes with the command that reproduces it. New inputs and outputs get a physical-limit check (temperature below the Si melting point; dose, time and thickness not negative).
- Handoffs: a value sent to another suite repo carries its units and the convention or parameter set it was made with; the receiver refuses a mismatch.
- Shared constants: a value both process repos use comes from one row of tcad-plan's `constants/constants.csv` and cites its id; no local copies.
- Public repo: nothing personal in any file or commit.

Run tests: `pip install -e ".[dev]" && ruff check . && pytest -q`. Legacy alternative: `for f in moments profiles range_tables diffusivity solver ted ted_anneal extrinsic predep damage masking electrical segregation; do python3 scripts/legacy/$f.py || break; done`. Figures (V5): `python scripts/make_figures.py > /tmp/r.txt && diff tests/data/figures_report_expected.txt /tmp/r.txt`; demos: `python scripts/make_demos.py`. Find code: `python3 .agent/tools/ctx.py "<task>"`.
