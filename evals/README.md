# How the plugin is tested

Three layers, cheapest first. A change should be caught by the earliest layer that can see it.

| Layer | Command | Cost | Catches |
|---|---|---|---|
| Static checks and unit tests | `make check` (also CI) | free | broken files, missing links, size limits, removed names, scripts and hooks, and **anything added without an eval** |
| Evals for what changed | `make evals` | about $0.14 per session | a skill that stops loading, a rule no longer followed, an agent skipping a required step |
| Release gate | `make evals-gate` (part of `make release`) | free | releasing with an eval not run, or failing, for the current files |

## What the cases check

- **Triggering:** one realistic request per skill; the right skill must load. Language cases also
  require the right guide to be read.
- **Behaviour:** code is requested and checked for the rules (typed fixed values, keyword calls,
  bound SQL parameters, no key in code, errors not discarded).
- **Agents:** an agent is dispatched and must read the language guide.
- **Control:** a plain request loads no skill.

## Running them

```sh
make evals-status          # free: what needs a run, and why
make evals                 # run only that
make evals MAX=5           # stop after about this many dollars
make evals CASE='lang-*'   # these cases, in full
make evals RUNS=1          # a quick first look; one run never counts as a pass
make evals-all             # everything, in full
```

`record.json` remembers each result against a fingerprint of the files the case depends on. Commit it
with the change. Then:

- A changed skill, agent or case needs three runs of the cases that depend on it.
- A changed description moves the shared skill list, so every other case needs one run. If that run
  fails, the case is run in full.
- A failed case needs six runs to clear, so a lucky retry cannot hide a weak spot.
- A case passes with two of three runs. A case tagged `critical` (secrets, security, untrusted text,
  code safety rules) must pass every run.
- A run stopped by a usage limit or a lost connection is not recorded. Run again later; it resumes.
- A failed case keeps its answers and traces in `results/failures/` so the cause can be read.

CI runs only the free layer, because evals use a person's own Claude account. To release when evals
cannot be run, say why: `make release LEVEL=auto SKIP_EVALS="reason"`.

## Adding something

`make check` fails until it has a case: a new skill needs `evals/<name>/`, a new language a case
that reads its guide. When a person reports that the plugin missed something, add that request as a
case first, watch it fail, then fix the wording.

**Triggering is probabilistic.** One failed run is noise; a case that keeps failing is real. Do not
make a prompt easier to get a pass. Whether skills improve answers is measured separately in
`../quality/`.
