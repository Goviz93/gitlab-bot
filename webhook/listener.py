from http.server import BaseHTTPRequestHandler, HTTPServer
import json
from datetime import datetime
import zoneinfo

from webhook.job_queue import JobQueue


MONTHS_ES = {
    1: "Ene", 2: "Feb", 3: "Mar", 4: "Abr", 5: "May", 6: "Jun",
    7: "Jul", 8: "Ago", 9: "Sep", 10: "Oct", 11: "Nov", 12: "Dic"
}


def format_timestamp_human(ts_iso: str) -> str:
    """
    '10 Dic 2025 – 08:42 PM (UTC-6)'
    """
    try:
        dt = datetime.fromisoformat(ts_iso)
        tz_mx = zoneinfo.ZoneInfo("America/Mexico_City")
        dt = dt.astimezone(tz_mx)

        return (
            f"{dt.day} {MONTHS_ES[dt.month]} {dt.year} – "
            f"{dt.strftime('%I:%M %p')} (UTC-6)"
        )
    except Exception:
        return ts_iso


class WebhookHandler(BaseHTTPRequestHandler):

    # ============================
    # HEALTHCHECK
    # ============================
    def do_GET(self):
        if self.path == "/health":
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(b'{"status":"ok"}')
        else:
            self.send_response(404)
            self.end_headers()

    # ============================
    # GITLAB WEBHOOK
    # ============================
    def do_POST(self):
        try:
            length = int(self.headers.get("Content-Length", 0))
            body = self.rfile.read(length).decode("utf-8")
            payload = json.loads(body)

            print("\n=== WEBHOOK RECIBIDO ===")
            print(json.dumps(payload, indent=2))

            if payload.get("event_name") != "push":
                print("[INFO] Evento ignorado (no es push).")
                return self.respond(200)

            commits = payload.get("commits", [])
            if not commits:
                print("[WARN] Push sin commits. Ignorado.")
                return self.respond(200)

            project = payload["project"]
            last_commit = commits[-1]

            ref = payload["ref"]
            branch = ref.split("/")[-1]

            job = {
                "repo_name": project["name"],
                "repo_path": project["path_with_namespace"],
                "repo_ssh": project["git_ssh_url"],
                "branch": branch,
                "commit_hash": last_commit.get("id"),
                "commit_message": last_commit.get("message", "").strip(),
                "commit_author": last_commit.get("author", {}).get("name", "Desconocido"),
                "commit_timestamp": format_timestamp_human(
                    last_commit.get("timestamp")
                ),
            }

            print("[INFO] Job preparado:", job)

            JobQueue.enqueue(job)
            print("[INFO] Job enviado a la cola.")

            self.respond(200)

        except Exception as e:
            print("[ERROR] Webhook:", e)
            self.respond(500)

    def respond(self, status: int):
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.end_headers()


def start_webhook_server():
    print("[INFO] Iniciando Webhook en puerto 8080...")
    HTTPServer(("", 8080), WebhookHandler).serve_forever()


if __name__ == "__main__":
    start_webhook_server()
