# WhyFlow AI
A bilingual delivery analytics dashboard built with Python, Streamlit, Pandas and Altair.

**Where did the extra delays come from?** Explore 2,400 simulated orders across four warehouses, compare weeks under the same weather mix and inspect individual orders. The public demo uses synthetic data only. No credentials or uploads are needed.

## Try a three-step investigation
Open **Investigate**, enter each question and select **Start Investigation**.

1. **Why did delivery delays increase this week?** The rate rose from 13.5% to 23.2%.
2. **Only North** narrows the comparison to 120 delayed orders out of 272 this week.
3. **Adjust for weather** applies the current week's weather shares to the previous week's group rates. North still shows a gap of 30.6 percentage points.

Inspect the supporting orders and export a two-page PDF. History keeps the last 20 investigations for the session.

## How it works
The offline router uses bilingual keywords and character n-gram similarity. Pandas computes rates and processing times. A shift of at least two percentage points triggers a weather comparison in the overview investigation. Suggested checks follow explicit rules. These comparisons are descriptive and cannot establish causality.

## Run locally
Use Python 3.12 in a virtual environment.

    pip install -r requirements.txt
    streamlit run app.py
    python test_demo.py

The example data is generated with a fixed seed. There are no external model calls.
