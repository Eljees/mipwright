# 29. Outputs run side by side, a process each

Status: accepted, 2026-12-22

Context: one output uses about one core. On Levante most of the time goes to compressing (ocean levels:
284 of 439 s for a year of days) or to waiting for the file system (hourly input), and netCDF writes
one chunk at a time whatever the number of threads. A node has 128 cores, and a run file lists many
outputs that don't depend on each other.

Decision: `mipwright run --jobs N` writes N outputs at a time, each in a worker process. A worker is
started afresh, not forked, since a fork would share open databases and HDF5's locks. It uses the same
tables and vocabulary as the run. Each worker belongs to one lane that takes the next output when it is
free. A worker the system kills fails the output it was writing; its lane goes on with a new one.

Rejected: threads, as netCDF's lock makes them wait for each other. A Dask cluster: it would split one
output over workers, which then wait to write, and needs more set up than a list of outputs does. One
pool for all outputs: when one of its processes is killed, Python gives up every output not yet done.

Consequences: the default stays 1, because only the user knows the memory there is. Plugins given to
`run()` by a caller, as tests do, work with one job only: workers look up the installed ones.
