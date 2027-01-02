# SSRN library

Research → SSRN uses OpenAlex works with any location in S4210172589, dated from 2022 through the UTC run date, and at least one of T11161, T12384, T11536, T10609, T13355 or T11437. The year follows the current OpenAlex record and may move with publication. It is not necessarily the first SSRN posting year.

The monthly workflow runs at 03:17 UTC on the first day. It requires OPENALEX_API_KEY and DATABASE_URL_DIRECT or DATABASE_URL. It is independently scheduled after the other imports. It does not wait for them. A later full refresh reconciles any late publications.

Run from the repository root with Python 3.12 and psql installed.

- `python3 scripts/test_ssrn.py` checks matching without network access.
- `python3 scripts/refresh_ssrn.py --refresh` fetches a complete snapshot and previews the merge against Neon.
- `python3 scripts/refresh_ssrn.py --execute` applies the most recent local snapshot. The workflow combines both flags.

The importer keeps one row per OpenAlex Work ID. SSRN DOI, work identity, published DOI and exact normalized title with complete identical author IDs group versions. Published journal locations take priority, followed by existing publication IDs or an exact title and all authors, using ORCID for missing IDs. Publication evidence remains attached across refreshes. When a work disappears it becomes inactive. A missing page, fewer than 12,000 records or a drop of more than 10% from the active count stops the import.

The library displays one active representative per group. Faculty profiles display linked representatives without confirmed publication. The faculty lookup prefers OpenAlex author IDs and uses normalized printed names only for faculty without IDs. Unconfirmed papers can still have publication matches outside the available data. This import leaves the existing journal and faculty publication tables unchanged.
