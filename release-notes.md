# Release Notes -- v0.11.0

> Released: 2026-12-10

ConnectomeKG 0.11.0 names its two store paths in the constructor, as the
kg_utils contract asks, requires kgmodule-utils 0.35.0, and has a new logo.
Queries, graphs and renders are unchanged.

## What changed

**`ConnectomeKG` names `db_path` and `vectors_path`.** The constructor took
both through `**kwargs` before and honored them. Naming them lets a caller
that reads the signature, such as kg-rag, check a registry's paths instead
of assuming them.

**A new logo.** The neuron, in Art Techno: copper dendrites branch into a
soma die, and a gold axon fans out to three synaptic boutons, with the
tagline EVERY EDGE A SYNAPSE. The README shows the banner by absolute URL,
so PyPI shows it too, and the docs site shows the icon.

**Dependencies.** ConnectomeKG requires kgmodule-utils 0.35.0. The lock
carries sentence-transformers 5.7.0, because kgmodule-utils caps it below 6,
and filelock 4.4.2.

## Upgrading

No rebuild is needed. Code that passes `db_path` or `vectors_path` by name
keeps working.

---

_Full changelog: [CHANGELOG.md](CHANGELOG.md)_
