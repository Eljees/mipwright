# 24. Choosing the versions of the tables and the vocabulary

Status: accepted, 2026-12-22

Context: what CMIP asks for comes from two sources that are released separately: the CMOR tables
(with the data request's descriptions) and the CMIP7 vocabulary in esgvoc. mipwright fixes both in
its code, `TAG` in `spec/tables.py` and `DB_VERSION` in `spec/vocab.py`. A new vocabulary comes
out every week or two, mostly to register models and grids. Someone whose model was registered
last week can't use mipwright until it has a new release. Someone who has to repeat last year's
run needs last year's versions. The run record names neither version, so nobody can tell later
which rules a file followed.

esgvoc keeps several versions side by side, but one of them is active for the whole machine
account. Its lookups take a version; its attribute validation and its path generator don't, they
use the active one. Switching it for one run would change the rules of another run that is still
going.

Decision:
- The run file may name either version. Both are optional:

  ```yaml
  cmip:
    tables: DR-1.2.2.6-v1.0.1
    vocabulary: 2.5.12
  ```

- Without them, a run uses the pair its mipwright release was tested with. That is the default
  and stays fixed for the release.
- A named version is used exactly. If it isn't installed the run stops, before reading any data,
  and names the command that installs it. It never falls back to another version.
- `latest` is refused in a run file: the same file would mean something else next month.
  `mipwright versions update run.yaml` finds the newest versions, installs them and writes their
  numbers into the run file. `mipwright versions` lists what is installed and which version is
  the tested one, used when a run file names none. `mipwright versions install 2.5.12` installs
  one version (without a number, what a run file that names none needs). It is our command
  and not `esgvoc use` because that also changes the account's active version.
- Only the `versions` commands download. `run` and `diagnose` never do: compute nodes often have
  no network, and a run must not depend on one.
- A pair other than the tested one is allowed. `run` and `diagnose` say so, and the run record
  marks it.
- The run record always holds the tables' tag and the vocabulary's version.
- A run gets its vocabulary through a private folder with links to the installed databases and
  its own pointer files, given to esgvoc as `ESGVOC_DB_DIR` before it is first used. The
  account's active version is neither read nor changed. Tried with esgvoc 7.4.0: 2.5.11 and
  2.5.12 in use at the same time, each with its own answer from lookup and validation.
- A process uses one vocabulary. esgvoc's validation remembers its answers without the version
  they came from, so a second run file naming another vocabulary is refused in the same process.
- The universe version isn't a setting of its own. Each vocabulary database names the universe
  it was built with (`universe_version` in its metadata: 3.4.12 for 2.5.11, 3.4.15 for 2.5.12).
  `versions` installs that one with it, and the record holds it too.

Steps, each useful without the next:
1. The versions in the run record (`cmip`), and whether they are the tested ones.
2. The vocabulary from the run file, with the `versions` commands. Until step 3, `cmip.tables`
   may only name the tables in the package.
3. The tables from the run file. The tested tables stay in the package; others are installed next
   to the vocabularies, with their checksums. `dreq_descriptions.json` is made from the data request
   of the same version, so installing tables has to make it too. The one for the tested tables isn't
   in the package: the data request states no licence. `versions install` makes it from the
   source, it must have the checksum in the code, and a run without it is refused. A table layout that mipwright
   can't read is refused at installation.

How step 3 does it:
- `versions install DR-1.2.2.5-v1.0.2` puts that release in `cmip7-tables/<tag>/` beside the
  vocabularies, with `checksums.json`. It installs the realms the package has, no others.
- The files are compared with the checksums whenever a run uses them. A folder that changed or
  is incomplete is refused, and installing it again repairs it.
- mipwright can read a layout if every entry has the fields that all entries of the packaged table
  have, with the same kinds of value. More fields are fine. Of the 19 releases so far, the ten
  before `DR-1.2.2.3-v1.0.6` are refused: their coordinate table has `climatology` as true or
  false, later ones have text.
- A process uses one version of the tables, as it uses one vocabulary.
- `versions update` moves both to the newest, and changes the run file only after both are
  installed.

Consequences: a run file with both versions gives the same rules on any machine, and a record
says which rules those were. Vocabulary fixes no longer wait for a mipwright release. An untested
pair can fail in ways our tests haven't seen; the mark in the record is there for that. Outputs of
one dataset can still mix versions when the run file changes between runs, and only the records
show it. A scheduled test against the newest pair would tell us early when upstream breaks
something; that needs CI.
