# 23. Rules taken from CMOR

Status: accepted, 2026-12-21

Context: mipwright writes its files without the CMOR library, so it has to follow by itself every
rule CMOR enforces. We let CMOR 3.16.1 rewrite the 45 outputs we had then from the
same values and compared the files. Names, paths, coordinates, bounds and values were the same.
One global attribute was wrong, and CMOR refused or corrected five inputs that mipwright took.
Neither esgvoc's attribute validation nor mipwright's own checks had noticed.

Decision:
- `realm` lists every realm of the variable (`atmos land`), from the table entry's
  `modeling_realm`. The path and the branded name keep the table's own realm.
- The run identity is refused when the activity isn't the experiment's, or when it describes a
  parent for an experiment that has none.
- Output fails its checks when its calendar is `all_leap`, `366_day`, `utc` or `tai`, when
  longitude cells span more than a circle, or when a time isn't in the middle of its bounds.
- CMOR moves such a time to the middle and warns. mipwright refuses it: a time that isn't in the
  middle often means wrong bounds or a time stamp at the end of the interval, and only the reader
  knows which.

Consequences: a reader has to give mid-interval times for data with bounds. The example reader
already does. Differences from CMOR that are kept: time is not an unlimited dimension, chunks hold
whole time steps, and the optional attributes CMOR adds (`license`, `source`, `history`...) are
not written.
