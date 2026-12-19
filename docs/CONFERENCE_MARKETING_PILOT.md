# ICML / NeurIPS: live OpenAlex keyword pilot

The earlier author-cache pilot and its three scripts were deleted. This replacement actually queried OpenAlex, without AI, embeddings, author restrictions, year restrictions, or Neon writes.

## Collection

- NeurIPS: `S4363606243`, verified live as `neural information processing systems`, type `conference`.
- ICML: `S4306419644`, verified live as `International Conference on Machine Learning`, type `conference`.
- Seed vocabulary: 1,334 existing OpenAlex keyword IDs from `data/faculty_catalog.json`. The reproducible name rule selects marketing, advertising, consumer/customer, pricing/price, retail, brand, purchase, shopping, assortment, recommendation, auction, marketplace, e-commerce, willingness-to-pay, revenue-management, click-through, satiation and user-preference terms. No new keyword IDs were invented or inferred by a model; this is a broad candidate vocabulary, not a claim that every seed is exclusively marketing.
- Each request intersects **primary** source ID with a batch of up to 40 keyword IDs joined by OR. Cursor pagination is implemented. Returned primary IDs are checked again locally.
- Initial live collection: 70 requests: two source lookups and 68 keyword-batch queries. Subsequent rule checks reused these exact responses; no additional model/API requests were required for classification.
- Query form: `filter=primary_location.source.id:S4306419644,keywords.id:keywords/<slug1>|keywords/<slug2>`.

The [OpenAlex source filter](https://help.openalex.org/how-to/repositories/) distinguishes primary source from any secondary location. Keyword documentation: [OpenAlex keywords](https://help.openalex.org/data/keywords/).

## Results

Counts are unique **OpenAlex Work IDs**, not independently verified unique intellectual papers.

| Conference | Retrieved | Include | Exclude | Hold |
| --- | ---: | ---: | ---: | ---: |
| NeurIPS | 365 | 224 | 120 | 21 |
| ICML | 249 | 125 | 104 | 20 |
| Total | 614 | 349 | 224 | 41 |

- Primary-source mismatch: **0** in the collected results. No ICMLCA or Machine Learning and Cybernetics source was queried.
- Included NeurIPS records: 112 with direct marketing title/text or an explicit marketing application; 112 with recommendation/auction/market-design topics in the title.
- Included ICML records: 68 with direct marketing title/text or an explicit marketing application; 57 with recommendation/auction/market-design topics in the title.
- Missing abstract: NeurIPS 3; ICML 10. A direct title signal can still pass; otherwise missing evidence is held.
- Three NeurIPS pairs share a normalized title and year. They remain separate Work IDs for audit; there may also be renamed versions that this pilot has not reconciled. Do not interpret 349 as a fully deduplicated publication count.

## Deterministic rules

1. Reject a mismatched primary Source ID, retracted/pulled record, or an explicitly identified workshop record.
2. Require at least one returned keyword ID to match the seed vocabulary.
3. Include a direct marketing title signal: advertising, consumer choice, customer churn, retail, shopping, contextual/dynamic pricing, etc.
4. Separately mark recommendation, collaborative filtering, auctions, bilateral trade and market/mechanism design titles as **adjacent** inclusions. These are not all empirical marketing papers.
5. Otherwise require a marketing signal or a preference/pricing/incentive signal with market context in a sentence of the abstract. Sentences explicitly offering only illustrative applications do not establish inclusion.
6. Hold illustration-only market mentions or inadequate text. Exclude available abstracts with no recognized market context.

Each result saves its reason, matched keyword IDs/names/scores, title, abstract, evidence sentences, source ID and original link. Keyword scores are retained for inspection, not used as a relevance threshold. There is no generic-method pass for causal inference, bandits, embeddings or LLMs alone.

## Actual examples

| Decision | Conference | Paper | Keyword evidence and reason |
| --- | --- | --- | --- |
| Include | NeurIPS | [Homogeneous Algorithms Can Reduce Competition in Personalized Pricing](https://doi.org/10.52202/085713-3365) | personalized pricing, consumer welfare, price discrimination; pricing and competition are explicit in the title |
| Include | NeurIPS | [Ad Auctions for LLMs via Retrieval Augmented Generation](https://doi.org/10.52202/079017-0585) | ad auctions, advertising rates; advertising-market topic |
| Include | ICML | [Doubly Robust Distributionally Robust Offline Contextual Pricing](https://proceedings.mlr.press/v306/xu26bz.html) | purchase decision; contextual pricing is explicit in the title |
| Exclude | NeurIPS | [Distributional Adversarial Attacks and Training in Deep Hedging](https://doi.org/10.52202/085713-4392) | option pricing retrieves it, but available text concerns financial hedging rather than consumer/marketing pricing |
| Exclude | ICML | [An Exterior Method for Nonnegative Matrix Factorization](https://proceedings.mlr.press/v306/lu26x.html) | recommender systems retrieves it, but available text does not establish a market application under these rules |
| Exclude | NeurIPS | [Position: If Innovation in AI systematically Violates Fundamental Rights, Is It Innovation at All?](https://doi.org/10.52202/085713-0626) | consumer trust retrieves it; a general governance benefit mention does not pass the marketing rule |

## Evaluation and limits

Exact Source IDs resolved the similarly named conference problem in this retrieval. They do not guarantee that OpenAlex's own source attribution, dates, abstracts or keyword assignment are correct. This is a source-and-keyword census of the returned records, not an exhaustive census of marketing papers across both proceedings: works lacking one of our existing keyword IDs cannot be retrieved by these queries.

The text gate remains a heuristic. It can miss relevant generic-method papers and can include papers that only apply a method to marketing data. Adjacent titles are intentionally admitted separately. Position-paper/general-policy and financial option-pricing examples demonstrate why a keyword hit alone does not imply marketing fit. No measured precision/recall is claimed from this pilot.

Before publishing or scheduling, choose whether adjacent research should be displayed and reconcile version duplicates. No cron, Neon ingestion, or front-end changes were made in this task.

## Reproduction and artifacts

```sh
# Live API requests; reads the existing OPENALEX_API_KEY through openalex_client.
python3 scripts/collect_conference_marketing.py

# Re-evaluate identical responses without refreshing them.
python3 scripts/collect_conference_marketing.py --cached

python3 -m unittest discover -s scripts -p test_collect_conference_marketing.py
```

Local, git-ignored output directory: `data/conference_marketing_live/`.

- `keyword_seeds.json`: all 1,334 seed IDs, names and their existing paper counts.
- `neurips.json`, `icml.json`: every returned record and deterministic classification.
- `requests.json`: exact query filters and pagination/count audit, without API secrets.
- `summary.json`, `run_history.json`: current result totals and run metadata.
- `REPORT.md`: full include/exclude/hold lists with links and matched keywords.

Seven offline regression tests cover source mismatches, direct versus adjacent topics, noisy keyword-only matches, illustrative applications, missing text, general AI-policy mentions and explicit market applications.
