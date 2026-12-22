# 2. A canonical form between readers and everything else

Status: accepted, 2026-12-20

Context: in an earlier pipeline, checks and steps had to learn each model's names
(`time_counter`, `cell`, `nvertex`), and the built-in steps grew branches per layout.

Decision: readers return one canonical layout (`canonical.py`): fixed dimension names by role,
geometry attached, units on every data variable, masks explicit. `canonical.require` refuses
anything else, naming the reader.

Consequences: recipes, finishing and checks never see model names. The canonical form will
grow (new level kinds, new roles); each addition is a change to one module and is reviewed as
an interface change.
