"""Publish the project with a fresh history (Spec 033).

``python -m tools.publish check`` scans the checked-in state (HEAD) for private
data; ``python -m tools.publish build TARGET`` creates a new, independent Git
repository with exactly one commit from it. The tool never pushes and never
adds a remote. Only the standard library and the ``git`` program are used.
"""
