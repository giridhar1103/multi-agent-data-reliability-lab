# Live inference results

A twelve-case run recorded on **2026-09-27** using a hosted OpenAI model and an earlier version of the model client. Configuration: default model, seed 11, and an eight-call budget per investigation. The exact model version was not recorded.

## **Results**

| Topology | Expected outcomes | Inference failures | Calls with usage records |
|---|---:|---:|---:|
| Single-agent | 6/6 | 0 | 9 |
| Multi-agent | 2/6 | 4 | 13 |

[Full report](results.md) · [Raw rows](results.json)

The four failed runs stopped at the inference boundary. The saved error is `Live model call failed (RuntimeError); no demo fallback`. The underlying error output was not retained, so the specific cause is unresolved.

## **How to read these numbers**

These results do not rank the architectures. Runs were executed sequentially, the model was unpinned, and four cases failed before returning a decision. All twelve attempts remain in the denominator. A zero unnecessary-repair count is also inconclusive when some control cases failed to finish.

Call counts cover responses with usage records, not every attempt. Token totals include context added by the client and exclude unreported usage from failed calls. Reported latency includes failures. The original result files are unchanged.

## **Next comparison**

Pin the model version, interleave the two topologies, and retain sanitized provider error categories. Use independently written incidents and report completion rate alongside decision quality. Compare token budgets as well as outcomes.
