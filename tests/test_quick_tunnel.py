"""Local checks only. Never open a public tunnel during tests."""

import socket
from unittest.mock import Mock

import pytest

from web import quick_tunnel as tunnel


def test_share_after_https_check_and_clean_up(tmp_path, monkeypatch):
    pytest.importorskip("waitress")
    pytest.importorskip("flask")
    import web_demo

    monkeypatch.setitem(web_demo.app.config, "HOSTED", False)
    monkeypatch.setattr(web_demo, "DATA", tmp_path / "data")
    link = tmp_path / "Link.txt"
    stop = tmp_path / "stop.request"
    link.write_text("stale")
    proc = Mock()
    proc.poll.return_value = None
    url = "https://agrileaf-test.trycloudflare.com"
    command = []

    def launch(args, **options):
        assert not link.exists()
        command.extend(args)
        log = options["stdout"]
        log.write(f"INF |  {url}  |\n".encode())
        log.flush()
        return proc

    probe = tunnel.ready
    attempts = []

    def check(candidate):
        assert not link.exists()
        assert candidate == url
        attempts.append(candidate)
        if len(attempts) == 1:
            return False
        assert command[-1].startswith("http://127.0.0.1:")
        assert command[command.index("--http-host-header") + 1] == "localhost"
        assert probe(command[-1])
        return True

    def tick(delay):
        if len(attempts) == 2:
            assert link.read_text().strip() == url
            stop.touch()

    monkeypatch.setattr(tunnel.subprocess, "Popen", launch)
    monkeypatch.setattr(tunnel, "ready", check)
    # Fast-forward only the launcher's clock. Waitress uses real time.
    monkeypatch.setattr(tunnel, "time", Mock(monotonic=Mock(side_effect=range(0, 200, 20)), sleep=tick))
    tunnel.run("cloudflared", state=tmp_path, address=("127.0.0.1", 0))
    proc.terminate.assert_called_once()
    assert not any(t.name == "AgriLeaf-HTTP" for t in tunnel.threading.enumerate())
    assert attempts == [url, url]
    assert not link.exists() and not stop.exists()


def test_dns_error_is_retryable(monkeypatch):
    monkeypatch.setattr(tunnel.urllib.request, "urlopen", Mock(side_effect=socket.gaierror()))
    assert not tunnel.ready("https://example.invalid")


def test_failed_tunnel_reports_log(tmp_path):
    proc = Mock()
    proc.poll.return_value = 1
    with pytest.raises(SystemExit, match="cloudflared.log"):
        tunnel.monitor(proc, Mock(), tmp_path)
    assert not (tmp_path / "Link.txt").exists()
