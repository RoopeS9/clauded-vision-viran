"""Smoke test of live mode against the app running in-process. Needs real keys; skipped otherwise.

    ANTHROPIC_API_KEY=... HILMA_API_KEY=... python -m pytest -q live/tests/test_live_smoke.py -s
"""
import os
import socket
import sys
import threading
import time

import pytest
import uvicorn

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))

import app as live_app  # noqa: E402
import smoke  # noqa: E402

HAVE_KEYS = bool(os.environ.get("ANTHROPIC_API_KEY") and os.environ.get("HILMA_API_KEY"))


@pytest.fixture()
def server(tmp_path, monkeypatch):
    monkeypatch.setenv("LIVE_DATA_DIR", str(tmp_path))
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    port = s.getsockname()[1]
    s.close()
    srv = uvicorn.Server(uvicorn.Config(live_app.create_app(), host="127.0.0.1", port=port, log_level="warning"))
    t = threading.Thread(target=srv.run, daemon=True)
    t.start()
    for _ in range(100):
        if srv.started:
            break
        time.sleep(0.05)
    assert srv.started
    yield f"http://127.0.0.1:{port}"
    srv.should_exit = True
    t.join(5)


def run_smoke(url, *extra):
    return smoke.main(["--url", url, "--user", "judge", "--password", "secret", *extra])


def test_replay_smoke_in_process(server, capsys):
    """No keys needed: the same checks a deployed instance gets."""
    assert run_smoke(server) == 0, capsys.readouterr().out
    assert "FAIL" not in capsys.readouterr().out


def test_smoke_fails_loudly_on_wrong_password(server, capsys):
    assert smoke.main(["--url", server, "--user", "judge", "--password", "wrong"]) == 1
    assert "FAIL" in capsys.readouterr().out


@pytest.mark.skipif(not HAVE_KEYS, reason="needs ANTHROPIC_API_KEY and HILMA_API_KEY (real live run)")
def test_live_run_valkean_ruusu(server, capsys):
    code = run_smoke(server, "--live", "--budget", "120")
    out = capsys.readouterr().out
    print(out)
    assert code == 0, out
