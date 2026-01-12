# gitops/repo_manager.py

import os
import time
import shutil
from typing import Optional

from gitops.git_wrapper import GitWrapper  # ajusta el import si usas paquete
from utils.exceptions import GitCommandError


class RepoManager:
    """
    High-level repository manager that uses GitWrapper for all Git operations.
    Responsible for cloning, updating and preparing repositories.
    """

    def __init__(self, git: GitWrapper, workspace_base: str) -> None:
        self.git = git
        self.workspace_base = workspace_base

    def _ensure_dir(self, path: str) -> None:
        """
        Ensure directory exists. If not, create it.
        """
        os.makedirs(path, exist_ok=True)

    def get_master_path(self, master_name: str) -> str:
        """
        Return the local path for the master repository.
        """
        path = os.path.join(self.workspace_base, "master", master_name)
        self._ensure_dir(os.path.dirname(path))
        return path

    def get_fork_path(self, fork_name: str) -> str:
        """
        Return the local path for the fork repository.
        """
        path = os.path.join(self.workspace_base, "forks", fork_name)
        self._ensure_dir(os.path.dirname(path))
        return path

    def clone_or_update_repo(
        self,
        url: str,
        branch: str,
        path: str,
        clean_if_error: bool = True,
    ) -> None:
        """
        Clone the repository if not present, or update it if it already exists.

        :param url: Git SSH URL of the repository.
        :param branch: Branch to checkout and update.
        :param path: Local path of the repository.
        :param clean_if_error: If true, delete the repo on serious error.
        """

        if not os.path.exists(path) or not os.listdir(path):
            # Fresh clone
            self._clone_repo(url, path, branch)
            return

        # Try to reuse existing repo
        try:
            self._reset_and_update(path, branch)
        except GitCommandError as exc:
            if clean_if_error:
                # Hard reset failed, remove and re-clone from scratch
                shutil.rmtree(path, ignore_errors=True)
                self._clone_repo(url, path, branch)
            else:
                raise exc

    def _clone_repo(self, url: str, path: str, branch: str) -> None:
        """
        Clone a repository and checkout the desired branch.
        """
        parent = os.path.dirname(path)
        self._ensure_dir(parent)

        #self.git.run(f"git clone -b {branch} {url} {path}", cwd=path)
        self.git.run(f"git clone -b {branch} {url}", cwd=parent)

        # Wait until the .git directory is fully ready (max 3 seconds)
        for _ in range(300):
            if os.path.exists(parent):
                break
            time.sleep(1)
        else:
            raise GitCommandError("Git clone completed but .git/HEAD was not ready.")

        # Pull latest
        self.git.run(f"git pull origin {branch}", cwd=path)

    def _reset_and_update(self, path: str, branch: str) -> None:
        """
        Clean existing repository and update it to the latest state.
        """
        # Clean local changes
        self.git.run("git reset --hard", cwd=path)
        self.git.run("git clean -fd", cwd=path)

        # Fetch and update branch
        self.git.run("git fetch origin", cwd=path)
        self.git.run(f"git checkout {branch}", cwd=path)
        self.git.run(f"git pull origin {branch}", cwd=path)


    def prepare_fork_repo(
        self,
        url: str,
        fork_name: str,
        branch: str,
    ) -> str:
        """
        Clone or update a fork and ensure it is ready for merge operations.

        :param url: SSH URL of the fork
        :param fork_name: Logical name of the fork (used as folder name)
        :param branch: Branch where the bot will operate
        :return: local path of the fork repo
        """
        path = self.get_fork_path(fork_name)
        print(f"Path 2: {path}")
        # Clone or update fork repository
        self.clone_or_update_repo(
            url=url,
            branch=branch,
            path=path,
            clean_if_error=True,
        )

        # Ensure the correct branch is checked out
        self.git.run(f"git checkout {branch}", cwd=path)

        return path


    def add_remote_if_missing(self, repo_path: str, remote_name: str, url: str) -> None:
        """
        Add a Git remote to the repository if it does not already exist.

        :param repo_path: Local repository path
        :param remote_name: Name of the remote (e.g. "master")
        :param url: SSH URL of the master repository
        """
        # List existing remotes
        stdout, _ = self.git.run("git remote", cwd=repo_path)
        remotes = stdout.splitlines()

        if remote_name not in remotes:
            self.git.run(f"git remote add {remote_name} {url}", cwd=repo_path)


    def fetch_remote(self, repo_path: str, remote_name: str) -> None:
        """
        Fetch updates from a specific remote.

        :param repo_path: Local repository path
        :param remote_name: Remote name (e.g., 'master')
        """
        self.git.run(f"git fetch {remote_name}", cwd=repo_path)


    def push_repo(self, path: str, branch: str) -> None:
        """
        Push the given branch to origin.
        """
        self.git.run(f"git push origin {branch}", cwd=path)