# 8. Decisions and limits

[Back to the README](../README.md)

## Decisions to confirm

| Decision | Reason | Effect |
|---|---|---|
| 80 users instead of the guide's example of 8 to 15 | A realistic company with real departments | 80 Keycloak accounts in Phase 2 |
| Ninth feature off_shift | The guide's eight features ignore the time of day | Model input size 9; to confirm with the professor |
| Schedule file as a new raw input | off_shift needs the planned hours | The Phase 2 lab must provide it |
| Owner of the Keycloak lab | The Phase 1 guide assigns it to nobody | To assign |
| Cold start: days 1 to 7 are warm-up | In a user's first sessions everything is new | 385 sessions left out of the split |
| Failed logins attached within 15 minutes | They carry no session key | Changes fail_ratio |
| log(1 + x) on four long-tailed columns | A few very large sessions would dominate | Changes distances and errors |
| off_shift left as 0 or 1 | Standardised, a 1 would be about 5.7 | Not yet compared with the scaled version |
| Legitimate novelty stays in train | It is legitimate and models should see change | 65 of 1610 train sessions |
| Only successful openings count as used | A refused page was never really seen | Changes new_resource_ratio |

## Limits

- Synthetic data tests the code. It **cannot prove detection quality**, because our own generator
  decides what is normal and what is atypical.
- All assumptions are chosen by us, not measured in a real company.
- off_shift cannot reveal an intruder who connects during the victim's own shift.
- HR, finance and IT users have small habit sets and may produce more false alarms (to be measured).
- The unusual stories are ones we wrote ourselves; real attackers may behave differently.
- Unusual sessions are about 5% of validation and test, far more than in reality, to keep results stable.
- A careful intruder during the victim's shift leaves almost no trace in these features.
- n_logins is 1 in every synthetic session, so it carries no information here. The login-only baseline
  therefore rests on fail_ratio and idp_duration_s, and idp_duration_s is 0 without a logout. This
  must be said when baseline and enriched results are compared.
- new_resource_ratio keeps falling after the warm-up (0.17 in week 2, 0.03 in week 9), so early
  training days look more "new" than the test days.
- On validation, normal sessions average -0.44 on scaled new_resource_ratio, while train averages 0:
  histories keep growing, so this feature drifts between train and later days.
