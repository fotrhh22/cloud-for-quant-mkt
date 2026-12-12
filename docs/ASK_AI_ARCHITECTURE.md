# Ask AI: global access to site data

## Recommended connection

Use the website's server endpoint with LLM function calling. MCP is optional and becomes useful when exposing the same tools to external MCP clients. It is not required for the built-in chatbot, and does not itself retrieve or index the database.

Flow: browser chat → server `/api/chat` → model tool request → validated read-only Neon query → selected records → grounded answer with faculty/paper links. This is a plan; the current chatbot still uses the local directory lookup demo.

## Scope

All universities and faculty; current affiliations/ranks; saved English/Korean biographies; faculty publication records; the six-journal library; titles, available abstracts, OpenAlex keywords, publication dates, author/faculty matches; official profile, website, CV and photo links. Current browsing filters do not limit chat unless the user requests a restriction.

A saved CV or website URL provides a link, not the document's full content. CV/PDF and external website text are available to the model only if separately retrieved and parsed. An absent abstract or biography is not a license to infer its content.

## Initial read-only tools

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

Cloudflare Workers hosts the chat endpoint and Neon reads. The selected LLM provider key is a Worker Secret, separate from browser code and monthly collection jobs. Free hosting does not make LLM calls free. Actual Free-plan CPU compatibility must be checked after implementing and deploying the endpoint.

## Dedicated agent page

The main navigation now has Faculty / Research / AI Agent. `/agent` replaces the floating Ask AI launcher and drawer. The conversation stays in the Explorer session when switching tabs or opening a faculty result, and resets on reload. Mobile does not autofocus the composer or open the keyboard on entry. Recommendations still require the server/model connection described above; the current page clearly labels its directory lookup preview.

The intended model context remains professor ID/name/university/rank, English Bio, paper ID/title/available abstract/journal/year, OpenAlex keyword IDs/names, professor–paper relations, and canonical faculty/paper links. Logos, photos, raw API responses, CV URLs, metadata audit fields, and duplicate translations are not model input by default.
