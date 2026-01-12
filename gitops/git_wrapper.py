# gitops/git_wrapper.py

import subprocess
import shlex
from typing import Optional, Tuple
from utils.exceptions import GitCommandError


class GitWrapper:
    """
    Wrapper class for executing Git commands safely.
    All Git operations in the bot must go through this module.

    Features:
    - Verbose logging with full STDOUT / STDERR
    - Proper propagation of GitCommandError (no loss of context)
    - Clear separation between Git failures and unexpected errors
    - Timeout handling
    """

    def __init__(self, timeout: int = 60, verbose: bool = True):
        """
        Initialize GitWrapper.

        :param timeout: Default timeout (seconds) for Git commands
        :param verbose: Print full command logs if True
        """
        self.default_timeout = timeout
        self.verbose = verbose

    def run(
        self,
        command: str,
        cwd: Optional[str] = None,
        timeout: Optional[int] = None
    ) -> Tuple[str, str]:
        """
        Execute a Git command and return (stdout, stderr).

        :param command: Git command string (e.g. "git pull origin main")
        :param cwd: Working directory for the command
        :param timeout: Optional timeout override
        :return: Tuple(stdout, stderr)
        :raises GitCommandError: On Git failure, timeout, or unexpected error
        """

        cmd_timeout = timeout or self.default_timeout
        cmd = shlex.split(command)

        # ===========================
        # VERBOSE HEADER
        # ===========================
        if self.verbose:
            print("\n\n==================[ GIT COMMAND ]==================")
            print(f"CMD : {command}")
            print(f"CWD : {cwd}")
            print("===================================================")

        try:
            process = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                cwd=cwd,
                text=True
            )

            stdout, stderr = process.communicate(timeout=cmd_timeout)

            # ===========================
            # VERBOSE OUTPUT
            # ===========================
            if self.verbose:
                print("\n----- STDOUT -----")
                print(stdout if stdout else "<empty>")
                print("----- STDERR -----")
                print(stderr if stderr else "<empty>")
                print(f"RETURN CODE : {process.returncode}")
                print("===================================================\n")

            # ===========================
            # GIT ERROR (EXPECTED)
            # ===========================
            if process.returncode != 0:
                raise GitCommandError(
                    f"Git command failed: {command}",
                    stdout=stdout,
                    stderr=stderr,
                )

            return stdout.strip(), stderr.strip()

        # ===========================
        # TIMEOUT ERROR
        # ===========================
        except subprocess.TimeoutExpired:
            process.kill()
            raise GitCommandError(
                f"Git command timed out: {command}",
                stdout="",
                stderr="TimeoutExpired",
            )

        # ===========================
        # RE-LAUNCH GIT ERRORS
        # ===========================
        except GitCommandError:
            # IMPORTANT: Do NOT wrap again.
            # This preserves original stdout/stderr.
            raise

        # ===========================
        # UNEXPECTED ERROR
        # ===========================
        except Exception as e:
            raise GitCommandError(
                f"Unexpected error running git command: {command}",
                stdout="",
                stderr=str(e),
            )
