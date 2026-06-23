import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from d_note import NoteManager


ROOT_DIR = Path(__file__).resolve().parent.parent
HTML_FILE = Path(__file__).resolve().parent / "d_note.html"
DB_FILE = ROOT_DIR / "notes.db"


def note_to_dict(note):
    return {
        "id": note.id,
        "title": note.title,
        "content": note.content,
        "category": note.category,
        "pinned": note.pinned,
        "created_at": note.created_at,
        "updated_at": note.updated_at,
    }


class DNoteHandler(BaseHTTPRequestHandler):
    manager = NoteManager(str(DB_FILE))

    def do_GET(self):
        parsed = urlparse(self.path)
        if parsed.path in ("/", "/d_note.html"):
            self.send_html()
            return
        if parsed.path == "/api/notes":
            self.handle_list_notes(parsed.query)
            return
        if parsed.path == "/api/stats":
            self.handle_stats()
            return
        self.send_error(404, "Not Found")

    def do_POST(self):
        if self.path == "/api/notes":
            data = self.read_json()
            title = (data.get("title") or "").strip()
            content = (data.get("content") or "").strip()
            category = (data.get("category") or "").strip()
            if not title or not content:
                self.send_json({"message": "标题和内容不能为空。"}, status=400)
                return
            note = self.manager.add_note(title, content, category)
            self.send_json(note_to_dict(note), status=201)
            return
        self.send_error(404, "Not Found")

    def do_PUT(self):
        note_id = self.parse_note_id("/api/notes/")
        if note_id is None:
            self.send_error(404, "Not Found")
            return
        data = self.read_json()
        note = self.manager.update_note(
            note_id,
            (data.get("title") or "").strip(),
            (data.get("content") or "").strip(),
            (data.get("category") or "").strip(),
        )
        if note is None:
            self.send_json({"message": "未找到该便签。"}, status=404)
            return
        self.send_json(note_to_dict(note))

    def do_DELETE(self):
        note_id = self.parse_note_id("/api/notes/")
        if note_id is None:
            self.send_error(404, "Not Found")
            return
        if not self.manager.delete_note(note_id):
            self.send_json({"message": "未找到该便签。"}, status=404)
            return
        self.send_json({"ok": True})

    def do_PATCH(self):
        if not self.path.endswith("/pin"):
            self.send_error(404, "Not Found")
            return
        note_id = self.parse_note_id("/api/notes/", suffix="/pin")
        if note_id is None:
            self.send_error(404, "Not Found")
            return
        note = self.manager.toggle_pin(note_id)
        if note is None:
            self.send_json({"message": "未找到该便签。"}, status=404)
            return
        self.send_json(note_to_dict(note))

    def handle_list_notes(self, query):
        self.manager.load()
        params = parse_qs(query)
        keyword = (params.get("keyword", [""])[0] or "").strip()
        category = (params.get("category", [""])[0] or "").strip()
        if keyword:
            notes = self.manager.search(keyword)
        elif category:
            notes = self.manager.filter_by_category(category)
        else:
            notes = self.manager.list_notes()
        if keyword and category:
            notes = [note for note in notes if note.category == category]
        self.send_json([note_to_dict(note) for note in notes])

    def handle_stats(self):
        self.manager.load()
        notes = self.manager.notes
        categories = sorted({note.category for note in notes})
        pinned_count = sum(1 for note in notes if note.pinned)
        self.send_json(
            {
                "total": len(notes),
                "pinned": pinned_count,
                "categories": categories,
                "category_count": len(categories),
            }
        )

    def send_html(self):
        content = HTML_FILE.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(content)))
        self.end_headers()
        self.wfile.write(content)

    def send_json(self, payload, status=200):
        content = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(content)))
        self.end_headers()
        self.wfile.write(content)

    def read_json(self):
        length = int(self.headers.get("Content-Length", "0") or 0)
        if length == 0:
            return {}
        raw = self.rfile.read(length).decode("utf-8")
        return json.loads(raw or "{}")

    def parse_note_id(self, prefix, suffix=""):
        path = self.path
        if suffix and path.endswith(suffix):
            path = path[: -len(suffix)]
        if not path.startswith(prefix):
            return None
        raw_id = path[len(prefix) :]
        if not raw_id.isdigit():
            return None
        return int(raw_id)

    def log_message(self, format, *args):
        print("%s - %s" % (self.address_string(), format % args))


def run(host="127.0.0.1", port=8000):
    server = ThreadingHTTPServer((host, port), DNoteHandler)
    print(f"D-note 网页系统已启动：http://{host}:{port}")
    print(f"SQLite 数据库文件：{DB_FILE}")
    server.serve_forever()


if __name__ == "__main__":
    run()
