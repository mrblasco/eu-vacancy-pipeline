import json
import logging
import subprocess
import webbrowser
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

logger = logging.getLogger(__name__)

BASE = Path(__file__).resolve().parents[2]  # project root
EDITS_DIR = BASE / "data" / "cover_letter_edits"
VACANCIES_JSON = BASE / "vacancies.json"
DASHBOARD_HTML = BASE / "dashboard.html"


def _com_safe(com_number: str) -> str:
    return com_number.replace("/", "_")


def _load_and_generate() -> bytes:
    from vacancy_pipeline.reporters.html import generate

    if not VACANCIES_JSON.exists():
        return "<h1>vacancies.json not found &mdash; run <code>make pipeline</code> first.</h1>".encode()

    records = json.loads(VACANCIES_JSON.read_text(encoding="utf-8"))
    generate(records, DASHBOARD_HTML)
    return DASHBOARD_HTML.read_bytes()


def _read_body(handler) -> dict:
    length = int(handler.headers.get("Content-Length", 0))
    return json.loads(handler.rfile.read(length))


def _json_response(handler, status: int, payload: dict) -> None:
    body = json.dumps(payload).encode()
    handler.send_response(status)
    handler.send_header("Content-Type", "application/json")
    handler.send_header("Content-Length", len(body))
    handler.end_headers()
    handler.wfile.write(body)


def _file_response(handler, path: Path) -> None:
    if not path.exists():
        logger.warning("File not found: %s", path)
        handler.send_error(404, f"Not found: {path.name}")
        return
    try:
        data = path.read_bytes()
    except Exception as e:
        logger.error("Error reading %s: %s", path, e)
        handler.send_error(500, str(e))
        return
    suffix = path.suffix.lower()
    mime = {
        ".pdf": "application/pdf",
        ".html": "text/html",
        ".txt": "text/plain",
    }.get(suffix, "application/octet-stream")
    handler.send_response(200)
    handler.send_header("Content-Type", mime)
    handler.send_header("Content-Disposition", "inline")
    handler.send_header("Content-Length", len(data))
    handler.end_headers()
    handler.wfile.write(data)


class Handler(BaseHTTPRequestHandler):

    def log_message(self, fmt, *args):
        logger.info(fmt, *args)

    def do_GET(self):
        path = self.path.split("?")[0]

        if path == "/":
            try:
                html = _load_and_generate()
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", len(html))
                self.end_headers()
                self.wfile.write(html)
            except Exception as e:
                self.send_error(500, str(e))

        elif path.startswith("/notices/"):
            _file_response(self, BASE / "notices" / path[len("/notices/"):])

        elif path.startswith("/applications/"):
            _file_response(self, BASE / "applications" / path[len("/applications/"):])

        else:
            self.send_error(404)

    def do_POST(self):
        if self.path == "/api/save_edit":
            self._handle_save_edit()
        elif self.path == "/api/generate_pdf":
            self._handle_generate_pdf()
        elif self.path == "/api/mark_submitted":
            self._handle_mark_submitted()
        else:
            self.send_error(404)

    def _handle_save_edit(self):
        try:
            body = _read_body(self)
            com_number = body.get("com_number", "")
            text = body.get("text", "")
            if not com_number:
                _json_response(self, 400, {"error": "com_number required"})
                return

            safe = _com_safe(com_number)
            EDITS_DIR.mkdir(parents=True, exist_ok=True)

            edit_file = EDITS_DIR / f"{safe}.json"
            edit_file.write_text(
                json.dumps(
                    {"text": text, "edited_at": datetime.now(timezone.utc).isoformat()},
                    ensure_ascii=False,
                    indent=2,
                ),
                encoding="utf-8",
            )

            md_file = BASE / "output" / "cover_letters" / f"{safe}.md"
            if md_file.parent.exists():
                md_file.write_text(text, encoding="utf-8")

            _json_response(self, 200, {"status": "ok"})
        except Exception as e:
            _json_response(self, 500, {"error": str(e)})

    def _handle_generate_pdf(self):
        try:
            body = _read_body(self)
            com_number = body.get("com_number", "")
            if not com_number:
                _json_response(self, 400, {"error": "com_number required"})
                return

            safe = _com_safe(com_number)
            (BASE / "applications").mkdir(exist_ok=True)

            result = subprocess.run(
                ["make", f"applications/{safe}.pdf"],
                cwd=BASE,
                capture_output=True,
                text=True,
            )

            if result.returncode != 0:
                _json_response(self, 500, {"error": result.stderr or result.stdout})
                return

            _json_response(self, 200, {"status": "ok", "path": f"applications/{safe}.pdf"})
        except Exception as e:
            _json_response(self, 500, {"error": str(e)})

    def _handle_mark_submitted(self):
        try:
            body = _read_body(self)
            com_number = body.get("com_number", "")
            submitted = body.get("submitted", True)
            if not com_number:
                _json_response(self, 400, {"error": "com_number required"})
                return

            subs_path = BASE / "data" / "submissions.json"
            subs = {}
            if subs_path.exists():
                subs = json.loads(subs_path.read_text(encoding="utf-8"))

            safe = _com_safe(com_number)
            if submitted:
                subs[safe] = {"submitted_at": datetime.now(timezone.utc).isoformat()}
            else:
                subs.pop(safe, None)

            subs_path.write_text(
                json.dumps(subs, ensure_ascii=False, indent=2), encoding="utf-8"
            )
            _json_response(self, 200, {"status": "ok"})
        except Exception as e:
            _json_response(self, 500, {"error": str(e)})


def main():
    logging.basicConfig(level="INFO", format="%(asctime)s | %(levelname)s | %(message)s")
    EDITS_DIR.mkdir(parents=True, exist_ok=True)
    (BASE / "applications").mkdir(exist_ok=True)

    port = 8080
    server = HTTPServer(("localhost", port), Handler)
    logger.info("Dashboard server running at http://localhost:%d  (Ctrl-C to stop)", port)
    webbrowser.open(f"http://localhost:{port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        logger.info("Server stopped.")


if __name__ == "__main__":
    main()
