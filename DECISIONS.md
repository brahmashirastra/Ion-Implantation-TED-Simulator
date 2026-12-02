# DECISIONS

Append-only log of choices. An entry is written whenever the assistant chooses between options a spec leaves open, or finds a result that differs from a source. Entries are never edited after the fact: when a register item is settled or a choice changes, a later entry supersedes the old one and names it. A change to an accepted spec is a new entry plus the spec edit, in the same commit as the code that depends on it.

A Chosen line containing "pending" means the decision is waiting on the maintainer; code must not depend on it as final.

Number entries D-1, D-2, ... in order within this repository.

## Entry template

```
## D-<n> <repo>: <title>
Context: what was being built and what forced a choice.
Options: A ... ; B ... (each with its source or "none").
Chosen: which, and the design reason (or "pending: <who decides>").
Consequence: tests, defaults and outputs that change.
Register: C-xx (or "new, proposed C-yy: <text>").
```

## Entries

## D-1 implant: Fahey P D0 value, 3.84 or 3.85
Context: drafting I3. Vol I ch03 gives the Fahey 1989 P D0 as 3.84; appB says "as Fair" (3.85, ICF Table 7.3). The Fahey 1989 Table IV page (fahey1989 p88, read by an agent) prints 3.84 for P D0.
Options: A 3.84 (Fahey print); B 3.85 (Fair/ICF).
Chosen: pending: maintainer decides. I3 lists both values as separate rows and tests the Fahey set against 3.84 only once settled.
Consequence: I3 `fahey1989_suprem` P D0 benchmark skipped, naming this entry.
Register: new, proposed C-yy: Fahey P D0 3.84 (ch03, Table IV) vs 3.85 (appB, "as Fair").

