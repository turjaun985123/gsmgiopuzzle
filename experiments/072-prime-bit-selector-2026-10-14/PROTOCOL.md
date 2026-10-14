# Prime bit selection and conditional order audit

Declared 2026-10-14 before production candidate evaluation. Preserve raw and
snapshots 069–071. All candidates stay offline.

The odd B/C/D/E rail of the verified Bifid output is a four-state selector.
The even rail, after deleting I/O and keeping the aligned odd positions, has
256 letters. A new interpretation assigns the four explicit primes 2/3/5/7
to those selector states and reads that bit position from each even value.
This is not a decoded instruction. The previous exhaustive static raw-key
census does not cover selector-dependent mappings; the 070 coupled probe used
eight arithmetic predicates, not this bit-selection rule.

Freeze all 24 prime assignments, eight byte maps (ASCII upper/lower, A0Z25,
A1Z26, observed alphabet ranks0/1, verified square ranks0/1), and three one-based
bit conventions: seven-bit MSB, eight-bit MSB, LSB. Keep both stream directions
and both polarities. Represent each256-bit result as packed32 bytes, hex64
ASCII, or ASCII256 bits. This is 6,912 labeled material paths before deduplication.

Deduplicate against the saved 070 predicate/coupled reports and 071 source
report. Check new materials through the validated byte-preserving oracle on
small, p32 and Cosmic, both prizes/serializations and the open third door.
Flag prior materials separately instead of claiming them as new. Strict
padding and structure are separate. No added bit orders, masks or cipher grids.
Controls: an alternating four-selector plant that makes identical payload
letters produce different bits; independent binary-string indexing; independent
address implementation; correct reverse/complement identities.

Before inventing prime placements, separately audit the older sequential-drift
lead. Three fixed residual objects: full even256; remove the first ten even
positions that encode SHAKMODEST (leaving247 retained positions); remove the
first49 pairs through the sole Z (leaving211 retained positions). Keep original
16-column row labels and the original first128/last128 split, without resetting
indices. No fitted change-point scan.

For each object test the original row-homogeneity and half-homogeneity Pearson
statistics under two fixed nulls: arbitrary bag-preserving permutations, and
permutations only within aligned B/C/D/E classes. The second preserves the
selector sequence, legal Bifid support, and exact selector/letter contingency.
Use100,000 trials per object/null, fixed seed20261014, report Monte Carlo
(exceedances+1)/(trials+1), standard error and all comparisons; no global
significance claim. The full unrestricted comparison is an independent
reproduction of an older statistic, not a new discovery.

The exploratory suffix-half check before this protocol was chi-square33.032
with an asymptotic p~0.0459 after splitting the211-letter remainder into105/106.
That new split is excluded from the production tests. The original128 boundary
is frozen instead. No asymptotic p-value is accepted with sparse cells.

Check the statistic against a known2x2 fixture and independently against SciPy.
Planted data exercises the same shuffle/statistic path. Conditional order
evidence, if any, is structural only and does not identify a plaintext or key.
