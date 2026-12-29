# Release Notes -- v0.14.0

> Released: 2026-12-29

`connkg snapshot save` now says when nothing was saved, and the `connkg`
plugin installs in Codex as well as Claude Code. Queries, graphs and renders
are unchanged.

## What changed

**Unchanged snapshots.** With kgmodule-utils 0.41 or later, saving a snapshot
of an unchanged graph writes nothing. ConnectomeKG 0.13.0 printed `None` as
the saved path in that case. The command now says that nothing changed and
nothing was saved. `--force` still saves an entry.

**Codex plugin.** It comes from the same marketplace as the Claude Code
plugin, runs the globally installed `connkg`, and forwards `CONNKG_DATASET` to
the server:

```
uv tool install connectome-kg
codex plugin marketplace add Flux-Frontiers/KGRAG
codex plugin add connkg@flux-frontiers
```

**Newer SDK.** ConnectomeKG requires `kgmodule-utils` 0.40.0 or later, which
generates the Codex files.

## Upgrading

`uv tool upgrade connectome-kg` for a global install, or
`pip install -U connectome-kg` for library use. No rebuild is needed.

---

_Full changelog: [CHANGELOG.md](CHANGELOG.md)_
