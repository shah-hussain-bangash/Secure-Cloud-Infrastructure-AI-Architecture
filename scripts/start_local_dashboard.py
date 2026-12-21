"""Start the pinned local dashboard without changing configuration or installing packages."""
from pathlib import Path
import argparse
import errno
import os
import socket
import sys
from threading import Event, Thread
import webbrowser

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from scripts.environment_check import audit_environment


def parse_args(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8927, help="Preferred loopback port; 0 asks Windows to choose.")
    parser.add_argument("--open-browser", action="store_true", help="Open the browser after server startup.")
    parser.add_argument("--check", action="store_true", help="Check configuration/runtime without binding or opening a database.")
    args = parser.parse_args(argv)
    if not 0 <= args.port <= 65535:
        parser.error("--port must be between 0 and 65535")
    return args


def disconnected_configuration(environ):
    return not environ.get("SECURECLOUD_DATABASE_URL", "").strip() and environ.get(
        "SECURECLOUD_ALLOW_EXTERNAL_CONNECTIONS", "").lower() != "true"


def reserve_socket(port):
    """Reserve only loopback; keep the same socket through Uvicorn startup."""
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        if hasattr(socket, "SO_EXCLUSIVEADDRUSE"):
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        try:
            sock.bind(("127.0.0.1", port))
        except OSError as error:
            if not port or error.errno not in (errno.EACCES, errno.EADDRINUSE, 10013, 10048):
                raise
            sock.bind(("127.0.0.1", 0))
        return sock
    except BaseException:
        sock.close()
        raise


def application():
    # Retain configured authentication/workspace behavior and the existing SQLite path.
    from securecloud.app import create_app
    return create_app(db_path=ROOT / ".local" / "demo.sqlite3", allow_external_connections=False)


def announce(server, finished, url, open_browser):
    while not finished.is_set():
        if server.started:
            print("Dashboard ready: " + url, flush=True)
            if open_browser:
                try:
                    if not webbrowser.open(url):
                        print("Open the address above in your browser.", flush=True)
                except Exception:
                    print("The browser could not open. Use the address above.", flush=True)
            return
        finished.wait(0.05)


def main(argv=None):
    args = parse_args(argv)
    if not disconnected_configuration(os.environ):
        print("Startup stopped: external database configuration or connection opt-in is set.")
        print("This launcher leaves configuration unchanged. Use your approved configuration workflow.")
        return 2
    try:
        environment = audit_environment()
    except (OSError, ValueError):
        print("Could not check the reference environment. See docs/83-Free-Local-Validation-and-Environment-Audit.md.")
        return 2
    if not environment["reference_environment_matches"]:
        print("The pinned Python 3.12 environment and direct requirements are required.")
        print("See docs/83-Free-Local-Validation-and-Environment-Audit.md. Nothing was installed.")
        return 2
    if args.check:
        print("Local startup checks passed. No server or database was opened.")
        return 0
    try:
        import uvicorn
        sock = reserve_socket(args.port)
    except (ImportError, OSError):
        print("Could not reserve a loopback port or load the server. Nothing was installed.")
        return 2
    port = sock.getsockname()[1]
    url = f"http://127.0.0.1:{port}/#development-roadmap"
    if args.port and port != args.port:
        print(f"Preferred port {args.port} is unavailable; using loopback port {port}.", flush=True)
    finished = Event()
    thread = None
    try:
        server = uvicorn.Server(uvicorn.Config(application, factory=True, host="127.0.0.1",
                                               port=port, log_level="warning", access_log=False))
        thread = Thread(target=announce, args=(server, finished, url, args.open_browser), daemon=True)
        thread.start()
        print("Starting SecureCloud locally. Keep this window open; press Ctrl+C to stop.", flush=True)
        server.run(sockets=[sock])
        return 0 if server.started else 2
    finally:
        finished.set()
        if thread:
            thread.join(timeout=1)
        sock.close()


if __name__ == "__main__":
    raise SystemExit(main())
