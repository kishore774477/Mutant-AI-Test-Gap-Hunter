from fastapi.testclient import TestClient

from mutant.server import create_app


def _client():
    return TestClient(create_app(precompute=False))


def test_meta_endpoint():
    r = _client().get("/api/meta")
    assert r.status_code == 200
    data = r.json()
    assert data["name"] == "Mutant"
    assert "def classify_age" in data["target_source"]
    assert isinstance(data["qwen_key_set"], bool)


def test_baseline_endpoint():
    r = _client().get("/api/baseline")
    assert r.status_code == 200
    assert r.json() == {"baseline_passes": True}


def test_hunt_endpoint_shape():
    r = _client().post("/api/hunt?use_llm=false")
    assert r.status_code == 200
    data = r.json()
    for key in (
        "before_score", "after_score", "total_mutants", "survivors_before", "survivors_after",
        "newly_killed_mutant_ids", "equivalent_mutant_ids", "genuine_gap_mutant_ids",
        "covered_by_fallback", "uncovered_by_fallback", "llm_attempted", "llm_attempts",
        "generated_tests", "before_results", "after_results",
    ):
        assert key in data
    assert data["after_score"] >= data["before_score"]


def test_sweep_endpoint_shape():
    r = _client().get("/api/sweep")
    assert r.status_code == 200
    data = r.json()
    assert "before_score" in data
    assert "fallback_only_after_score" in data
    assert "equivalent_mutant_ids" in data


def test_dashboard_is_served():
    r = _client().get("/web/index.html")
    assert r.status_code == 200
    assert "Mutant" in r.text


def test_root_redirects_to_dashboard():
    r = _client().get("/", follow_redirects=False)
    assert r.status_code in (307, 308)
    assert r.headers["location"] == "/web/index.html"
