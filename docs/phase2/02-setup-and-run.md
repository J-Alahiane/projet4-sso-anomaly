# Setup and run

[Back to Phase 2](README.md) · [Back to the project README](../../README.md)

Tested on Windows 11 with Python 3.12. No virtual machine and no Docker.

## Install

1. Create the folder `keycloak-lab` in your home folder.
2. Unzip a Java 21 JDK in it (tested: Microsoft OpenJDK 21.0.13). The folder name must start with `jdk-21`.
3. Unzip Keycloak 26.8.4 in it. The folder name must start with `keycloak-`.
4. From the root of the repository:

```
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

To use another folder, set the environment variable `KEYCLOAK_LAB`.

## Run

Start Keycloak and the two applications. Wait for `LAB READY` and leave this terminal open; Ctrl+C stops everything.

```
python lab/start.py
```

In a second terminal, with the same environment activated:

```
python lab/replay.py --speed 1440
python lab/export_logs.py
python -m src.evaluate --all --data-root data/lab --output results/phase2 --overwrite
```

| Command | Time | What it does |
|---|---|---|
| `lab/replay.py` | 30 minutes | Deletes and recreates the realm `atlas`, then plays the 30 days |
| `lab/export_logs.py` | under a minute | Writes the raw files, labels and profiles in `data/lab/` |
| `src.evaluate` | a few minutes | Trains and evaluates both detectors with 5 seeds |

For a short trial, `python lab/replay.py --speed 1440 --first-day 19 --last-day 19` plays one day.

To open an application by hand, run `python lab/keycloak_admin.py` once to create the users, then go to
`http://127.0.0.1:5001`.

## Passwords

Test passwords and secrets are generated on each computer in `data/lab/secrets.json`. Git ignores this
file, so it is not in the repository. The Keycloak administrator is `admin`; the password is under `admin` in that file.

## Tests

```
python -m unittest discover -s tests
```

The lab tests (`tests/test_lab.py`) do not need Keycloak.

## Screenshots

`pip install playwright`, with Microsoft Edge installed. While the lab runs, call
`python lab/screenshots.py` with `setup`, `apps`, `live` or `events`.

## Problems met

| Problem | Cause | Fix |
|---|---|---|
| Every scripted login failed with `cookie_not_found` | Python does not send Keycloak's `Secure` cookies over plain HTTP | The replay removes that flag, for this local lab only |
| Logins to `app_docs` failed after the realm was recreated | The application kept the old signing keys | Keys are loaded again at each login |
| Java kept running after a stop | On Windows, `kc.bat` starts Java as a child process | `start.py` stops the whole process tree |
