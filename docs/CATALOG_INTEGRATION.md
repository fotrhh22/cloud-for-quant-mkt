# Faculty catalog and Neon integration

Canonical offline export: `data/faculty_catalog.json`. Each of the 331 reviewed roster records contains its own university, rank, official profile, photo, CV, personal website, sources, missing fields and review flags. The original evidence files are retained. No faculty HTTP requests are made by the merge or database import scripts.

Current export: 35 universities, 331 records, 327 photo URLs, 279 CV links, 169 personal websites. The two records named Lan Luo remain separate and carry a name-collision review flag; no affiliation is inferred or changed. A missing link means it was not found in the collected sources, not that the professor has no website or CV. CV contents, education and research summaries are not fabricated or imported from the old prototype.

`assets.*.sources` records the source URL, evidence file, extraction method and check date. `missing_fields` and `field_status` explicitly distinguish collected links from missing ones. Links have not all been downloaded or revalidated; the UI uses a neutral initials fallback when a remote portrait cannot load.

Neon stores the normalized faculty/affiliation/asset records and two JSONB projections: `quant_mkt.directory_universities` and `quant_mkt.directory_faculty_records`. `src/lib/catalog.ts` reads these projections on the server. The homepage and `/api/directory` both use Neon; database errors do not silently switch to mock data. Credentials are loaded from `.env` on the server and never included in the client response.

## Rebuild and import

```sh
python3 scripts/build_faculty_catalog.py
python3 scripts/sync_faculty_catalog.py
npm run dev
```

The import is atomic and idempotent. Existing source documents are not deleted. A content hash in `directory_import_runs` records successful imports. Database migration `002_directory_catalog.sql` adds the application projections while preserving the original tables.

## University logos

`public/university-logos/` serves 35 local assets supplied in `pic/`, including `foster.png` for Washington Foster and `bu.png` for Boston University Questrom. Responsive logo slots preserve aspect ratios and have no background or border. `data/university_logos.json` retains the original asset URL, source page, type and content hash. The logo preparation script requests only logo/icon assets and is separate from the offline faculty merge.

## Verification

```sh
npm run typecheck
npm run build
npm run test:e2e
```

The browser checks compare the real Neon directory against the canonical JSON, including university selection, scoped name search, CV/homepage destinations, source metadata, rank filters, navigation, global directory lookup and mobile overflow. Remote portraits are blocked in these tests to exercise the placeholder without re-downloading faculty images.

### Logo visual sizing

`node scripts/measure_logo_layouts.mjs` measures visible pixels in the supplied images and writes `data/logo_layouts.json`. The frontend uses an SVG viewport to exclude outer blank space and scales each logo by visual ink area. Square seals are balanced against wide wordmarks, while long signatures may extend slightly into the card gutters. Original raster files and aspect ratios are preserved. Re-run the measurement after changing logo files. Chicago uses `pic/booth.png`; Purdue uses `pic/purude.png`.

The professor detail keeps the official profile/CV/website links, but omits the collected-status panel and per-professor chat button. The global assistant is a fixed overlay; opening it does not resize the directory grid.
