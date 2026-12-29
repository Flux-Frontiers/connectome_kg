---
name: release
description: >
  Cut a ConnectomeKG release. Runs the generic /release for the spine and adds
  what differs here: the release snapshot measures the FAFB graph, so its
  subject is corpus:fafb783. Use when releasing connectome_kg / connkg, cutting
  a version, or tagging v*.
---

# Release Workflow (connectome_kg / ConnectomeKG)

**Run the generic `/release` command for the spine; this file carries only what
is different here.** The generic (`~/.claude/commands/release.md`) owns the
steps that are the same fleet-wide, including the release snapshot (its Step
5b). Where the two disagree, **this file wins**.

## Step 4b -- Check the docs site covers what the release adds

Do this before the version bump, because it usually means writing prose and
that is not something to discover mid-release.

0.5.0 was cut with `connkg influence`, `connkg specs` and the whole answer
grammar (`path:`, `cone:`) documented in the README and nowhere on the site.
Pages deployed green throughout: a command with no page is not a build error,
and `mkdocs build --strict` only catches broken links between pages that
exist. It was noticed after the tag had been pushed.

`tests/test_docs_coverage.py` now fails when a `connkg` command's name appears
nowhere under `docs/`, or when a page is missing from `mkdocs.yml`'s nav, so
`pre-commit run --all-files` catches the blunt version. It cannot judge whether
a page says anything *useful*, so ask directly:

```bash
git log --oneline <previous tag>..HEAD | rg "^[0-9a-f]+ feat"
```

For each `feat` in that list, name the page a reader would land on. If the
answer is "the README", the site has a gap: add it to `docs/queries.md` for a
query or CLI feature, `docs/rendering.md` for anything drawn, and list any new
page in the nav.

Pages redeploy on merge to `main` -- `docs.yml` fires on `docs/**`,
`src/connectomekg/**` or `mkdocs.yml`. It also has `workflow_dispatch`, so a
docs-only fix can be deployed without a release:

```bash
gh workflow run docs.yml --ref main
```

## Step 5b -- Save a release snapshot

Run the generic's Step 5b in its position: after the version bump, before the
commit, so the snapshot file lands in the release commit.

The repo-specific part is the **subject**. `connkg snapshot save` measures the
connectome graph built from a Codex release, not this package's code, so
`repo:connectome-kg` is the wrong subject and `corpus:fafb783` is the right
one. The command defaults to `corpus:<dataset id>`; pass it anyway so the
release record does not depend on which graph happened to be built last.

```bash
poetry install --only-root
connkg --root . --dataset fafb783 stats          # assert the real graph, see below
connkg --root . --dataset fafb783 snapshot save <version> --subject corpus:fafb783 --force
ls connectomes/fafb783/.connectomekg/snapshots/<version>.json
```

- **The graph must be the real FAFB v783 build.** A synthetic fixture graph in
  `connectomes/fafb783/` would be recorded as the release. Always pass
  `--dataset fafb783` so another built dataset can never be picked up.
- **Verify the graph; do not rebuild it by reflex.** `connkg stats` must report
  139,255 neurons and 3,732,460 synaptic pairs. That is the check the old
  `build --wipe` in this step was standing in for, and it costs a second
  rather than four minutes. Rebuild only when the graph is absent, wrong, or
  the release actually changed the extractor.
- **A rebuild wipes the somas.** `connkg skeletons` writes `soma_*` into an
  already-built graph, so `build --wipe` silently drops them and the release
  would record `coverage.soma` at 0 for a version that shipped them. If a
  rebuild is genuinely needed, re-run `connkg skeletons --data-dir fafb_v783
  -j <cores>` (2m 39s) *before* the snapshot, not after.
- **Check `coverage.soma` in the saved snapshot.** It is the one metric a
  metadata back-fill moves; every other number is identical with or without
  it. On v783 it should read about 0.967.
- **Reinstall before snapshotting.** `version` and `tool_version` come from the
  installed distribution, not `pyproject.toml`, so a snapshot taken straight
  after the bump records the previous version inside a file keyed to the new
  one.
- **Use `--force`.** When the graph has not changed since the last release, the
  metrics match, and without `--force` the release gets no entry of its own:
  kgmodule-utils 0.41 and later save nothing, and 0.40 and earlier rename the
  previous release's entry and delete its file.
- **Pass the version.** Without it the snapshot is keyed on a UTC timestamp,
  which is right between releases and wrong for one. The git tree hash is
  recorded as provenance and is never the key.

`connectomes/fafb783/.connectomekg/snapshots/` is **tracked** (the databases beside it are not),
so stage it with the release in Step 6.
