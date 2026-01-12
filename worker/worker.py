# worker/worker.py

from webhook.job_queue import JobQueue
from core.config_manager import ConfigManager
from gitops.bot_yaml_loader import BotYamlLoader
from gitops.repo_manager import RepoManager
from gitops.merge_engine import MergeEngine
from gitops.git_wrapper import GitWrapper
from notifications.slack_notifier import SlackNotifier
import time
import traceback
import os

HEARTBEAT_FILE = "/opt/gitlab-bot/worker.heartbeat"


def write_heartbeat():
    try:
        with open(HEARTBEAT_FILE, "w") as f:
            f.write(str(time.time()))
    except Exception:
        pass


def worker_loop():
    print("[INFO] Worker iniciado...")

    config_mgr = ConfigManager()
    config_mgr.load()

    cfg = config_mgr.data
    raw = config_mgr.raw

    slack_cfg = raw.get("notifications", {}).get("slack", {})
    slack = SlackNotifier(
        webhook_url=slack_cfg.get("webhook_url"),
        enabled=slack_cfg.get("enabled", False)
    )

    git = GitWrapper(verbose=True, timeout=120)
    repo_mgr = RepoManager(git=git, workspace_base=cfg.workspace)
    merge_engine = MergeEngine(git=git)
    yaml_loader = BotYamlLoader()

    while True:
        write_heartbeat()

        job = JobQueue.dequeue()

        if not job:
            time.sleep(1)
            continue

        print(f"[INFO] Procesando job: {job}")

        repo_name     = job["repo_name"]
        repo_ssh      = job["repo_ssh"]
        branch        = job["branch"]
        commit_hash   = job.get("commit_hash")
        commit_msg    = job.get("commit_message")
        commit_time   = job.get("commit_timestamp")
        commit_author = job.get("commit_author")

        try:
            master_path = repo_mgr.get_master_path(repo_name)

            repo_mgr.clone_or_update_repo(
                url=repo_ssh,
                branch=branch,
                path=master_path,
            )

            bot_yaml = yaml_loader.load_from_repo(master_path)

            forks_cfg = bot_yaml.get("forks", [])
            defaults  = bot_yaml.get("defaults", {})

            repo_cfg = bot_yaml.get("repo", {})
            allowed_branch = repo_cfg.get("branch", "main")

            default_strategy = defaults.get("merge_strategy", "theirs")
            default_ignore   = defaults.get("ignore_files", [])

            if branch != allowed_branch:
                print(
                    f"[INFO] Branch '{branch}' ignorado. "
                    f"Solo se procesa '{allowed_branch}'."
                )
                continue  # IGNORA el job completo

            for fork in forks_cfg:
                fname    = fork.get("name")
                furl     = fork.get("url")
                fbranch  = fork.get("branch", "main")
                fenabled = fork.get("enabled", True)

                if not fenabled:
                    continue

                try:
                    fork_strategy = fork.get("merge_strategy", default_strategy)
                    fork_ignore   = fork.get("ignore_files", default_ignore)

                    fork_path = repo_mgr.prepare_fork_repo(
                        url=furl,
                        fork_name=fname,
                        branch=fbranch,
                    )

                    repo_mgr.add_remote_if_missing(
                        repo_path=fork_path,
                        remote_name="master",
                        url=repo_ssh,
                    )

                    repo_mgr.fetch_remote(fork_path, "master")

                    result = merge_engine.merge_master_into_fork(
                        fork_path=fork_path,
                        fork_branch=fbranch,
                        master_remote="master",
                        master_branch=branch,
                        merge_strategy=fork_strategy,
                        ignore_files=fork_ignore,
                    )

                    if result["success"]:
                        repo_mgr.push_repo(fork_path, fbranch)
                        slack.send_success(
                            repo=repo_name,
                            fork=fname,
                            branch=branch,
                            commit_hash=commit_hash,
                            commit_msg=commit_msg,
                            commit_time=commit_time,
                            commit_author=commit_author,
                        )
                    else:
                        slack.send_conflict(
                            repo=repo_name,
                            fork=fname,
                            branch=branch,
                            commit_hash=commit_hash,
                            commit_msg=commit_msg,
                            commit_time=commit_time,
                            commit_author=commit_author,
                            conflicts=result["unresolved_conflicts"],
                        )

                except Exception:
                    slack.send_error(
                        title=f"Error en fork {fname}",
                        description=f"```\n{traceback.format_exc()}\n```",
                        repo=repo_name,
                        branch=branch,
                        commit_hash=commit_hash,
                        commit_msg=commit_msg,
                        commit_time=commit_time,
                        commit_author=commit_author,
                    )

        except Exception:
            slack.send_error(
                title=f"Error procesando repo {repo_name}",
                description=f"```\n{traceback.format_exc()}\n```",
                repo=repo_name,
                branch=branch,
                commit_hash=commit_hash,
                commit_msg=commit_msg,
                commit_time=commit_time,
                commit_author=commit_author,
            )


if __name__ == "__main__":
    worker_loop()
