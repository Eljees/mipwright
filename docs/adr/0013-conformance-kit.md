# 13. A conformance kit for model plugins

Status: accepted, 2026-12-21

Context: two models taught us what a model plugin gets wrong: files named after the stamp at the
end of an interval (ICON's December is in next year's first file), coordinates in radians, units
the files spell wrong, signs that differ from CMIP's, and data that loads into memory on read.
Each was caught by a test written for that model. A third model's author would have to find the
same things again, and `mipwright diagnose` only finds them once a run file and real output exist.

Decision: `mipwright.conformance` checks a plugin on its own files: `check_model` (plugins
registered, every recipe parses and compiles; no file read) and `check_reader` (for each variable
and year: files found, read, canonical, lazy, units, model facts carried, time order, time bounds,
the year covered from first to last day, coordinates). Each returns one `CheckResult` per named
check with every problem; `failures` turns them into assertion lines. Signs can't be checked from
files, so `sign_review` lists the outputs whose table fixes a sign with their recipes, for someone
who knows the model to read. The example plugin runs the kit in its tests;
docs/plugin/ walks through writing a plugin with it. New layer entry: `conformance` may
import `canonical`, `errors`, `findings`, `model`, `run`, `units` (and `timemethod`, since ADR 15). `run.needs` now takes the
recipes mapping instead of the run file, so the kit can call it without one.

Rejected: a pytest plugin with fixtures (ties the kit to pytest; plain functions work in any test
runner and in a notebook on Levante); a `mipwright check-plugin` command (`diagnose` already runs a
plugin against real output; can be added later if authors want it); checking signs from values
(needs a known answer per variable, which only the plugin's own tests have).

Consequences: a new reader rule (say, a new canonical attribute) gets a check here, so every
plugin's conformance test picks it up. Checks read coordinates and attributes only, like the
canonical validation, so the kit runs on full-size files too.
