# Projet 4: detecting unusual access after SSO login

Group mini-project. A fictional firm (Atlas Advisory Group, 80 users, two applications) whose
sessions are scored by an Isolation Forest and an autoencoder. All data is synthetic.

## Status (4 December 2026)

Done: company, normal sessions, shift schedule and the `off_shift` feature, run in Google Colab.
To do: unusual stories, `profiles.py`, `split.py`, the two detectors, evaluation, Keycloak lab.

See [the progress log](docs/02_Jihad_WP1_Data/Jihad_WP1_Progress.md) for results, assumptions and
the decisions the team still has to confirm.

## Layout

| Folder | Content |
|---|---|
| `src/` | `synth.py` (generator), `features.py` (the 9 features) |
| `notebooks/` | Executed Colab notebooks |
| `captures/` | Screenshots of the runs |
| `docs/` | Architecture and one guide per member (Markdown and PDF) |

## Run

Open a notebook in Google Colab and choose **Run all**. Or locally:

```
pip install -r requirements.txt
python src/synth.py
python src/features.py
```

`synth.py` writes the CSV files to `data/`, which is not committed.

Never commit a real secret. The value in the code is the public test value of the guide;
set `PROJET4_SECRET` for anything else.
