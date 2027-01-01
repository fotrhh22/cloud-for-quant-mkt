# Research Copilot evaluation

Run from the project root with Node 26, the existing app dependencies, DATABASE_URL and GEMINI_API_KEY in the environment or local env files. The benchmark sends real questions to the configured Gemini model and performs read-only Neon searches. It bypasses the browser, Worker, and route rate limiter. Model usage may incur charges.

```sh
npm install --prefix .next/copilot-tools --no-audit --no-fund promptfoo@0.128.0
sh scripts/copilot-eval/run.sh --filter-first-n 1
sh scripts/copilot-eval/run.sh
```

Check the single case before starting the suite. Stop on quota errors. Default concurrency is one. Set COPILOT_CONCURRENCY=2 to reproduce the initial load. The script builds the agent through scripts/test_chat.mjs. Results, model timing and retrieved links are local under .next/copilot-results-*.json and .next/copilot-runs-*.jsonl. Move them before cleaning .next. Exit 100 indicates failed assertions or execution errors.

Separate completed responses from transport errors. Measure first_text_ms and total_ms for completed answers only. Automated checks cover topical wording and linked papers. Manually check faculty identity, dates, cited abstract support and coverage before scoring quality.

## First run

Default gemini-3.8-flash, two concurrent questions, after reducing search rounds and context, before changing first-request retries. All 20 cases failed in step one. The 32 HTTP attempts included 20 HTTP 503, 11 HTTP 429 and one timeout. None reached Neon. An independent read-only comparison returned the same ordered IDs for five six-paper queries with 69,749 vs 46,753 JSON bytes. No successful latency or quality baseline was established.

## Compare Gemini models

These comparisons use a single model directly, without Gateway or automatic model switching, to keep responses attributable to the selected model. Override only the benchmark process. Use the same delay for both runs for a controlled comparison.

```sh
GEMINI_CHAT_MODEL=gemini-3.5-flash-lite sh scripts/copilot-eval/run.sh --delay 6000
GEMINI_CHAT_MODEL=gemini-3.1-flash-lite sh scripts/copilot-eval/run.sh --delay 6000
```

The delay is between questions, not between tool rounds. Count entries in the request summary’s attempts array to measure actual HTTP requests. Each completed question requires at least two requests. On HTTP 429, inspect quota and retry_delay events if supplied by Google. A quota identifier containing PerProjectPerModel refers to the named model within the project. The evaluation records only the identifier, affected model, limit and retry delay from the quota response.
