import os
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles

from .evaluate import hunt_and_fill, sweep
from .mutation_engine import TARGET_SOURCE, check_baseline

ROOT = Path(__file__).resolve().parent.parent
WEB_DIR = ROOT / "web"


def _result_to_dict(r) -> dict:
    return {"mutant_id": r.mutant_id, "operator": r.operator, "description": r.description,
            "lineno": r.lineno, "survived": r.survived}


def create_app(precompute: bool = True) -> FastAPI:
    app = FastAPI(title="Mutant")
    app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

    state = {}
    if precompute:
        state["sweep"] = sweep()

    @app.get("/api/meta")
    def meta():
        return {
            "name": "Mutant", "target_source": TARGET_SOURCE,
            "qwen_key_set": bool(os.environ.get("QWEN_API_KEY")),
        }

    @app.get("/api/baseline")
    def baseline():
        return {"baseline_passes": check_baseline()}

    @app.post("/api/hunt")
    def hunt(use_llm: bool = True):
        result = hunt_and_fill(use_llm=use_llm)
        return {
            "before_score": result["before_score"], "after_score": result["after_score"],
            "total_mutants": result["total_mutants"], "survivors_before": result["survivors_before"],
            "survivors_after": result["survivors_after"], "newly_killed_mutant_ids": result["newly_killed_mutant_ids"],
            "equivalent_mutant_ids": result["equivalent_mutant_ids"], "genuine_gap_mutant_ids": result["genuine_gap_mutant_ids"],
            "covered_by_fallback": result["covered_by_fallback"], "uncovered_by_fallback": result["uncovered_by_fallback"],
            "llm_attempted": result["llm_attempted"], "llm_attempts": result["llm_attempts"],
            "generated_tests": result["generated_tests"],
            "before_results": [_result_to_dict(r) for r in result["before_results"]],
            "after_results": [_result_to_dict(r) for r in result["after_results"]],
        }

    @app.get("/api/sweep")
    def get_sweep():
        if "sweep" not in state:
            state["sweep"] = sweep()
        return state["sweep"]

    if WEB_DIR.exists():
        app.mount("/web", StaticFiles(directory=str(WEB_DIR)), name="web")

        @app.get("/")
        def index():
            return RedirectResponse(url="/web/index.html")

    return app


app = create_app()
