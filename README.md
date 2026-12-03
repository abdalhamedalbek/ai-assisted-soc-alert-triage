# AI-Assisted SOC Alert Triage

[Try the demo](https://abdalhamedalbek.github.io/ai-assisted-soc-alert-triage/) · [My GitHub profile](https://github.com/abdalhamedalbek/abdalhamedalbek) · [LinkedIn](https://www.linkedin.com/in/abdalhamed-albek/)

![Project workflow overview](assets/project-overview.svg)

This showcase documents **Abdalhamid Albeik’s software and evaluation contributions** to a collaborative research prototype for prioritizing security alerts under a fixed analyst review budget. The prototype combines calibrated risk estimates, uncertainty-aware ranking, and an analyst workbench that explains why alerts were selected for review.

## Interactive demo

[Open the interactive SOC alert triage demo](https://abdalhamedalbek.github.io/ai-assisted-soc-alert-triage/)

The GitHub Pages demo lets you switch between two synthetic queues, set a budget from one to six alerts, and inspect a ranked alert, its score breakdown, and its review status. All 12 scenario-budget combinations were computed offline with the original deterministic fallback. The browser selects those saved results as you interact with the demo. The displayed uncertainty indicator is a severity-derived heuristic. No model or Python backend runs on GitHub Pages, and these examples do not measure operational performance.

## Problem

When incoming alerts exceed a Security Operations Center's review capacity, analysts need to decide which alerts to inspect first. This project models that decision as a queue with a hard limit of `B` reviews per time window. It tracks the evidence behind each alert and records how the scoring and allocation policy arrive at a decision.

## My contribution

- Built the out-of-core GUIDE data pipeline, temporal and incident-group-aware partitions, and evidence-to-alert correlation with traceable lineage.
- Implemented the hashed logistic-regression baseline, Platt calibration, entropy-based uncertainty, and out-of-distribution diagnostics.
- Developed the expected-utility ranking and hard-budget allocation policy, with explicit handling of uncertain alerts and a deterministic fallback.
- Built Wazuh and Suricata alert adapters, a SQLite-backed worker, a FastAPI service, and an analyst workbench with decision explanations and append-only feedback.

## How it works

The offline study groups evidence by source alert and preserves its link to the originating incident. A hashed linear model estimates actionability. Held-out calibration adjusts the estimated probabilities, and the policy uses contextual impact, review cost, uncertainty, and out-of-distribution flags to decide how to allocate available review slots. The decision trace explains both the priority score and the choice of queue position.

The operational prototype normalizes Wazuh JSON and Suricata EVE alerts into a shared schema and tokenizes sensitive identifiers before storing canonical records. A deterministic fallback controls the review queue. A separate live model runs in shadow mode, where it can be evaluated without changing what analysts review.

Tools used in the private implementation include Python, scikit-learn, Polars, DuckDB, PyArrow, SQLite, FastAPI, Wazuh, and Suricata.

![Analyst workbench showing a Wazuh lab alert, its score breakdown, and the feedback form](assets/workbench-wazuh-alert.png)

*Workbench capture from the controlled lab. The queue uses deterministic fallback scoring.*

<details>
<summary>See a Suricata alert in the workbench</summary>

![Analyst workbench showing the explanation for a benign Suricata lab alert](assets/workbench-suricata-alert.png)

</details>

## Evaluation

### GUIDE held-out test

The frozen evaluation covered 4,147,992 evidence rows, 717,361 correlated alerts, and 303,220 candidate incidents, with a budget of 50 alerts per hour. The primary endpoint was incident-level recall under that budget.

| Policy | Incident Recall@50 (95% CI) | Incident Precision@50 (95% CI) |
| --- | ---: | ---: |
| Full policy | 0.070995 [0.066630, 0.075933] | 0.424352 [0.405414, 0.443775] |
| Utility-only comparator | 0.070387 [0.066065, 0.075362] | 0.406276 [0.382884, 0.429863] |

The paired recall difference was 0.000608, with a 95% interval of [−0.000452, 0.001704]. The interval includes zero, so the evaluation did not establish a recall advantage. Both policies stayed within the hourly budget. The official GUIDE partitions overlap in time, and this study used a single dataset.

### Prospective Wazuh and Suricata pilot

Both the shadow model and the fallback selected all 47 reviewed alerts because the budget was 50. Both reached Recall@50 of 1.0 and Precision@50 of 0.4255, with zero workload reduction. Six predefined checks failed, including the minimum sample requirement of 1,000 and the drift-readiness check. The learned model remained in shadow mode. The lab pilot provides integration evidence with limited applicability to operational performance.

Results are summarized from the project's local frozen reports, `guide-confirmatory-external-a1170a8b68bfee69` and `canonical-live-evaluation-2b5fd41e47351743`.

## Code available for review

- [`review_budget.py`](code-excerpts/review_budget.py) shows how review capacity and non-overlapping UTC windows are represented.
- [`selective_policy.py`](code-excerpts/selective_policy.py) shows how the offline policy routes uncertain and out-of-distribution alerts before budget allocation.

This repository includes documentation, two source excerpts, screenshots, and the static demo under `docs/`. The demo’s browser files and synthetic output examples can be inspected and downloaded. The complete fallback implementation, research pipeline, operational backend, model artifacts, and original datasets remain private. This checkout cannot run the end-to-end research prototype.

## Data and attribution

Microsoft GUIDE is the external dataset used in the offline evaluation. Its authors report releasing it under CDLA-Permissive-2.0. This repository shares aggregate results. [Dataset page](https://www.kaggle.com/datasets/Microsoft/microsoft-security-incident-prediction) · [GUIDE paper](https://arxiv.org/html/2407.09017v4) · [Dataset license](https://cdla.dev/permissive-2-0/)

Wazuh and Suricata are external integrations. Their upstream code and images are distributed separately under their respective terms. [Wazuh](https://github.com/wazuh/wazuh-docker) · [Suricata](https://github.com/OISF/suricata)
