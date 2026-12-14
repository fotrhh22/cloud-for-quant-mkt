# Public directory performance refactor — 2026-12-14

## What changed

- `/`, `/research`, `/agent` are prerendered Next.js pages. They no longer await Neon or serialize the full faculty roster. The fixed 35-school display scope is kept in `src/lib/universities.ts`; logos come from the existing tracked logo manifest. Live Neon names/schools were compared with this scope.
- University selection loads only that university's faculty. Repeated OpenAlex keyword IDs/names are interned in the response and decoded in the tab; exact IDs, names and per-professor counts are preserved.
- Global name/keyword browsing filters in Neon and returns compact faculty cards, without transporting every professor's keyword list. Search semantics retain AND between query words/filter types and OR within keyword/rank/university selections. The global keyword picker fetches at most 100 options and searches all options on the server.
- Direct professor URLs fetch one compact faculty card, retain invalid/missing-ID handling and provide a loading boundary. In-app navigation can display the already-known card immediately.
- Bio and publications load independently. Bio transports the displayed English text only; Korean text and sources remain stored in Neon. Publications are loaded 20 at a time, retaining the bounded scrolling area and a `Load more research` button. No stored publications were deleted.
- Research metadata and results have independent caches. Article pages contain 20 records without the complete keyword facet catalog. Opening the keyword picker requests the top 100 scoped keywords; typing searches all scoped keywords. Facets are independent of article pagination and keyword selection, matching the previous scope/count semantics.
- Hover/focus prefetch covers university cards, professor Bio/publications, journal cards and Research metadata. Failures do not block navigation.
- Research UI and Markdown rendering are separate lazy-loaded JavaScript chunks.

## Cache and failure behavior

- Only public GET directory, professor and Research endpoints use these caches. Chat, model responses and personal API keys are excluded.
- Browser HTTP cache: 60 seconds. Tab-memory cache: 5 minutes, up to 80 entries / approximately 12 MB of JSON text. Filter/navigation state is reset separately.
- Worker memory plus Cloudflare Workers Cache API: 5 minutes for article pages/facets; 10 minutes for directory/Bio/professor publications/journal metadata. No new KV/R2 resource, paid binding or migration is needed. Edge entries are local to the serving Cloudflare cache location, rather than globally synchronized.
- Same-key concurrent reads coalesce. Both server and tab caches are bounded. Failed responses are not cached; retry controls remain available. Cross-layer TTLs can delay visible updates by roughly 15 minutes when navigating cached data; an already open screen does not poll automatically.
- New Neon read paths use a 12-second fetch timeout. Public APIs emit `X-Data-Cache` and `Server-Timing: data;dur=...` for diagnosis and return sanitized failures with `no-store`.
- Monthly collection/Neon import and the existing AI tools/credentials were not changed. New hires in the existing 35 universities are read from Neon, without adding them to a static roster. Changing the fixed school scope itself requires updating the university display snapshot.

## Measurements

Byte counts are uncompressed response bodies. Before values are measured on the deployed pre-change Worker; after values are from the local production build using the same Neon data. Sizes are comparable; local response times must not be treated as deployed/mobile timings.

| Resource | Before | After |
| --- | ---: | ---: |
| University home HTML | 3,374,680 bytes | 44,780 bytes |
| Global faculty directory response | 3,030,625 bytes | 261,289 bytes |
| Chicago-scoped directory response | Full directory required | 109,601 bytes |
| Research first page | 652,967 bytes | 42,175 bytes |
| Research keyword options | All facets embedded in each page | Separate, 9,558 bytes / top 100 |
| Bradley Shapiro detail | 22,423 bytes combined | 1,024-byte Bio + 14,010-byte publication response |

Local production HTTP samples: home 61 ms first / 4 ms repeat; Research shell 62 / 4 ms; Copilot shell 63 / 5 ms. Global directory 771 / 7 ms; Chicago directory 1,288 / 2 ms; Research metadata 379 / 7 ms; article page 385 / 5 ms; Shapiro Bio 85 / 4 ms; publications 90 / 4 ms. Repeat public API responses reported `X-Data-Cache: memory`.

Pre-change deployed samples included a 21-second directory 503, a 32.5-second home response, and later a 6.6-second home response. Those variable network/DB timings are not a controlled before/after benchmark. Cold Worker/Neon requests, network distance, external faculty photos and model generation time can still add latency.

## Validation

- `node scripts/test_public_data.mjs --live-db`: passed cache coalescing/reuse/expiry, failure retries, query validation, exact keyword/count encoding roundtrip, 331-person roster, fixed-school parity, accent-insensitive name/keyword/alias searches versus the previous client filter, university/keyword intersections, Research journal/year/month/keyword filters, nonoverlapping article pages, all publications for the most prolific professor across pagination, and nonexistent IDs.
- `node scripts/test_chat.mjs`: passed existing native-tool agent/provider/streaming/security tests; no real paid model calls were made.
- `npm run cf:build`: passed Next.js types/static generation and OpenNext Worker build.
- `npm run cf:check`: passed Wrangler deployment dry-run; existing self-reference/rate-limiter/asset bindings remain sufficient.
- Local production HTTP: static pages and cached API behavior verified without opening a browser. No visual/mobile browser check was performed, per the user's preference.

## Deployed Worker verification

The GitHub code push `a97fac2` was automatically deployed. Public `curl` requests confirmed the new response shapes and `X-Data-Cache: edge`; no browser was opened.

| Resource | Deployed response | Deployed cached sample |
| --- | ---: | ---: |
| Home | 44,779 bytes; 1.38–1.81 s across samples | Static shell; no Neon lookup |
| Research page 1 | 42,175 bytes; first observed miss 4.04 s | 1.15–1.34 s; data handler 22–27 ms |
| Journal metadata | 2,977 bytes; miss 2.45 s | 1.22 s; data handler 18 ms |
| Global faculty directory | 261,289 bytes; miss 3.22 s | 1.49 s; data handler 25 ms |
| Chicago faculty directory | 109,601 bytes; miss 2.37 s | 1.65 s; data handler 29 ms |
| Shapiro Bio | 1,024 bytes; miss 1.84 s | 2.01 s; data handler 29 ms |
| Shapiro research page | 14,010 bytes; miss 1.88 s | 0.92 s; data handler 5 ms |

These are small samples of fresh HTTP clients, including connection/TLS/transport and Worker processing outside the measured data handler. They are not mobile rendering measurements or a controlled latency distribution. In particular, the Bio cached HTTP sample was slower overall despite a much faster data handler, illustrating network/request overhead. Within the same tab, a valid client-cache entry avoids that HTTP request entirely. Cold cache misses still incur Neon/network latency. No claim is made that every first request is subsecond.
