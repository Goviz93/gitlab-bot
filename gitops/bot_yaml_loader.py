# gitops/bot_yaml_loader.py

import os
from typing import Any, Dict

import yaml


class BotYamlLoader:
    """
    Loads and validates the .gitlab-bot.yml file from a master repository.
    """

    def __init__(self, filename: str = ".gitlab-bot.yml") -> None:
        self.filename = filename

    def load_from_repo(self, repo_path: str) -> Dict[str, Any]:
        """
        Load .gitlab-bot.yml from the given master repository path.

        :param repo_path: Path to the local master repository.
        :return: Parsed YAML as dictionary.
        :raises FileNotFoundError: If the file does not exist.
        :raises ValueError: If required fields are missing.
        """
        config_path = os.path.join(repo_path, self.filename)

        if not os.path.exists(config_path):
            raise FileNotFoundError(f"{self.filename} not found in {repo_path}")

        with open(config_path, "r", encoding="utf-8") as f:
            data: Dict[str, Any] = yaml.safe_load(f) or {}

        # Basic validation for the current flow
        if "enabled" not in data:
            raise ValueError(f"{self.filename} is missing 'enabled' field")

        if "repo" not in data or "url" not in data["repo"]:
            raise ValueError(f"{self.filename} is missing repo.url field")

        if "forks" not in data or not isinstance(data["forks"], list):
            raise ValueError(f"{self.filename} must define a 'forks' list")

        return data
