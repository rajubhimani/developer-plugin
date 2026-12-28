# Changelog

All notable changes. Versions follow semantic versioning; see `scripts/release.py`.

## [Unreleased]

- New standing rules 26 to 28, "Research and questions": look up what is unknown or changes over
  time, research a question before asking the user and bring a recommendation with sources, and say
  what the sources do not settle.
- `make task-new` takes several requirements: `REQ="REQ-001 REQ-002"`. Before, the second one
  stopped it with an unknown argument. Projects already set up: `init-project UPDATE=1` refreshes the
  Makefile if you have not edited it; otherwise copy the `task-new` target from `tasks.mk`.
- A task that names a new requirement for an existing feature now adds it to the feature file's
  "Requirements served" section. A file without that section is left alone, with a message.
- The Python idioms say how to limit numbers from outside, and how `Decimal` fails on very large
  values, `NaN` and infinity.
- `security-review` check 4 also covers an existing entry point that starts to serve a new kind of
  record, and `api-design` says to choose the permission from the loaded record and to test each role
  against each kind.
- `make align` fails when a page in `docs/` names, as code, a file that no longer exists, such as
  `adapters/memory.py`. Task and decision records are left out, and `<!-- path-ok: reason -->` allows
  a line. Projects get it with `init-project UPDATE=1`.
- `testing-strategy` says how to keep a suite fast and run test files side by side safely, and the
  Python idioms give the pytest commands.
- The installer no longer copies the `suggestions/` folder of maintainer notes.
- The Python `settings.py` template no longer prints setting values, which may be passwords, when
  start-up validation fails. Projects already set up: add `hide_input_in_errors=True` to each
  `model_config`. `secrets-and-config` explains why.
- `APP_LOG_LEVEL` and `APP_LOG_FORMAT` now work in the Python web app. Before, nothing read them and
  the app's own info lines were lost. The new `logs.py` also writes the web server's lines in the
  same format. Projects already set up: add `logs.py` and its test, and call `configure_logging` in
  `create_app` as the template does.
- A new Python project passes its first `make lint`. Before, ruff reported about 90 errors in the
  scripts and the alignment test that the plugin manages. Those files now opt out of ruff themselves,
  so `make format` no longer changes them and your own files in `scripts/` are still checked. Two
  smaller faults in the templates are fixed too: a type error in the alignment test and a line that
  was too long with some package names. Projects already set up: `init-project UPDATE=1`.
- `make check-env` warns when your local `.env` lacks a key that `.env.example` has, so a setting added
  later is noticed. It names keys only, never values, and does not fail. Projects already set up:
  `init-project UPDATE=1`.
- `init-project UPDATE=1` no longer brings back files you deleted, such as the sample `/items` feature.
  It lists them as "deleted by you" and creates only files that are new to the plugin. To get one
  back, delete its line in `.developer-plugin/scaffold.json` and update again.

## [0.6.0] - 2026-12-07

- The Python web app can now create migrations, not only apply them. `make migration MSG="add users"`
  compares the database with the table models and writes the next numbered file (0002, 0003, ...),
  formatted with ruff; `EMPTY=1` gives a blank one. `make migrate` applies them. Both go through
  `python -m <package>.migrate` (`new` and `upgrade` commands), so the Alembic configuration stays in
  code and no `alembic.ini` is needed; before, plain `alembic revision` failed with no way to create
  a migration. The web app has its own Makefile template (`python-webapp.mk`), whose `run` target
  now starts the app. Existing projects get the new `migrate.py` from `init-project UPDATE=1` if
  they have not edited it; add the two make targets by hand (see the template).

## [0.5.2] - 2026-12-07

- `init-project` now puts a `.gitkeep` in `docs/features/`. The folder used to be created empty, so git
  did not store it, and a doc linking to it passed `make check` locally but failed the link check in CI
  on the first push. A test now checks that setup leaves no empty folder.

## [0.5.1] - 2026-12-04

- `docs/CLIENTS.md` no longer says Gemini CLI support was removed (it came back in 0.3.0), and drops an
  out-of-date skill count.
- **Deprecated:** the `refresh-practices` skill. It maintains this plugin, using this repository's own
  `make` targets, so users do not need it. A later release removes it from `skills/` and keeps it in
  `.claude/skills/` for maintainers. There is nothing for users to migrate.
- The coding rules are numbered in reading order again. The rules themselves are unchanged.

## [0.5.0] - 2026-11-28

- The seven language skills are now one `languages` skill: a short map to a guide and an idioms file per
  language, read only when needed. **Removed:** `lang-python`, `lang-rust`, `lang-go`,
  `lang-typescript-react`, `lang-java`, `lang-c` and `lang-cpp`. Use `languages`; the old content is in
  `skills/languages/references/<language>/`. The Python templates moved to `references/python/`.
- The `builder`, `code-reviewer` and `test-writer` agents must now read the language guide as their first
  step; in a first trial, with the guide listed as optional, the reviewer and builder skipped it.
  `agent-handoff` and `handoff` name the guide file to pass on.
- Measured: the right guide was read in 21 of 21 eval runs (the old layout also loaded the right skill 21 of
  21). With a short map (about 210 tokens) cost per task was $0.135 against $0.132 before, about 2% more,
  though Python and Go rose more; always-loaded text fell by about 190 tokens.
- Writing code now loads the language guide. On small "write a function" requests it was loaded in none of 10
  runs (and in 1 of 9 on the old layout), so the guide's rules did not apply. The `languages` description and
  a line in `coding-standards` now ask for it; it loaded in 10 of 10 and the code followed the checked rules
  every time, at about $0.14 per task against $0.08 without the guide. Two `python-rules` eval cases guard this.
- The Python guide's container section moved into `containers.md`.
- Layered testing (`evals/README.md`). `make check` fails a skill or language added without an eval. `make evals`
  now runs only the cases a change calls for and records results in `evals/record.json`; `make release` refuses
  while any case is unrun or failing for the current files (`SKIP_EVALS="reason"` overrides). New cases cover
  every listed skill, code safety rules, two agents and a control. New targets: `evals-all`, `evals-status`,
  `evals-gate`.
- The new tests found requests where a skill did not load, now fixed by clearer descriptions: `security-review`,
  `untrusted-input`, `design-patterns`, `performance`, `dependency-management`, `project-navigator` and
  `ai-assisted-development`. All 61
  cases pass for these files.
- A start-up hook adds one line (about 35 tokens) asking for the language guide before any code. For a very small
  request, a query lookup by email, the guide had loaded in only 10 of 16 runs on its description alone.
- `make release` can now ship a removal that its level allows; before, its own check stopped it.

## [0.4.0] - 2026-11-28

- Shorter skill and agent descriptions. Claude Code gives all installed skills one list with a size limit and
  cuts descriptions when it is full. Ours now take about 8,600 characters instead of 12,900, and always-loaded
  text fell from about 3,670 to 2,400 tokens. `make check` caps a description at 200 characters and the list at
  9,000. Triggering passed 48 of 48 runs across 16 cases, eight of them new; `accessibility` and `concurrency`
  had loaded in none of three runs before.
- `verified` moved under `metadata` in every skill, and `make check` rejects other non-portable frontmatter.
  `disable-model-invocation` stays on the manual-only `handoff` skill although it is Claude-only.
- Every agent has a `maxTurns` cap.
- `make quality-evals` compares answers with and without the plugin (see `quality/README.md` for how far to
  trust it).

## [0.3.1] - 2026-11-27

- The `debug-failure` and `secrets-and-config` descriptions now name the cases where their skill was skipped: a
  question about how to find the cause of a failure, and where a password, API key or token should live. Both
  evals missed on some runs before; afterwards the full suite passed 40 of 40 (eight cases, five runs each).

## [0.3.0] - 2026-11-27

- Frontmatter is now valid YAML for every reader. 31 of the 66 skill and agent files had a `description` with an
  unquoted colon (many from the earlier description trimming), which Claude Code and Gemini's skill loader accept
  but a strict YAML parser rejects. Every description is now a quoted string, the generator for the
  `coding-standards` skill writes it that way, and `make check` fails an unquoted one (and, where PyYAML is
  installed, parses every frontmatter strictly). After the change, 3 of 8 eval cases were re-run and passed
  9 of 9 (`git-workflow` 2 of 2 before a usage limit stopped the run); re-run `make evals` to cover the rest.

- Gemini CLI support. `gemini-extension.json` (versioned with the other manifests, which `make check` and
  `make release` keep in step) lets Gemini install the plugin from GitHub with `gemini extensions install`.
  Checked with Gemini itself: it validates, and all the skills load. Gemini also loads any `agents/` folder
  in an extension and rejected our Claude-format agents (`tools` as a string, a `skills` key), so the agent
  files moved from `agents/` to `claude-agents/` and `.claude-plugin/plugin.json` now lists them. Claude Code
  still finds all twelve (confirmed live) and Gemini reports no agent errors. `make check` fails if the list
  and the folder disagree, and the version-level check treats the move as the same agents, not twelve removals.

- Skill-triggering evals. `evals/` holds eight cases for `claude plugin eval`, each a realistic prompt with a
  grader that checks the right skill was loaded (debug-failure, kubernetes, dependency-management, git-workflow,
  testing-strategy, secrets-and-config, project-structure, docker). `make evals` runs them three times each (opt-in, about
  $3 on your own account); `make check` runs a free static check that each case is well formed and names a real skill.
  A control case with the wrong skill failed as it should. Against the current descriptions 40 of 41
  runs loaded the right skill, so triggering is probabilistic and a case passes at two of three runs.

- A git guard for agents. `scripts/block_dangerous_git.py` is a Claude Code hook that blocks force and
  delete pushes, `reset --hard`, `clean -f`, `branch -D`, `checkout .`, `restore .` and `stash drop`/`clear`
  before they run, and allows ordinary git. It reads the command with a shell tokenizer, so
  `git -C repo push --force` and `make test && git reset --hard` are caught while `echo "git push -f"` is not,
  and it is plain Python so it works on Windows. New projects get the script and the hook wiring in
  `.claude/settings.example.json`. Confirmed in a real session: a `git reset --hard` was blocked and the
  uncommitted change survived.

- A `handoff` skill: write a short note so a fresh session can continue the work (goal, state, decisions,
  where things are, how to check, next step), saved to the temp folder, never committed. It is manual-only
  (`disable-model-invocation`), and a fresh session was confirmed not to see it, so it adds nothing to the
  always-on cost. `make check` now also fails a skill file of 20,000 bytes or more, the point where Claude
  Code cuts a re-attached skill after compaction.

- Added the MIT licence (`LICENSE`, and `license` in both manifests, which `make check` now requires), so the
  plugin can be used and shared by others.

- Projects can now be brought up to date. New projects record a hash of every file the plugin wrote in
  `.developer-plugin/scaffold.json`, and `init_project.py --update` (`make init-project ... UPDATE=1`,
  `DRY=1` to look) refreshes only files nobody edited, keeps and diffs the ones you edited, creates missing
  ones and deletes nothing (files the plugin no longer writes are listed as orphans). It needs a clean git
  tree, refuses to move a project backwards without `--confirm-update`, and never touches the note or plan of
  an owner's own structure. Before this, a project forked from the templates on day one and never got
  improvements.

- A machine check for gamed tests. `scripts/check_tests_honest.py` (`make honest-tests`, also
  copied into new projects) fails when a branch adds a skip, disable, ignore or focus marker,
  removes assertions beyond those it adds, or deletes a test file. A deliberate skip carries
  `honest-ok: <reason>`. The builder runs it, the reviewer quotes it, and the testing skill says
  what it cannot see.
- New projects get `.claude/settings.example.json`: routine make targets and read-only git allowed,
  force push and `rm -rf` denied, and no stdin interpreter or container exec, so routine commands
  stop asking without opening a prompt-injection path.
- The code review checklist marks the items a command decides, and tells the reviewer to confirm a
  quoted result for the current commit instead of running the command again.
- Agents start small. Claude Code injects the full text of every skill in an agent's `skills` list, and
  ours preloaded 3 to 16 skills each. Each agent now preloads 2 or 3 and loads the rest on demand with
  the Skill tool (a Load on demand section says when). One dispatch of an agent used to cost about
  3,000 to 15,500 tokens and now costs about 1,400 to 3,000; across the 12 agents that is 23,400 tokens
  instead of about 89,600. `make check` fails on a missing skill name, a preload over 3,000 tokens, or
  a Load on demand section without the Skill tool.
- The version level is now derived, not guessed. `scripts/surface.py` lists what users can name
  (skills, agents, project kinds, make commands) and compares it with the last release tag:
  `make release-level` prints the lowest level the changes allow, `make release LEVEL=auto` uses
  it, and a lower level is refused. A removal needs a deprecation first (`deprecations.json`) or
  a major release (a minor one before 1.0); `make check` fails one that has neither. CI now
  fetches tags and history so the comparison can run.

## [0.2.0] - 2026-11-25

- Your project, your structure. In a folder that already holds code, `init_project.py` now asks
  once whether to follow best practice or keep the project's own structure (`--structure
  best-practice|own`; the default without a terminal is `own`, so an existing layout is never
  imposed). `own` records what was found and the conventions in `docs/project-structure.md`,
  points `AGENTS.md` at it, creates no source folders, and `make structure-check` stops
  enforcing a layout. `best-practice` writes `docs/structure-plan.md`, a checklist of what
  differs, to be done in approved, tested steps. The choice is recorded as `structure` and can
  be switched later. A new, empty folder still gets the recommended layout. The
  `project-structure` and `project-setup` skills tell agents to ask and to honour the answer.
  Existing projects initialised before this keep behaving as best practice until re-run.

- Leaner prompts. Skill and agent descriptions load into every session, so 52 of them are
  shorter (what each covers and its "Use when" trigger are kept; the enumerated lists are
  gone). Claude Code's own figure for the plugin's always-on cost fell from about 5,970 to
  about 5,110 tokens. `ai-assisted-development` gains "Spend tokens wisely" (clear between
  tasks, keep always-loaded text small and stable for prompt caching, turn off unused tools,
  point instead of paste, match model and effort to the job, cap automated runs) and
  `agent-handoff` gains a note on cheap dispatch. `make check` now fails on a description over
  300 characters or a skill body over 500 lines, and `make token-cost` prints an estimate.

- Shareable Claude Code install and a Claude installer that can be run at any time. Anyone can
  install with `/plugin install developer-plugin --marketplace rajubhimani/developer-plugin`;
  the marketplace is now named `developer-plugin` (was `developer-plugin-local`) with an owner,
  a description, and an author, homepage and repository on the plugin, and `make check`
  enforces them. `scripts/install.py claude` keeps its copy in `~/.developer-plugin/claude`
  instead of inside Claude's own folders (Claude deletes a removed marketplace's folder, which
  made a re-install fail on the first try), never removes a marketplace except to change its
  source, reinstalls the plugin so a same-version change is picked up, migrates an earlier
  install, and checks at the end that the plugin is enabled at the expected version. Tests run
  the installer against a stand-in `claude` that deletes a removed marketplace's folder.

- Maintained libraries and no deprecated code, as standing rules. The core standards gain
  "Maintained code" (rules 23 to 25): choose maintained libraries and replace one that stops
  being maintained; replace a deprecated API, option or dependency when you find it, as its
  own commit with the tests green, and say what was replaced. The builder agent may fix a
  deprecation outside its task as its own commit (the one exception to "note, do not fix");
  the code reviewer flags one the change leaves. The generated projects make deprecations
  fail: Python (`reportDeprecated` and deprecation warnings as errors), TypeScript
  (`@typescript-eslint/no-deprecated`), Java and C and C++ (`-Xlint:all` or `-Werror`);
  Rust (`clippy -D warnings`) and Go (`golangci-lint`) already did. Applying the rule to the
  plugin's own templates replaced the deprecated `tseslint.config()` helper, the deprecated
  `spring-boot-starter-web` name and `httpx`-based Starlette test clients.
- New project kinds. Java (Gradle, Kotlin DSL, version catalog): library, cli, and a Spring
  Boot service with layers, problem details, graceful shutdown and health probes. C and
  C++ (CMake presets): library and executable, built with warnings as errors and sanitizers.
  Go monorepo (`go.work`). The Python webapp gains a SQLAlchemy adapter, Alembic migrations
  that run as a job with only the database URL, and a readiness check that pings the
  database. `make structure-check` learns the Go workspace, Java layer and CMake rules.

- Project kinds. `make init-project` now asks what the project is (once, in a terminal,
  or through `KIND=`, `NAME=`, `MEMBERS=`) and creates the layout that fits it, recording
  the answer in `.developer-plugin/project.json`. Python: library (src layout, public
  API, typed marker, publish workflow with trusted publishing), webapp (layered FastAPI
  service with a composition root, problem-details errors, health routes and the
  container files), cli, and a uv-workspace monorepo of apps and packages. TypeScript:
  webapp, library, ui and a pnpm-workspace monorepo (`apps/web`, `packages/ui`,
  `utils`, `config`). Go: service, library, cli. Rust: library, binary, workspace.
  `make structure-check` (a self-contained script copied into each project and run by
  `make check`) reads the record and reports missing required files, flat layouts, a
  domain that imports a framework, an app imported by a package, a package that
  imports an app, siblings not linked through the workspace, and unfilled placeholders.
  In an existing project only safe files are added and no code is moved. New skill
  `project-structure`; `project-setup` now says to ask first. Java, C and C++ keep the
  generic layout. The shared Python Dockerfile now starts the app through a factory.

- Python projects now get a typed settings class and a check that keeps names in
  step. `make init-project ... LANG=python` copies a uv multi-stage Dockerfile, a
  Compose stack, `.env.example`, a `.dockerignore` and `src/app/settings.py`
  (pydantic-settings, credentials as `SecretStr`, an optional secrets directory),
  never over an existing file, and adds `make check-env` to `make check`.
  `scripts/check_env.py` (standard library only) fails when the Settings fields,
  `.env.example` and the cluster manifests disagree, when a required setting is
  never supplied to the cluster, or when a credential is given as plain config.

- Added a `kubernetes` skill (configuration through ConfigMap and Secret, probes,
  resources, graceful shutdown, security context, scaling, jobs and migrations,
  Kustomize or Helm, rollback) with an annotated manifest set, a `.env` to cluster
  config guide and a Kustomize layout. Added language references: every `lang-*`
  skill now has `references/idioms.md` for that language's errors, concurrency,
  configuration, logging, testing, security and container image. `lang-python` gains
  a uv multi-stage Dockerfile with layer and cache rules, a Compose stack, `.env`
  and `.dockerignore` templates and a Docker, Compose and Kubernetes guide. The
  `docker` and `compose` skills gain layer-caching and `.env` rules. Tests check
  that every reference link in a skill resolves.

- Added sixteen skills from a broad review of current developer practice:
  `design-patterns`, `domain-modeling`, `error-handling`, `resilience`,
  `observability`, `database-migrations`, `refactoring`, `api-design`,
  `performance`, `dependency-management`, `secrets-and-config`, `accessibility`,
  `concurrency`, `architecture-decisions`, `delivery-practices` and
  `ai-assisted-development`. They state stable principles and send tool and
  number choices to a lookup, so they stay valid as tools change. `testing-strategy`
  gained property-based, mutation, contract and flaky-test guidance. The agents
  now list the skills that fit their role.

- Installs now record a manifest (version, source and a hash per file) in each
  copy and report "N added, M updated, K unchanged, J removed". New: `--dry-run`
  to preview, `make check-install` to report drift read-only, and a stop before
  a downgrade or major step unless `--confirm-update` is given. The copy is built
  beside the old one and swapped in, so a crash leaves a whole copy. Older
  installs without a manifest are replaced on the next install. A working-tree
  install copies only files git tracks or would not ignore, and never symlinks,
  so untracked secrets are not shipped; a folder this installer did not make is
  not replaced without confirmation; a refused step exits non-zero.

- Added twelve role-named Claude Code subagents in `agents/`: `researcher`,
  `requirements-analyst`, `architect`, `test-designer`, `planner`, `test-writer`,
  `builder`, `docs-writer`, `code-reviewer`, `security-reviewer`,
  `deploy-reviewer` and `debugger`. Reviewers and the debugger are read-only. A
  new `agent-handoff` skill holds the order, the brief, the report, how to
  verify a report and how to route findings. Validation and tests check each
  agent's front matter, the skills it names, its tool grants and that every
  role exists.

- Added generic skills adapted from a study of another team's workflow plugin:
  `untrusted-input`, `shell-hygiene`, `writing-style`, `testing-strategy`,
  `security-review`, `debug-failure` and `change-triage`. The review checklist
  now covers test honesty, security, untrusted text and evidence-based blocking
  findings. The git workflow now covers pull request descriptions written for
  the person who decides, rollback lines, and keeping probes out of the shared
  working tree.

- Coding standards and the Python skill now say to call your own functions and
  classes by keyword (`Token(id=1, form=word)`), with the exceptions for single
  obvious arguments and positional-only library functions, and to mark
  must-name parameters keyword-only with `*`. Later rules are renumbered.

- Coding standards, the Python skill and the review checklist now say to use an
  existing library function instead of a hand-written helper, to keep your own
  only with a stated reason, and to check for empty input before a mean or
  other reduction.

- Code review checklist now covers refactors: find every use of what was
  replaced, check loaded data matches its types, run the real entry points, and
  run the formatter check after editor edits.

- Coding standards and the Python skill now say to define a fixed set of values
  once, as a `StrEnum`, not as a `Literal` type plus a matching tuple. The
  Python skill covers repr, JSON, loading, membership tests, finishing a
  migration and when `Literal` is fine.

## [0.1.0] - 2026-11-07

- Added git-workflow, versioning-release and code-comments skills, based on Conventional
  Commits, trunk-based branching and Keep a Changelog.
- Added templates: `.gitattributes`, `.gitmessage` (commit template), a pull request
  template and a changelog. `init-project` copies them and sets the commit template.
- Fuller `.gitignore` for build output, caches, secrets and editor files.
- Installs copy the plugin into each client's own folder instead of linking to the
  project, so removing the project folder does not break them. Uninstall removes
  only what the installer created.

- Removed Gemini CLI support: its manifest, GEMINI.md, installer and install-all step.
  Antigravity is the replacement; its plugin is linked with `make install-antigravity`.

- Added skills for the feature workflow, task tracking, standing decisions,
  project alignment and project setup. Added `make decisions-sync`.

- Task tool (`make task-new`, `task-move`, `tasks`, `decide`) keeps a UTC log with
  the person who made each change, and lists rejections and decisions in a generated
  block of AGENTS.md so agents do not re-propose them. `init-project` runs `git init`
  when needed and asks you to install git if it is missing.

- Projects created with `make init-project` get `tests/alignment/`, a test that
  checks the project against the guidelines (README, standard targets, ignore
  rules, no committed secrets, lock files, container and CI hygiene, tests exist).
  `make check` runs it.
- Projects also get `docs/requirements.md`. The alignment test requires every
  requirement to have a test that names its ID (REQ-001), rejects tests that name
  unknown IDs, and checks that relative links in `docs/` point at real files.

- Added the Docker, Compose, project-make and refresh-practices skills.
- Added language Makefiles, Dockerfile, Compose and ignore templates.
- Removed every hard-coded version number from skills. Versions are looked up
  live (`make versions`) from the sources each skill names.
- Added `make init-project` and `make versions`.
- Added the test suite (`make test`, part of `make check`) that keeps manifests,
  skills, templates, generators and rule copies aligned.
- Initial language, repo-shape, architecture and CI/CD guidance.
