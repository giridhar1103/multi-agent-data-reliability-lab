# Evaluation methodology

## **Reproduce**

```sh
reliability-lab eval --mode demo --output artifacts/demo
reliability-lab eval --mode live --seeds 11 --output artifacts/live
```

The default suite contains six incident families × four data seeds × two topologies = 48 runs. Families cover duplicate joins, incorrect refund signs, cancelled-order leakage, healthy controls, missing upstream rows, and missing semantic definitions.

Demo policies are authored for these known families. Their success establishes fixture and pipeline behavior, not LLM quality, generalization, or multi-agent superiority.

## **Ground truth and verification**

Evaluation labels live outside the model context. Agents receive the incident observations, current SQL, and business contract. A separate Python calculation computes expected daily values. Candidate SQL must match the incident snapshot and three additional synthetic snapshots. This catches some overfitting and semantic errors, but the fixtures and verifier are public and are not a sealed benchmark.

Changing numeric seeds within a fixed family tests different data values, not new classes of incident. A future stronger benchmark must add independently authored SQL, new schema names, multi-fault incidents, withheld incident families, and real dbt transformation projects.

## **Metrics**

- Exact cause accuracy across all requested runs.
- Correct terminal outcome, including no-change and abstention.
- Verified repair rate over the three repairable families.
- Unnecessary repair rate over healthy, missing-data, and ambiguous controls.
- Failed runs, wall time, provider-reported tokens, and model call counts.
- Wilson intervals for outcome accuracy; correlated fixtures limit their interpretation.

Failures remain in the denominator. Benchmark rows contain scenario, seed, topology, outcome, duration, model calls, and token totals. Reports identify mode, environment, and code version. Provider failures are not converted into successful demo runs.

The two topologies share tool evidence and call ceilings, but realized calls, prompts, and tokens differ. Results are not a matched-token causal experiment. Demo latency mostly measures process and graph overhead. This suite alone cannot establish which architecture performs better.

## **Live inference**

Model calls go through LangChain. `LAB_MODEL_PROVIDER=openai` covers the OpenAI API and any endpoint compatible with it, set by `LAB_MODEL_BASE_URL`. `LAB_MODEL_PROVIDER=anthropic` uses the Claude API and ignores the base URL. Each request carries the output schema, and the reply is validated again with Pydantic, with at most one retry per call and a persistent run-wide call ceiling.

```sh
export LAB_MODEL_PROVIDER=anthropic
export LAB_MODEL=claude-sonnet-5-6
export LAB_API_KEY=your-key
export LAB_MODEL_TIMEOUT=180
export LAB_MAX_OUTPUT_TOKENS=8000
reliability-lab eval --mode live --seeds 11 --output artifacts/live
```

Reasoning counts toward the output limit, so give reasoning models more room than the default 1,200 tokens. The model is offered no tools. Set an exact model ID so results can be compared later.

