"""Share the AgriLeaf web demo temporarily through Cloudflare Quick Tunnel."""

import argparse
import os
import re
import shutil
import socket
import subprocess
import threading
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STATE = ROOT / "outputs" / "quick_tunnel"
ADDRESS = ("127.0.0.1", 8502)
BANNER = re.compile(r"\|\s*(https://[a-z0-9-]+\.trycloudflare\.com)\s*\|")


def ready(url):
    """Registration may precede DNS publication by several minutes."""
    health = url + "/health"
    try:
        with urllib.request.urlopen(health, timeout=5) as response:
            return (response.status == 204 and response.geturl() == health
                    and "noindex" in response.headers.get("X-Robots-Tag", ""))
    except OSError:
        return False


def monitor(proc, thread, state):
    log = state / "cloudflared.log"
    stop = state / "stop.request"
    link = state / "Link.txt"
    deadline = time.monotonic() + 90
    url = None
    next_check = 0
    while not stop.exists():
        if proc.poll() is not None or not thread.is_alive():
            raise SystemExit(f"Máy chủ hoặc tunnel đã dừng. Xem {log}")
        if not url:
            match = BANNER.search(log.read_text(encoding="utf8", errors="replace"))
            if match:
                url = match.group(1)
                print("Đang chờ DNS và kiểm tra HTTPS. Có thể mất vài phút.", flush=True)
            elif time.monotonic() > deadline:
                raise SystemExit(f"Chưa nhận được URL từ Cloudflare. Xem {log}")
        if url and time.monotonic() >= next_check:
            if ready(url):
                if stop.exists() or proc.poll() is not None:
                    return
                link.write_text(url + "\n", encoding="utf8")
                print(f"AgriLeaf đã sẵn sàng. Chia sẻ {url}", flush=True)
                next_check = float("inf")
            else:
                next_check = time.monotonic() + 15
        time.sleep(0.5)


def run(executable, state=STATE, address=ADDRESS):
    from waitress import create_server, wasyncore
    from web_demo import app

    app.config["HOSTED"] = True
    state.mkdir(parents=True, exist_ok=True)
    stop = state / "stop.request"
    link = state / "Link.txt"
    # Bind first. A second launch must not clear the active session's files.
    try:
        listener = socket.create_server(address)
    except OSError as exc:
        raise SystemExit(f"Không mở được cổng {address[1]}. Kiểm tra {link}. {exc}") from exc

    channels = {}
    server = create_server(app, map=channels, sockets=[listener], threads=4, connection_limit=40,
                           max_request_body_size=9 * 1024**2, channel_timeout=100)
    thread = threading.Thread(target=server.run, name="AgriLeaf-HTTP", daemon=True)
    command = [executable, "tunnel", "--no-autoupdate", "--http-host-header", "localhost",
               "--url", f"http://{address[0]}:{listener.getsockname()[1]}"]
    proc = None
    try:
        stop.unlink(missing_ok=True)
        link.unlink(missing_ok=True)
        thread.start()
        print("Giữ cửa sổ này mở khi demo. Nhấn Ctrl+C để dừng.", flush=True)
        with (state / "cloudflared.log").open("wb") as log:
            proc = subprocess.Popen(command, cwd=state, stdin=subprocess.DEVNULL,
                                    stdout=log, stderr=subprocess.STDOUT,
                                    creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            monitor(proc, thread, state)
    except KeyboardInterrupt:
        pass
    finally:
        if proc is not None and proc.poll() is None:
            proc.terminate()
            try:
                proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait()
        # Close sockets on the Waitress event loop, not while Windows is polling them.
        server.task_dispatcher.shutdown()
        if thread.is_alive():
            server.trigger.pull_trigger(lambda: wasyncore.close_all(channels))
            thread.join(timeout=5)
        else:
            wasyncore.close_all(channels)
        link.unlink(missing_ok=True)
        stop.unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stop", action="store_true", help="Dừng tunnel của repo này.")
    args = parser.parse_args()
    if args.stop:
        if STATE.is_dir():
            (STATE / "stop.request").touch()
        return
    executable = shutil.which("cloudflared")
    if not executable:
        raise SystemExit("Cần cài cloudflared và thêm vào PATH. Xem README.md.")
    os.environ["OPENBLAS_NUM_THREADS"] = "1"
    os.environ["OMP_NUM_THREADS"] = "1"
    run(executable)


if __name__ == "__main__":
    main()
