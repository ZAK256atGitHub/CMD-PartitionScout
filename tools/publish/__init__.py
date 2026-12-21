"""Publish the project (Specs 033 and 034).

``python -m tools.publish check`` scans the checked-in state (HEAD) for private
data; ``build TARGET`` creates a new, independent Git repository with exactly
one commit from it and never pushes. In the clone of the public repository,
``an_GitHub_senden MESSAGE`` puts the state of ``develop`` as one commit on
``master`` and pushes ``master`` only; ``schutz_einrichten`` installs the
pre-push guard. Only the standard library and the ``git`` program are used.
"""
