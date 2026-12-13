import pytest
import tools

class Response:
    def __init__(self,status,payload): self.status_code=status; self._payload=payload; self.ok=200 <= status < 400
    def json(self): return self._payload

def test_adzuna_request_uses_expected_endpoint_and_params(monkeypatch):
    captured={}
    def fake_get(url,params,timeout):
        captured.update(url=url,params=params,timeout=timeout)
        return Response(200,{"results":[]})
    monkeypatch.setattr(tools.requests,"get",fake_get)
    assert tools.fetch_adzuna("Data Analyst","Bangalore, India","India",app_id="private-id",app_key="private-key")==[]
    assert captured["url"]=="https://api.adzuna.com/v1/api/jobs/in/search/1"
    assert captured["params"]["app_id"]=="private-id"
    assert captured["params"]["app_key"]=="private-key"
    assert captured["params"]["what"]=="Data Analyst"
    assert captured["params"]["where"]=="Bangalore, India"

def test_http_error_preserves_status_and_redacts_credentials(monkeypatch):
    monkeypatch.setattr(tools.requests,"get",lambda *a,**k: Response(401,{"error":"Invalid app_key=private-key for private-id"}))
    with pytest.raises(tools.AdzunaAPIError) as caught:
        tools.fetch_adzuna("Analyst","Bangalore","in",app_id="private-id",app_key="private-key")
    assert caught.value.status_code==401
    assert "private-key" not in str(caught.value)
    assert "private-id" not in str(caught.value)
