# Medicare Part B payment patterns and review prioritization

**[Open the live Streamlit dashboard](https://esther-ibrahim-medicare.streamlit.app/)** · Explore payment patterns, compare provider groups and see how the two screening methods prioritize reviews.

**Esther Ibrahim** · Python · SQL · DuckDB · scikit-learn · Streamlit

Which provider services merit a closer look when reviewers have limited time? I compared Medicare payment rates within peer groups and used Isolation Forest to identify unusual combinations of payment and service volume.

## 2024 results

The public file contains **9,781,673 aggregated rows** across **1,207,473 provider identifiers**, representing approximately **$97.29 billion** in estimated payments. Ophthalmology accounted for 8.0% of estimated payments, while clinical laboratories reported the most service units. The two rankings answer different questions because a unit varies by procedure.

| Review stage | Result |
|---|---:|
| Rows eligible for screening | 5,797,183 (59.3%) |
| Rows flagged by either method | 66,569 (1.15% of eligible rows) |
| Distinct NPIs represented in the queue | 40,929 |

A reviewer can start with rows flagged by both screens, examine the procedure and setting, then compare the payment per unit with the peer median. A flag alone cannot establish an improper payment.

## How sensitive is the workload?

At the saved cutoff, **3,873 rows** triggered both methods. The model added **50,161 rows** beyond the peer rule. Moving to the next stricter scenario reduced the queue by **25,011 rows** while keeping the peer rules fixed.

![Review counts by threshold and screening method](review_workload.png)

[Compare the five scenarios](threshold_sensitivity.csv) · P denotes the calibration percentile.

## How the screens work

1. **Prepare the data.** Profile the source in DuckDB, check missing fields and duplicate keys, and store processed rows in Parquet. Estimate payments by multiplying average Medicare payment by service units.
2. **Define peers.** Compare the same provider type, state, procedure and facility setting. Require valid inputs, at least 20 units, at least 30 distinct NPIs per group and a positive median. Each provider contributes to its own benchmark.
3. **Flag high rates.** Require a rate above both 125% of the peer median and the third quartile plus 1.5 times the interquartile range.
4. **Score unusual combinations.** Fit Isolation Forest on transformed relative payment and service volume. Separate providers for training and calibration. Use the calibration sample’s 99th percentile as the model cutoff.
5. **Prioritize review.** Assign three points for both screens, two for peer only and one for model only. The model can also identify unusually low payments. The points define review order and carry no probability interpretation.

## Reproduce the analysis

Download the 2024 **Medicare Physician & Other Practitioners by Provider and Service** CSV from [CMS](https://data.cms.gov/provider-summary-by-type-of-service/medicare-physician-other-practitioners/medicare-physician-other-practitioners-by-provider-and-service). Place the extracted CSV in `data/raw/` and check the input filename in Notebook 01.

From the project directory on macOS, run these commands in Terminal.

```bash
mkdir -p data/raw data/processed docs images dashboard
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

Open the notebooks in VS Code and select the Python environment in `.venv`. Run 01 through 05 in order for ingestion, exploration, benchmarking, model scoring and queue creation. Run 06 to launch the local dashboard and 07 to check the queue and compare thresholds. Both use the output of 05.

## Interpretation and limits

The analysis covers published aggregates. Low-volume observations may be suppressed. Unscored rows lack adequate comparison data and should remain separate from rows that passed screening. Beneficiary counts can overlap. Both methods use payment information, and scoring includes training rows. Without adjudicated outcomes, threshold sensitivity measures workload only. Accuracy, fraud and savings remain unverified.

Raw files, provider-level results and dashboard exports stay local.
