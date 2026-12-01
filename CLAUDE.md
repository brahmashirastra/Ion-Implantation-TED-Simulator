# Agent guide: implant and diffusion repo
Today: ion implantation, diffusion and TED simulator (flat layout, 13 self-testing modules, no pytest yet). Future: `implant-diffusion-sim`, package `implant_diffusion` (Vol I, Table of the suite). Do not rename or restructure until milestone I1 is tasked.

Scope boundary
- No imports between suite repos (oxidation, implant, device); each runs standalone.
- Nothing here models oxidation or computes an oxide thickness: oxidation supplies only a supersaturation and a growth rate (`supersaturation_override`, segregation growth rate).
- I9 exports `structure.h5` + JSON sidecar, which the device repo reads.

Upstream (private repo `brahmashirastra/tcad-plan`)
- Vol I chapter 3 (implant); suite rules in chapter 1; milestones I1 to I9 with gates V1, V2, V5 in chapter 5; benchmarks in Appendix B.
- Open questions live in `notes/CONFLICTS.md` (register, C-xx). Never edit it here; propose entries in the report.
- Find a source page: `python3 tools/find.py "<query>"` in tcad-plan, then `tools/page.sh`.

Work rules
- Load the `tcad-coding-assistant` skill, then read `.agent/always.md`. One module per task, named by milestone ID.
- `specs/` holds one spec per module (see `specs/README.md`); implement only specs with `Status: accepted`.
- `DECISIONS.md` is append-only (D-n entries); `PROVENANCE.md` traces every number.
- Public repo: nothing personal in any file or commit.

Run tests (until I1 ports them to pytest): `pip install -r requirements.txt`, then `for f in moments profiles range_tables diffusivity solver ted ted_anneal extrinsic predep damage masking electrical segregation; do python3 $f.py || break; done`. Find code: `python3 .agent/tools/ctx.py "<task>"`.
