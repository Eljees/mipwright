# 5. Every extension through entry points, built-ins too

Status: accepted, 2026-12-20

Context: an earlier pipeline found model steps by `module:function` in rules and had no way to add
checks, readers, grid providers or axis kinds from outside.

Decision: five entry point groups (models, readers, grids, kinds, operations). Built-ins
register through the same groups. Two plugins with one name in a group is an error naming both.

Consequences: a plugin is an ordinary installed package. Built-ins have no privileges a plugin
lacks, which keeps the extension points honest.
