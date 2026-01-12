# gitops/merge_engine.py

from typing import List, Dict, Any

from gitops.git_wrapper import GitWrapper
from utils.exceptions import GitCommandError


class MergeEngine:
    """
    Encapsulates merge logic between master and fork repositories.

    Responsibilities:
    - Merge master branch into fork branch
    - Apply merge strategy (theirs / ours)
    - Handle conflicts using ignore_files
    - Abort merge on unresolved conflicts
    - Return a structured result for logging/notifications
    """

    def __init__(self, git: GitWrapper) -> None:
        self.git = git

    def merge_master_into_fork(
        self,
        fork_path: str,
        fork_branch: str,
        master_remote: str,
        master_branch: str,
        merge_strategy: str,
        ignore_files: List[str] | None = None,
    ) -> Dict[str, Any]:
        """
        Merge master_remote/master_branch into fork_branch.

        :param fork_path: Local path to the fork repository
        :param fork_branch: Branch in the fork to update
        :param master_remote: Remote name pointing to the master repo (e.g. "master")
        :param master_branch: Branch name in the master repo (e.g. "main")
        :param merge_strategy: "theirs" or "ours"
        :param ignore_files: List of files to auto-resolve in conflicts (keep fork version)
        :return: dict with merge information and conflict details
        """
        ignore_files = ignore_files or []

        result: Dict[str, Any] = {
            "success": False,
            "had_conflicts": False,
            "resolved_conflicts": [],
            "unresolved_conflicts": [],
            "message": "",
        }

        # Ensure we are on the fork branch
        self.git.run(f"git checkout {fork_branch}", cwd=fork_path)

        merge_target = f"{master_remote}/{master_branch}"

        # Build merge command with strategy if provided
        merge_cmd = f"git merge {merge_target}"
        if merge_strategy in ("theirs", "ours"):
            # -X theirs / -X ours affects how conflicts are resolved at hunk level
            merge_cmd = f"git merge -X {merge_strategy} {merge_target}"

        try:
            # Try straightforward merge
            self.git.run(merge_cmd, cwd=fork_path)
            result["success"] = True
            result["message"] = "Merge completed without conflicts."
            return result

        except GitCommandError as e:
            stderr_lower = (e.stderr or "").lower()

            # If it's not a conflict-related error, re-raise
            if "conflict" not in stderr_lower and "merge" not in stderr_lower:
                raise

            # Conflict case: try to auto-resolve ignore_files
            result["had_conflicts"] = True

            # Get list of conflicted files
            conflicts_stdout, _ = self.git.run(
                "git diff --name-only --diff-filter=U",
                cwd=fork_path,
            )
            conflict_files = [
                line.strip() for line in conflicts_stdout.splitlines() if line.strip()
            ]

            ignored_conflicts: List[str] = []
            unresolved_conflicts: List[str] = []

            for path in conflict_files:
                if path in ignore_files:
                    # Keep fork version (ours) and mark as resolved
                    self.git.run(f"git checkout --ours {path}", cwd=fork_path)
                    self.git.run(f"git add {path}", cwd=fork_path)
                    ignored_conflicts.append(path)
                else:
                    unresolved_conflicts.append(path)

            if unresolved_conflicts:
                # Abort merge because there are conflicts we cannot auto-resolve
                self.git.run("git merge --abort", cwd=fork_path)

                result["success"] = False
                result["unresolved_conflicts"] = unresolved_conflicts
                result["resolved_conflicts"] = ignored_conflicts
                result["message"] = (
                    "Merge aborted due to unresolved conflicts in non-ignored files."
                )
                return result

            # If we reached this point, all conflicts were resolved by ignore_files
            # Try to finalize the merge with a commit
            try:
                self.git.run(
                    'git commit -m "gitlab-bot: merge from master"',
                    cwd=fork_path,
                )
            except GitCommandError:
                # If there is nothing to commit (rare case), we still consider it success
                pass

            result["success"] = True
            result["resolved_conflicts"] = ignored_conflicts
            result["unresolved_conflicts"] = []
            result["message"] = (
                "Merge completed. All conflicts were resolved using ignore_files."
            )
            return result
