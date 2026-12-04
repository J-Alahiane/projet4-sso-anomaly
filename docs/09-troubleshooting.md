# 9. Troubleshooting

[Back to the README](../README.md)

| Problem | Cause | Fix |
|---|---|---|
| Check "office staff mostly in office hours" failed | It used only 5 runs: 16 of 222 logins (7.2%) were outside, while 60 runs over 3 seeds gave 2.0% to 3.0% | The check now uses 20 runs; the generator was not changed |
| "Allowed but outside the habits" pages were rarer than intended | The draw included the habit pages | Draw from allowed pages minus habits |
| off_shift would be ignored by Isolation Forest | If every normal session is on shift, the feature is constant in training and cannot be split | 3% of normal sessions are off shift |
| Colab refused to run: "Too many sessions" | Earlier notebooks still held runtimes | Terminate a finished session in the session manager |
| Colab stayed on "Connecting to Python 3" | Stale page | Reload the page and run all again |
| Notebook check on off_shift raised "Can only compare identically-labeled Series objects" | The two series listed the sessions in a different order; the error was in the check, not in profiles.py | Reorder with `reindex` before comparing |
