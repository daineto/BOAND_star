# OS/FOND analytical validation inputs, collection 1

Four manually authored problems share one domain and utility definition. Only
their finite robust budget differs: 0, 1, 2 or 6. This is a correctness collection,
not an ICAPS paper selection or a scalability study. Per-instance provenance is
in `metadata/`; the campaign manifest freezes all input byte hashes. No older
benchmark collection or archived run is replaced.

Every terminal state retains a static bonus of 3. Other utility-bearing Boolean
facts are `low` (10), `high` (100) and `safe-value` (50). Initially only the static
bonus is true. The declared Boolean compilation has M=163. Original actions:

- `risky`, cost 1: reach low or high and consume ready.
- `expensive`, cost 2: the same outcomes; it must not replace the cheaper policy.
- `safe`, cost 2: reach safe-value and consume ready.
- `upgrade`, cost 5: replace low with safe-value.
- `retry`, cost 1/2: either remain ready or reach high. A stationary retry policy
  is proper but has unbounded worst execution cost and cannot satisfy a finite
  robust budget.

There are no original hard goals. Stopping is allowed everywhere. Beyond the
initial decision, only the low branch can execute upgrade. Thus the relevant
acyclic policy vectors `(Cmin,Cmax,Umin,Umax)` are:

| Policy | Vector |
|---|---|
| Stop | (0,0,3,3) |
| Risky, stop | (1,1,13,103) |
| Risky, upgrade low branch | (1,6,53,103) |
| Safe, stop | (2,2,53,53) |

The corresponding expensive policies are dominated by their risky counterparts.
Retry policies have infinite Cmax. This exhausts the finite robust possibilities.
Under budget 2 the joint utility frontier has two points; budget 6 permits the
upgrade and leaves the joint point (53,103). Scalar Umin at budget 6 selects
the cheaper safe representative, while scalar Umax selects risky without upgrade.
These distinctions exercise query projection and all-dimensional tie-breaking.

The frozen exact query expectations live in
`campaigns/osfond_icaps2027/expected.json`; tests independently enumerate all
original stationary policies and check their validity and nondominance.
