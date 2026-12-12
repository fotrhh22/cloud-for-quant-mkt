# Ask AI: global access to site data

## Recommended connection

The implemented endpoint uses a model-produced JSON search plan and parameterized server-side SQL. MCP is optional for external clients; it is not required for this chatbot.

Flow: browser chat → server `/api/chat` → JSON search plan → validated read-only Neon queries → selected records → grounded answer with faculty/paper links. The old rule-based demo has been removed.

## Scope

All universities and faculty; current affiliations/ranks; saved English/Korean biographies; faculty publication records; the six-journal library; titles, available abstracts, OpenAlex keywords, publication dates, author/faculty matches; official profile, website, CV and photo links. Current browsing filters do not limit chat unless the user requests a restriction.

A saved CV or website URL provides a link, not the document's full content. CV/PDF and external website text are available to the model only if separately retrieved and parsed. An absent abstract or biography is not a license to infer its content.

## Possible future function-calling tools

- `search_faculty(query, university_ids?, ranks?, keyword_ids?, limit?)`
- `get_faculty_profile(faculty_id)` including stored Bio and reference links
- `search_research(query, keyword_ids?, journal_ids?, year_from?, year_to?, faculty_ids?, limit?)`
- `get_research(work_ids)` for stored abstracts and canonical DOI links
- `get_faculty_research(faculty_ids, year_from?, limit?)` across all stored faculty publications, including papers outside the six-journal archive
- `get_directory_stats()` for exact counts

The server builds parameterized SQL from validated arguments. The model does not receive database credentials or generate unrestricted SQL. Deduplicate papers by DOI/OpenAlex Work ID while retaining professor relationships. Query tools operate on the full database; only relevant records are placed in each model request. Bound result sizes and tool rounds, and report truncated coverage when it matters.

## Recommendation behavior

For a user interest or pasted paper text, retrieve matching papers by title/abstract/keywords, aggregate matching evidence by faculty, then inspect candidate biographies and their research. Return candidate faculty with concrete matching reasons and paper references. Include faculty outside the six journals through the faculty publications source. Recent publication weight can be added explicitly; keyword counts alone should not be presented as a definitive fit score. A future semantic index is optional for paraphrase coverage, not required to expose all records.

Responses reference server-validated faculty IDs and paper IDs/DOIs; UI links open the existing faculty page and original article. Use stored biographies for background and OpenAlex papers for research evidence. Treat retrieved text as data, and do not invent results when only a title is stored.

## Deployment

Cloudflare Workers hosts the chat endpoint and Neon reads. The default Gemini key is a Worker Secret. Visitor-provided keys are request-scoped and not stored; monthly collection jobs remain separate. Free hosting does not make LLM calls free. Actual Free-plan CPU compatibility must be checked after implementing and deploying the endpoint.

## Dedicated agent page

The main navigation now has Faculty / Research / AI Agent. `/agent` replaces the floating Ask AI launcher and drawer. The conversation stays in the Explorer session when switching tabs or opening a faculty result, and resets on reload. Mobile does not autofocus the composer or open the keyboard on entry. Recommendations still require the server/model connection described above; the current page clearly labels its directory lookup preview.

The intended model context remains professor ID/name/university/rank, English Bio, paper ID/title/available abstract/journal/year, OpenAlex keyword IDs/names, professor–paper relations, and canonical faculty/paper links. Logos, photos, raw API responses, CV URLs, metadata audit fields, and duplicate translations are not model input by default.

## Implemented provider connection

`/api/chat` now supports two connection modes:

- `default`: server-only `GEMINI_API_KEY`, with `GEMINI_CHAT_MODEL` defaulting to `gemini-3.8-flash`. The user explicitly selected the existing Bio-generation key; this is not a claim of free API billing.
- `custom`: the visitor selects Gemini, OpenAI, or Claude and supplies a compatible text/chat model and personal API key. The key is kept only in React memory for the current tab and sent over HTTPS with each request. It is never persisted to Neon, browser storage, logs, or conversation prompts. Infisical and login are not connected yet.

The client has no server-key fallback. `GET /api/chat` reports only default availability/model; API keys are never returned. On Cloudflare, `GEMINI_API_KEY` must be a runtime Worker Secret. A local `.env` key is deliberately removed from the deployable bundle by the existing build script, so pushing code alone does not configure the production key.

Each question uses at most two model requests with no Google Search: first a bounded JSON search plan (short English topics/name queries, resolving conversation follow-ups), then a database-grounded answer. Parameterized SQL searches all faculty biographies/publications and the six-journal archive. The server limits results, deduplicates papers, merges faculty links, supplies exact directory totals, and validates returned faculty/reference IDs against retrieved records. Citation links come from stored data; no logos, photos, CV documents, audit payloads, or Korean Bio duplicates are sent to the model. Retrieval is lexical rather than an exhaustive semantic ranking; short English phrase generation improves multilingual queries but does not guarantee recall.

Provider endpoints are fixed to Google/OpenAI/Anthropic. API error responses are mapped to safe messages; keys and raw upstream/database errors are not echoed. Body/message/model limits and same-origin checks apply. The native Workers `AI_RATE_LIMITER` binding allows approximately six requests per minute per source IP/location; this is abuse reduction, not a strict global spending cap. Local Next.js uses an in-memory development fallback. Free Worker CPU limits still require deployment measurements; no additional production display verification was requested.

Test without paid model calls:

```sh
node scripts/test_chat.mjs
node scripts/test_chat.mjs --live-db
```

Browser regression tests mock `/api/chat` so they never make paid LLM calls. Live model checks must be explicitly selected; no background calls or automatic provider fallback are used.

## Deployment troubleshooting: request origins and Gemini location

Local Next.js requests may use `localhost` in Origin while the framework constructs Request.url with `127.0.0.1`. The chat origin guard accepts loopback aliases only in development with the same protocol/port; production keeps exact-origin checks.

On 2026-12-12 the deployed model was `gemini-3.8-flash`, but Google returned HTTP 400 for the Cloudflare outbound location, not an unsupported model. Provider errors now distinguish unsupported location, invalid/expired key, model-not-found, quota, bad request settings and transient availability without exposing upstream bodies or credentials. `wrangler.jsonc` uses the placement region hint `gcp:us-east4` to request execution near US East rather than the incoming user's default edge location. This does not change plans or providers; static assets remain served at the nearest edge. Placement hints are not an absolute IP-geolocation guarantee, so API behavior must be checked after deployment.

The connection selector is now a compact pill beside Send inside the composer. Its menu opens upward without resizing the chat, closes on outside click or Escape, and keeps model/key controls from submitting the chat form.

## Dynamic provider models

The visitor connection selector now supports Gemini, OpenAI and Claude (OpenRouter removed). After a provider and API key are entered, a debounced POST to `/api/chat/models` lists the models through the provider's authenticated Models API. Credentials remain in headers upstream and are not placed in URLs, persisted, logged, or returned. Model names are selected from the resulting dropdown instead of free text; changing provider/key clears the selected model and cancels stale requests. Reload models retries discovery. Choosing a model closes the menu.

Gemini filters `supportedGenerationMethods` for `generateContent`; image/audio/live/embedding models are excluded. OpenAI's Models API has no per-endpoint capability metadata, so the application conservatively filters conventional GPT/o-series text model IDs and excludes specialist models. Claude follows Models API pagination and excludes retired models. Discovery is metadata-only and does not probe models with paid generation calls; an API-listed model can still require project permissions/quota.

OpenAI generation now uses Responses API (`store:false`), while Claude uses Messages API with API version `2026-10-21` and Bearer authentication, matching current documentation. Both retain the same bounded database search and grounded-answer flow as Gemini. The default site Gemini connection remains server-configured.

Verification: mocked provider request/response shapes, pagination, text-only filtering, credential isolation and removed-provider rejection; real Gemini Models API returned 27 text models including the configured default. No live OpenAI/Claude keys were supplied, so their integration is verified against documented API shapes with mocks.

References: https://aistudio.google.com/api-reference/models ; https://developers.openai.com/api/reference/resources/models/methods/list ; https://platform.claude.com/docs/en/api/models/list ; https://platform.claude.com/docs/en/api/messages/create
