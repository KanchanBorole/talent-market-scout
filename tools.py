"""Adzuna API integration exposed as a LangChain tool."""
import requests
import re
from langchain_core.tools import tool
from config import settings

COUNTRY = {"india":"in", "united states":"us", "usa":"us", "united kingdom":"gb", "uk":"gb", "canada":"ca", "australia":"au", "germany":"de"}

class MissingAdzunaCredentials(RuntimeError):
    """Raised before a request when either required key is unavailable."""

class AdzunaAPIError(RuntimeError):
    """HTTP failure carrying a safe status and sanitized API message."""
    def __init__(self, status_code, message):
        super().__init__(message)
        self.status_code = status_code

def _request_adzuna(role, location, country, page, results_per_page, app_id=None, app_key=None):
    app_id = app_id or settings.adzuna_app_id
    app_key = app_key or settings.adzuna_app_key
    if not app_id or not app_key:
        raise MissingAdzunaCredentials("Adzuna credentials are unavailable to the running process.")
    country = COUNTRY.get(country.strip().lower(), country.strip().lower())
    url = f"https://api.adzuna.com/v1/api/jobs/{country}/search/{page}"
    response = requests.get(url, params={"app_id":app_id,"app_key":app_key,"what":role,"where":location,"results_per_page":min(results_per_page,50),"sort_by":"date","max_days_old":30,"content-type":"application/json"}, timeout=20)
    if not response.ok:
        # Do not include response/request URLs: Adzuna auth parameters are in
        # the query string and requests exceptions may echo them.
        message="Adzuna rejected the request."
        try:
            body=response.json()
            candidate=body.get("error") or body.get("message") if isinstance(body,dict) else None
            if isinstance(candidate,str) and candidate:
                message=candidate[:240]
            message=message.replace(app_id,"[redacted]").replace(app_key,"[redacted]")
            message=re.sub(r"(?i)(app_id|app_key)\s*[:=]\s*[^&\s]+",r"\1=[redacted]",message)
        except (ValueError, TypeError):
            pass
        raise AdzunaAPIError(response.status_code,message)
    return response

def _normalize_response(response, country):
    payload=response.json()
    out=[]
    for item in payload.get("results",[]):
        lo=item.get("salary_min"); hi=item.get("salary_max")
        out.append({"id":str(item.get("id") or ""),"title":item.get("title") or "","company":(item.get("company") or {}).get("display_name"),"location":(item.get("location") or {}).get("display_name"),"description":item.get("description") or "","url":item.get("redirect_url"),"created":item.get("created"),"salary_min":lo,"salary_max":hi,"salary_period":"year" if lo is not None or hi is not None else None,"currency":{"in":"INR","us":"USD","gb":"GBP","ca":"CAD","au":"AUD","de":"EUR"}.get(country)})
    return out

def fetch_adzuna(role, location, country="in", page=1, results_per_page=50, app_id=None, app_key=None):
    country = COUNTRY.get(country.strip().lower(), country.strip().lower())
    response=_request_adzuna(role,location,country,page,results_per_page,app_id,app_key)
    return _normalize_response(response,country)

def probe_adzuna(role, location, country="in"):
    """One direct connection check; returns HTTP status and normalized postings."""
    country = COUNTRY.get(country.strip().lower(), country.strip().lower())
    response=_request_adzuna(role,location,country,1,1)
    return response.status_code,_normalize_response(response,country)

@tool
def adzuna_jobs_search(role: str, location: str, country: str = "in", page: int = 1) -> list[dict]:
    """Search real public job postings via Adzuna for a job role and location."""
    return fetch_adzuna(role,location,country,page)
