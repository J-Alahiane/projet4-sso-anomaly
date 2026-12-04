# 8. Decisions and limits

[Back to the README](../README.md)

## Decisions to confirm

| Decision | Reason | Effect |
|---|---|---|
| 80 users instead of the guide's example of 8 to 15 | A realistic company with real departments | 80 Keycloak accounts in Phase 2 |
| Ninth feature off_shift | The guide's eight features ignore the time of day | Model input size 9; to confirm with the professor |
| Schedule file as a new raw input | off_shift needs the planned hours | The Phase 2 lab must provide it |
| Owner of the Keycloak lab | The Phase 1 guide assigns it to nobody | To assign |
| Cold start rule for new_resource_ratio | In a user's first sessions everything is new | To define |

## Limits

- Synthetic data tests the code. It **cannot prove detection quality**, because our own generator
  decides what is normal and what is atypical.
- All assumptions are chosen by us, not measured in a real company.
- off_shift cannot reveal an intruder who connects during the victim's own shift.
- HR, finance and IT users have small habit sets and may produce more false alarms (to be measured).
- The unusual stories are ones we wrote ourselves; real attackers may behave differently.
- Unusual sessions are about 5% of validation and test, far more than in reality, to keep results stable.
- A careful intruder during the victim's shift leaves almost no trace in these features.
