import os
from dataclasses import dataclass, field
from typing import Any, Dict
import yaml


@dataclass
class BotConfig:
    workspace: str
    cache: str
    ssh_key_path: str

    notifications: Dict[str, Any] = field(default_factory=dict)
    workers: Dict[str, Any] = field(default_factory=dict)
    logging: Dict[str, Any] = field(default_factory=dict)
    cleanup: Dict[str, Any] = field(default_factory=dict)
    bot: Dict[str, Any] = field(default_factory=dict)


class ConfigManager:

    def __init__(self, config_path: str = "config/config.yml") -> None:
        self.config_path = config_path
        self._config_raw: Dict[str, Any] = {}
        self._config: BotConfig | None = None

    def load(self) -> None:
        if not os.path.exists(self.config_path):
            raise FileNotFoundError(f"Config file not found: {self.config_path}")

        with open(self.config_path, "r", encoding="utf-8") as f:
            self._config_raw = yaml.safe_load(f) or {}

        paths_cfg = self._config_raw.get("paths", {})
        ssh_cfg = self._config_raw.get("ssh", {})

        workspace = paths_cfg.get("workspace", "./workspace")
        cache = paths_cfg.get("cache", "./cache")
        ssh_key_path = ssh_cfg.get("key_path", "~/.ssh/id_rsa")

        self._config = BotConfig(
            workspace=workspace,
            cache=cache,
            ssh_key_path=os.path.expanduser(ssh_key_path),

            notifications=self._config_raw.get("notifications", {}),
            workers=self._config_raw.get("workers", {}),
            logging=self._config_raw.get("logging", {}),
            cleanup=self._config_raw.get("cleanup", {}),
            bot=self._config_raw.get("bot", {}),
        )

    @property
    def raw(self) -> Dict[str, Any]:
        return self._config_raw

    @property
    def data(self) -> BotConfig:
        if self._config is None:
            raise RuntimeError("Config not loaded. Call load() first.")
        return self._config
