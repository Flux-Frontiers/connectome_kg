# Release Notes -- v0.13.0

> Released: 2026-12-20

The ConnectomeKG server now starts in any folder, and one built dataset can
answer from every project. Under the Claude Code plugin the `connkg` tools
are present in every session, wherever the connectome itself is stored.
Queries, graphs and renders are unchanged.

## What changed

**The server starts in any folder.** ConnectomeKG now requires kgmodule-utils
0.39.0, which opens the graph on the first tool call. In a folder that is
not a built dataset, the session used to fail at startup and Claude Code
showed no tools. Now each tool call returns the error (`no graph at ...`, or
`name one with --dataset` for a root that holds several), and nothing is
written.

**A default dataset for every project.** Set `CONNKG_REPO` to the root that
holds `connectomes/` and `CONNKG_DATASET` to the dataset id, for example
`fafb783`, in the `env` block of `~/.claude/settings.json`. A project's own
built dataset still answers first; the default answers in every project that
has none. An explicit `--db` or `--vectors` turns the default off.

**Tests.** The suite no longer reads `CONNKG_DATASET` or `CONNKG_REPO` from
the developer's environment, so setting them for the plugin does not change
test results.

**Documentation.** The README, the command reference and the plugin's skill
describe the new startup behavior and the default dataset.

## Upgrading

`uv tool upgrade connectome-kg` for a global install, or
`pip install -U connectome-kg` for library use. No rebuild is needed. To use
the default dataset, add the two variables and restart Claude Code.

---

_Full changelog: [CHANGELOG.md](CHANGELOG.md)_
