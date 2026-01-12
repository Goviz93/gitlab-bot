# watchdog/watchdog.py

import time
import os
import requests
import subprocess
from datetime import datetime
from core.config_manager import ConfigManager
from notifications.slack_notifier import SlackNotifier


class Watchdog:

    def __init__(self):
        cfg = ConfigManager()
        cfg.load()
        raw = cfg.raw

        wd = raw.get("watchdog", {})

        self.interval = wd.get("interval_seconds", 30)
        self.webhook_url = wd.get(
            "webhook_url", "http://127.0.0.1:8080/health"
        )
        self.heartbeat_file = wd.get(
            "worker_heartbeat_file", "/opt/gitlab-bot/worker.heartbeat"
        )
        self.stale_seconds = wd.get("worker_stale_seconds", 60)

        slack_cfg = raw.get("notifications", {}).get("slack", {})
        self.slack = SlackNotifier(
            webhook_url=slack_cfg.get("webhook_url"),
            enabled=slack_cfg.get("enabled", False),
        )

        # Estado previo
        self.webhook_state = None
        self.worker_state = None

    # --------------------------------------------------
    # CHECKS
    # --------------------------------------------------
    def webhook_ok(self):
        try:
            r = requests.get(self.webhook_url, timeout=5)
            return r.status_code == 200
        except Exception:
            return False

    def worker_pid(self):
        return subprocess.call(
            ["pgrep", "-f", "worker.worker"],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        ) == 0

    def worker_heartbeat_ok(self):
        try:
            if not os.path.exists(self.heartbeat_file):
                return False
            with open(self.heartbeat_file) as f:
                ts = float(f.read().strip())
            return (time.time() - ts) < self.stale_seconds
        except Exception:
            return False

    # --------------------------------------------------
    # NOTIFY RECOVERY
    # --------------------------------------------------
    def notify_recovery(self, service: str, details: str):
        self.slack.send_success(
            repo="gitlab-bot",
            fork=service,
            branch="-",
            commit_hash="-",
            commit_msg=details,
            commit_time=datetime.utcnow().isoformat(),
            commit_author="watchdog",
        )

    # --------------------------------------------------
    # LOOP
    # --------------------------------------------------
    def run(self):
        print("[WATCHDOG] Running")

        while True:
            # ---------------- WEBHOOK ----------------
            wh_current = "UP" if self.webhook_ok() else "DOWN"

            if (
                self.webhook_state in ("DOWN", None)
                and wh_current == "UP"
            ):
                if self.webhook_state is not None:
                    self.notify_recovery(
                        "Webhook",
                        "El servicio webhook volvió a responder correctamente.",
                    )

            self.webhook_state = wh_current

            # ---------------- WORKER ----------------
            pid = self.worker_pid()
            hb = self.worker_heartbeat_ok()

            if not pid:
                worker_current = "DOWN"
            elif not hb:
                worker_current = "STALLED"
            else:
                worker_current = "RUNNING"

            if (
                self.worker_state in ("DOWN", "STALLED", None)
                and worker_current == "RUNNING"
            ):
                if self.worker_state is not None:
                    self.notify_recovery(
                        "Worker",
                        "El worker volvió a operar normalmente.",
                    )

            self.worker_state = worker_current

            time.sleep(self.interval)


if __name__ == "__main__":
    Watchdog().run()
