"""Errors of the publishing tool; their messages are shown to the user (German)."""


class UsageError(Exception):
    """A precondition is not met or the tool was called wrongly (exit code 2)."""


class GitError(UsageError):
    """A git command failed (exit code 2)."""
