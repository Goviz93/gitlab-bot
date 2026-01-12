import json
import requests


class SlackNotifier:

    def __init__(self, webhook_url: str, enabled: bool = True):
        self.webhook_url = webhook_url
        self.enabled = enabled

    # ============================================================
    # MÉTODO BASE PARA ENVIAR PAYLOAD
    # ============================================================
    def _send_payload(self, payload: dict):
        if not self.enabled:
            print("[SLACK] Notificaciones deshabilitadas.")
            return

        if not self.webhook_url:
            print("[SLACK] Webhook URL no configurado.")
            return

        try:
            resp = requests.post(
                self.webhook_url,
                data=json.dumps(payload),
                headers={"Content-Type": "application/json"}
            )

            if resp.status_code != 200:
                print(f"[SLACK] ERROR Slack API: {resp.status_code} {resp.text}")

        except Exception as e:
            print(f"[SLACK] Excepción enviando mensaje: {e}")

    # ============================================================
    # 1. MENSAJE DE MERGE EXITOSO (VERDE)
    # ============================================================
    def send_success(self, repo, fork, branch, commit_hash, commit_msg, commit_time, commit_author):

        payload = {
            "attachments": [
                {
                    "color": "#36a64f",
                    "blocks": [
                        {
                            "type": "header",
                            "text": {"type": "plain_text", "text": "✔️ Merge exitoso"}
                        },
                        {
                            "type": "section",
                            "fields": [
                                {"type": "mrkdwn", "text": f"*Repo:* `{repo}`"},
                                {"type": "mrkdwn", "text": f"*Fork:* `{fork}`"},
                                {"type": "mrkdwn", "text": f"*Branch:* `{branch}`"},
                                {"type": "mrkdwn", "text": f"*Commit:* `{commit_hash}`"},
                            ]
                        },
                        {
                            "type": "section",
                            "text": {
                                "type": "mrkdwn",
                                "text": f"*Mensaje:* {commit_msg}"
                            }
                        },
                        {
                            "type": "section",
                            "fields": [
                                {"type": "mrkdwn", "text": f"*Autor:* {commit_author}"},
                                {"type": "mrkdwn", "text": f"*Fecha:* {commit_time}"},
                            ]
                        }
                    ]
                }
            ]
        }

        self._send_payload(payload)

    # ============================================================
    # 2. MENSAJE DE CONFLICTO (AMARILLO)
    # ============================================================
    def send_conflict(self, repo, fork, branch, commit_hash, commit_msg, commit_time, commit_author, conflicts):

        conflict_list = "\n".join([f"• `{c}`" for c in conflicts])

        payload = {
            "attachments": [
                {
                    "color": "#ffcc00",
                    "blocks": [
                        {
                            "type": "header",
                            "text": {"type": "plain_text", "text": "⚠️ Conflictos detectados"}
                        },
                        {
                            "type": "section",
                            "fields": [
                                {"type": "mrkdwn", "text": f"*Repo:* `{repo}`"},
                                {"type": "mrkdwn", "text": f"*Fork:* `{fork}`"},
                                {"type": "mrkdwn", "text": f"*Branch:* `{branch}`"},
                                {"type": "mrkdwn", "text": f"*Commit:* `{commit_hash}`"},
                            ]
                        },
                        {
                            "type": "section",
                            "text": {"type": "mrkdwn", "text": f"*Mensaje:* {commit_msg}"}
                        },
                        {
                            "type": "section",
                            "fields": [
                                {"type": "mrkdwn", "text": f"*Autor:* {commit_author}"},
                                {"type": "mrkdwn", "text": f"*Fecha:* {commit_time}"},
                            ]
                        },
                        {
                            "type": "section",
                            "text": {"type": "mrkdwn", "text": f"*Archivos en conflicto:*\n{conflict_list}"}
                        }
                    ]
                }
            ]
        }

        self._send_payload(payload)

    # ============================================================
    # 3. MENSAJE DE ERROR (ROJO)
    # ============================================================
    def send_error(self, title, description, repo, branch, commit_hash, commit_msg, commit_time, commit_author):

        payload = {
            "attachments": [
                {
                    "color": "#ff0000",
                    "blocks": [
                        {
                            "type": "header",
                            "text": {"type": "plain_text", "text": f"❌ {title}"}
                        },
                        {
                            "type": "section",
                            "fields": [
                                {"type": "mrkdwn", "text": f"*Repo:* `{repo}`"},
                                {"type": "mrkdwn", "text": f"*Branch:* `{branch}`"},
                                {"type": "mrkdwn", "text": f"*Commit:* `{commit_hash}`"},
                            ]
                        },
                        {
                            "type": "section",
                            "text": {"type": "mrkdwn", "text": f"*Mensaje:* {commit_msg}"}
                        },
                        {
                            "type": "section",
                            "fields": [
                                {"type": "mrkdwn", "text": f"*Autor:* {commit_author}"},
                                {"type": "mrkdwn", "text": f"*Fecha:* {commit_time}"},
                            ]
                        },
                        {
                            "type": "section",
                            "text": {"type": "mrkdwn", "text": description}
                        }
                    ]
                }
            ]
        }

        self._send_payload(payload)
