"""One safe live Adzuna request; never prints or logs credential values."""
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from config import credential_status
from tools import probe_adzuna, MissingAdzunaCredentials, AdzunaAPIError
import requests

status=credential_status()
print(f"Project .env: {'present' if status['dotenv_exists'] else 'missing'} ({status['dotenv_bytes']} bytes)")
print(f"python-dotenv installed: {status['python_dotenv_installed']}")
print(f"ADZUNA_APP_ID loaded: {status['app_id_loaded']}")
print(f"ADZUNA_APP_KEY loaded: {status['app_key_loaded']}")
if not status["adzuna_ready"]:
    print("Direct API request skipped: both credential variables are not available to this process.")
    raise SystemExit(2)
try:
    http_status,jobs=probe_adzuna("Data Analyst","Bangalore, India","in")
    print(f"Direct Adzuna request succeeded: HTTP {http_status}; {len(jobs)} posting(s) returned.")
except AdzunaAPIError as exc:
    print(f"Direct Adzuna request failed: HTTP {exc.status_code}: {exc}")
    raise SystemExit(1)
except MissingAdzunaCredentials:
    print("Direct API request skipped: credentials were unavailable at request time.")
    raise SystemExit(2)
except requests.Timeout:
    print("Direct Adzuna request failed: request timed out; no HTTP status received.")
    raise SystemExit(1)
except requests.ConnectionError:
    print("Direct Adzuna request failed: network connection could not be established; no HTTP status received.")
    raise SystemExit(1)
except requests.RequestException as exc:
    print(f"Direct Adzuna request failed: HTTP client error ({type(exc).__name__}); request URL redacted.")
    raise SystemExit(1)
