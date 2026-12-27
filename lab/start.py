"""Start Keycloak and the two applications, and stop them together with Ctrl+C.

Keycloak and a Java 21 folder are looked for in ~/keycloak-lab (change it with KEYCLOAK_LAB).
"""
import os
import pathlib
import subprocess
import sys
import time

import requests

from config import APPS, KEYCLOAK, load_secrets

HOME = pathlib.Path(os.environ.get("KEYCLOAK_LAB", pathlib.Path.home() / "keycloak-lab"))


def wait_for(url, process, seconds=180):
    deadline = time.time() + seconds
    while time.time() < deadline:
        if process.poll() is not None:
            sys.exit(f"The program behind {url} stopped; see the messages above")
        try:
            if requests.get(url, timeout=5).ok:
                return print("ready:", url, flush=True)
        except requests.ConnectionError:
            time.sleep(1)
    sys.exit(f"{url} did not answer in {seconds} s")


if __name__ == "__main__":
    java = next(HOME.glob("jdk-21*"))
    keycloak = next(p for p in HOME.glob("keycloak-*") if p.is_dir())
    env = {**os.environ, "JAVA_HOME": str(java), "JAVA_OPTS_KC_HEAP": "-Xms256m -Xmx1024m",
           "KC_BOOTSTRAP_ADMIN_USERNAME": "admin", "KC_BOOTSTRAP_ADMIN_PASSWORD": load_secrets()["admin"]}
    script = keycloak / "bin" / ("kc.bat" if os.name == "nt" else "kc.sh")
    running = [subprocess.Popen([str(script), "start-dev", "--http-host=127.0.0.1", "--http-port=8080"], env=env)]
    try:
        wait_for(f"{KEYCLOAK}/realms/master", running[0])
        for name, url in APPS.items():
            running.append(subprocess.Popen([sys.executable, str(pathlib.Path(__file__).with_name("apps.py")), name]))
            wait_for(f"{url}/bye", running[-1])
        print("LAB READY", flush=True)
        running[0].wait()
    except KeyboardInterrupt:
        pass
    finally:
        for process in running:
            if os.name == "nt":  # kc.bat starts Java as a child, which terminate() would leave running
                subprocess.run(["taskkill", "/PID", str(process.pid), "/T", "/F"], capture_output=True)
            else:
                process.terminate()
