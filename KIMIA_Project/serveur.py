#!/usr/bin/env python3
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from pathlib import Path
from urllib.parse import urlparse
import json, threading, socket

ROOT = Path(__file__).resolve().parent
DATA_FILE = ROOT / "alerts.json"
LOCK = threading.Lock()

def read_alerts():
    try:
        return json.loads(DATA_FILE.read_text(encoding="utf-8"))
    except (FileNotFoundError, json.JSONDecodeError):
        return []

def write_alerts(items):
    DATA_FILE.write_text(json.dumps(items, ensure_ascii=False, indent=2), encoding="utf-8")

class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(ROOT), **kwargs)

    def send_json(self, payload, status=200):
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if urlparse(self.path).path == "/api/alerts":
            with LOCK:
                return self.send_json(read_alerts())
        if urlparse(self.path).path == "/":
            self.path = "/index.html"
        return super().do_GET()

    def do_POST(self):
        if urlparse(self.path).path != "/api/alerts":
            return self.send_json({"error": "Not found"}, 404)
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if length > 100000:
                return self.send_json({"error": "Payload too large"}, 413)
            item = json.loads(self.rfile.read(length).decode("utf-8"))
            if not isinstance(item, dict) or not item.get("id") or not item.get("type"):
                return self.send_json({"error": "Invalid alert"}, 400)
            item.setdefault("status", "En attente")
            with LOCK:
                items = read_alerts()
                items.insert(0, item)
                write_alerts(items[:500])
            return self.send_json({"ok": True, "alert": item}, 201)
        except Exception as exc:
            return self.send_json({"error": str(exc)}, 400)

    def do_PATCH(self):
        path = urlparse(self.path).path
        if not path.startswith("/api/alerts/"):
            return self.send_json({"error": "Not found"}, 404)
        alert_id = path.rsplit("/", 1)[-1]
        try:
            length = int(self.headers.get("Content-Length", "0"))
            data = json.loads(self.rfile.read(length).decode("utf-8"))
            status = data.get("status")
            if status not in ("En attente", "Prise en charge", "Clôturée"):
                return self.send_json({"error": "Invalid status"}, 400)
            with LOCK:
                items = read_alerts()
                found = False
                for item in items:
                    if item.get("id") == alert_id:
                        item["status"] = status
                        found = True
                        break
                if not found:
                    return self.send_json({"error": "Alert not found"}, 404)
                write_alerts(items)
            return self.send_json({"ok": True})
        except Exception as exc:
            return self.send_json({"error": str(exc)}, 400)

    def log_message(self, fmt, *args):
        print("[KIMIA]", fmt % args)

def get_lan_ip():
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        sock.connect(("8.8.8.8", 80))
        return sock.getsockname()[0]
    except OSError:
        return "ADRESSE_IP_DU_PC"
    finally:
        sock.close()

if __name__ == "__main__":
    ip = get_lan_ip()
    print("\\n==========================================")
    print(" KIMIA - SERVEUR DE DEMONSTRATION")
    print(" Sur le PC : http://localhost:8000")
    print(f" Sur le téléphone : http://{ip}:8000")
    print(" PC et téléphone doivent être sur le même Wi-Fi.")
    print(" Arrêter le serveur : Ctrl + C")
    print("==========================================\\n")
    ThreadingHTTPServer(("0.0.0.0", 8000), Handler).serve_forever()
