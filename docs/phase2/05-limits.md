# Limits of the lab

[Back to Phase 2](README.md) · [Back to the project README](../../README.md)

- The users are still scripted from our own assumptions (`src/synth.py`, seed 2). The lab shows that the
  pipeline works on real Keycloak and application logs, not that it catches real attackers.
- Users, roles and stories follow the same rules as Phase 1, so the two results are not independent.
- All sessions come from one computer: the IP address carries no information.
- Password hashing is deliberately weak to let 80 scripted users log in quickly. Never reuse this
  configuration outside the local lab.
- The test set has 36 unusual sessions and only 3 careful intruders, so each percentage rests on few cases.
- One seed for the company and one replay. The 5 seeds only change the training of the detectors.
