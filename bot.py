# bot.py

import argparse
from typing import Any, Dict

from core.config_manager import ConfigManager
from gitops.bot_yaml_loader import BotYamlLoader
from gitops.repo_manager import RepoManager
from gitops.merge_engine import MergeEngine
from gitops.git_wrapper import GitWrapper


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="N70 GitLab Bot - Manual Runner")

    parser.add_argument(
        "--master-name",
        required=True,
        help="Logical name for the master repository (used as folder name).",
    )
    parser.add_argument(
        "--master-url",
        required=True,
        help="SSH URL of the master repository.",
    )
    parser.add_argument(
        "--master-branch",
        default="main",
        help="Branch of the master repository to use as source (default: main).",
    )

    return parser.parse_args()


def main() -> None:
    # 1) CLI arguments
    args = parse_args()

    # 2) Load global configuration
    config_mgr = ConfigManager()
    config_mgr.load()
    cfg = config_mgr.data

    print(f"[INFO] Workspace base: {cfg.workspace}")

    # 3) Core helpers
    git = GitWrapper(verbose=True, timeout=120)
    repo_mgr = RepoManager(git=git, workspace_base=cfg.workspace)
    bot_yaml_loader = BotYamlLoader()
    merge_engine = MergeEngine(git=git)

    # 4) Compute local path for master repo
    master_path = repo_mgr.get_master_path(args.master_name)
    print(f"[INFO] Master repo path: {master_path}")

    # 5) Clone/update master repo
    print(f"[INFO] Cloning/updating master repo: {args.master_url}")
    repo_mgr.clone_or_update_repo(
        url=args.master_url,
        branch=args.master_branch,
        path=master_path,
    )

    # 6) Load bot YAML
    print(f"[INFO] Loading .gitlab-bot.yml from master repo...")
    bot_yaml: Dict[str, Any] = bot_yaml_loader.load_from_repo(master_path)

    if not bot_yaml.get("enabled", False):
        print("[INFO] Bot is disabled for this master repo (enabled=false).")
        return

    repo_cfg = bot_yaml.get("repo", {})
    forks_cfg = bot_yaml.get("forks", [])

    print(f"[INFO] Master repo URL from YAML: {repo_cfg.get('url')}")
    print(f"[INFO] Number of forks defined: {len(forks_cfg)}")

    # Defaults
    defaults = bot_yaml.get("defaults", {})
    default_strategy = defaults.get("merge_strategy", "theirs")
    default_ignore_files = defaults.get("ignore_files", [])

    print("[INFO] Processing forks...")

    # ---- MAIN MERGE LOOP ----
    for fork in forks_cfg:
        fname = fork.get("name")
        furl = fork.get("url")
        fbranch = fork.get("branch", "main")
        fenabled = fork.get("enabled", True)

        if not fenabled:
            print(f"[INFO] Fork '{fname}' is disabled. Skipping.")
            continue

        print(f"[INFO] Working on fork: {fname}")

        # Per-fork overrides
        fork_strategy = fork.get("merge_strategy", default_strategy)
        fork_ignore_files = fork.get("ignore_files", default_ignore_files)

        print(f"       Strategy      : {fork_strategy}")
        print(f"       Ignore files  : {fork_ignore_files}")

        # 1) Clone/update fork
        fork_path = repo_mgr.prepare_fork_repo(
            url=furl,
            fork_name=fname,
            branch=fbranch,
        )

        print(f"[INFO] Fork repo ready at: {fork_path}")

        # 2) Ensure remote to master exists
        repo_mgr.add_remote_if_missing(
            repo_path=fork_path,
            remote_name="master",
            url=args.master_url,
        )

        print("[INFO] Added remote 'master' to fork repo.")

        # 3) Fetch master updates
        repo_mgr.fetch_remote(
            repo_path=fork_path,
            remote_name="master",
        )

        print("[INFO] Remote 'master' fetched for fork.")

        # 4) Perform merge
        print("[INFO] Running merge from master into fork...")
        merge_result = merge_engine.merge_master_into_fork(
            fork_path=fork_path,
            fork_branch=fbranch,
            master_remote="master",
            master_branch=args.master_branch,
            merge_strategy=fork_strategy,
            ignore_files=fork_ignore_files,
        )

        print(f"[INFO] Merge result for fork '{fname}':")
        print(f"       success              : {merge_result['success']}")
        print(f"       had_conflicts        : {merge_result['had_conflicts']}")
        print(f"       resolved_conflicts   : {merge_result['resolved_conflicts']}")
        print(f"       unresolved_conflicts : {merge_result['unresolved_conflicts']}")
        print(f"       message              : {merge_result['message']}")

        if not merge_result["success"]:
            print(f"[WARN] Merge failed for fork '{fname}'. Skipping push.")
            continue

        # 5) Push changes
        print(f"[INFO] Pushing changes to origin/{fbranch}...")
        repo_mgr.push_repo(path=fork_path, branch=fbranch)
        print("[INFO] Push completed.")

    print("[INFO] All forks processed.")


if __name__ == "__main__":
    main()
