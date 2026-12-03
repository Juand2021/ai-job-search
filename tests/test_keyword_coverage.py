import json
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))
from keyword_coverage import coverage  # noqa: E402

TOOL = Path(__file__).resolve().parent.parent / "tools" / "keyword_coverage.py"


def test_folds_accents_case_and_whole_words():
    text = "Diseñé sistemas RAG con LangGraph y Azure OpenAI. Integración de APIs."
    kws = [{"term": "rag"}, {"term": "integracion de APIs"}, {"term": "R"},
           {"term": "Retrieval-Augmented Generation", "aliases": ["RAG"], "priority": "preferred"},
           {"term": "Kubernetes"}]
    res = coverage(text, kws)
    got = {r["term"]: r["covered"] for r in res["rows"]}
    assert got == {"rag": True, "integracion de APIs": True, "R": False,
                   "Retrieval-Augmented Generation": True, "Kubernetes": False}
    assert res["required_pct"] == 50
    assert res["preferred_pct"] == 100
    assert res["missing_required"] == ["R", "Kubernetes"]


def test_cli_rejects_bad_priority(tmp_path):
    (tmp_path / "cv.txt").write_text("Python", encoding="utf-8")
    (tmp_path / "k.json").write_text(json.dumps([{"term": "Python", "priority": "must"}]), encoding="utf-8")
    out = subprocess.run([sys.executable, str(TOOL), "--text", str(tmp_path / "cv.txt"), "--keywords", str(tmp_path / "k.json")],
                         capture_output=True, text=True)
    assert out.returncode == 1
