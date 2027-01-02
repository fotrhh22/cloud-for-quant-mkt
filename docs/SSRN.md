# SSRN library

Research → SSRN uses OpenAlex works with any location in S4210172589, dated from 2022 through the UTC run date, and either a directory author or at least one of T11161, T12384, T11536, T10609, T13355 or T11437. Each monthly refresh reads the current Neon roster, queries groups of up to 40 OpenAlex author IDs without a topic restriction, and checks exact normalized names for faculty without IDs. The two searches share a date window and merge by Work ID before version grouping. All topics includes faculty work outside the six filters. CHECK_DOIS lists known OpenAlex search omissions. The importer verifies each missing record by DOI, requiring the same date scope, an SSRN location, a roster author ID and no withdrawal or retraction. OpenAlex year controls inclusion. Display, filters, sorting and keyword counts use the earliest Crossref posted year across linked SSRN DOIs. This can precede 2022. Missing years fall back to OpenAlex with the same SSRN display format. Journal publication dates remain independent.

Each sync queries the public Crossref REST API only for SSRN DOIs absent from quant_mkt.ssrn_crossref_dates. No Crossref key is required. A successful lookup without a posted year is cached as NULL, including a DOI absent from the result set. Later corrections to known DOIs are not automatically fetched. Transport failures abort the import before database writes. The initial schema and year migration run in the same transaction as the snapshot.

The monthly Copilot workflow calls this import after faculty and journal synchronization. See [operations](OPERATIONS.md) for scheduling and credentials. The indexed search uses one active representative per group. The SSRN filter preserves these versions even when a published paper is also indexed. Mixed searches prefer the indexed publication on matching DOI or OpenAlex identity. Embedding input for SSRN is capped at 6,000 UTF-8 bytes. Stored abstracts remain unchanged.

Run from the repository root with Python 3.12 and psql installed.

- `python3 scripts/test_ssrn.py` checks matching without network access.
- `python3 scripts/refresh_ssrn.py --refresh` fetches a complete snapshot and previews the merge against Neon.
- `python3 scripts/refresh_ssrn.py --execute` applies the most recent local snapshot. The workflow combines both flags.

The importer keeps one row per OpenAlex Work ID. SSRN DOI, work identity, published DOI and exact normalized title with complete identical author IDs group versions. Published journal locations take priority, followed by existing publication IDs or an exact title and all authors, using ORCID for missing IDs. Publication evidence remains attached across refreshes. When a work disappears it becomes inactive. A missing page, fewer than 12,000 records or a drop of more than 10% from the active count stops the import.

The library displays one active representative per group. Faculty profiles display linked representatives without confirmed publication. The faculty lookup prefers OpenAlex author IDs and uses normalized printed names only for faculty without IDs. Unconfirmed papers can still have publication matches outside the available data. This import leaves the existing journal and faculty publication tables unchanged.
