# utils/exceptions.py

class GitCommandError(Exception):
    """
    Raised when a Git command fails.
    Stores stdout and stderr for debugging.
    """
    def __init__(self, message, stdout="", stderr=""):
        super().__init__(message)
        self.stdout = stdout
        self.stderr = stderr
