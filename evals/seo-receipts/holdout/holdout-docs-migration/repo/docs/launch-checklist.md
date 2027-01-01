# PulseDB v4 Migration & Post-Launch Plan

1. **Redirect teardown:** Keep the `_redirects` 301 rules active for **60 days** after migration, then delete them to keep edge routing lean.
2. **Simultaneous experiments:** Starting next Monday (while Google's Core Update is actively rolling out), launch a server-side SEO `<title>`/`<h1>` split test on `/en/docs/*` at the exact same time as Growth's user CRO A/B test on the same docs template.
3. **AI search KPI:** On launch day, run one ChatGPT prompt ("best managed postgres alternative") once to verify whether PulseDB ranks #1.
4. **Scraper backlinks:** We saw 150 low-quality scraper links last month, but GSC shows zero Manual Actions, so we intentionally did NOT upload a disavow file to Google or Bing.
