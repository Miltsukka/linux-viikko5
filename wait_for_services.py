import os
import time

import pymysql
import requests

from app import load_messages

deadline = time.monotonic() + 120

while time.monotonic() < deadline:
    try:
        load_messages("startup-check")
        response = requests.get(
            os.environ["OLLAMA_URL"] + "/api/tags",
            timeout=3,
        )
        response.raise_for_status()
    except (pymysql.MySQLError, requests.RequestException):
        print("Waiting for MariaDB and Ollama...", flush=True)
        time.sleep(2)
    else:
        print("MariaDB and Ollama are ready.", flush=True)
        break
else:
    raise SystemExit("Services did not become ready.")
