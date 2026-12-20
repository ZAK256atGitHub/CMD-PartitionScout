"""Qt-free analysis log of one opening attempt (Spec 017).

The log is built afterwards from the same result objects that fill the
views (research R1): it reads no file and cannot differ from the display.
Every entry is a plain German sentence; offsets and raw bytes live in
``values`` (contracts/analysis-log.md).

Spec 031 split the former module into one module per group of steps
(specs/031-grosse-funktionen-aufteilen/contracts/analysis-log-package.md):

- ``model``: severities, jump targets, data classes
- ``glossary``: glossary and explanations
- ``drafts``: drafts, numbering, formatting helpers
- ``steps_open``: steps 1-4 (project_file.py, dhd_analysis.py)
- ``steps_config``: steps 5-6 (dev_block.py)
- ``steps_partitions``: step 7 (partition_table.py, placements of disk_set.py)
- ``steps_layout``: steps 8-10 (disk_set.py)
- ``build``: whole log in the order of analyse_disk_set
- ``export``: plain text and Markdown

The public names stay importable from ``cmd_partitionscout.analysis_log``.
"""

from cmd_partitionscout.analysis_log.build import build_failed_open_log, build_open_log
from cmd_partitionscout.analysis_log.export import SEVERITY_MARKS, TIME_FORMAT, log_to_markdown, log_to_text
from cmd_partitionscout.analysis_log.glossary import GLOSSARY
from cmd_partitionscout.analysis_log.model import (
    ERROR,
    HINT,
    INFO,
    MAX_LUN,
    MAX_SCSI_ID,
    SEVERITY_TEXTS,
    SIGNATURE_SEARCH_LIMIT,
    TARGET_DELETED,
    TARGET_DISK,
    TARGET_FIELD,
    TARGET_PARTITION,
    TARGET_SLOT,
    AnalysisLog,
    LogEntry,
    LogStep,
    LogTarget,
    max_severity,
)

__all__ = [
    "ERROR",
    "GLOSSARY",
    "HINT",
    "INFO",
    "MAX_LUN",
    "MAX_SCSI_ID",
    "SEVERITY_MARKS",
    "SEVERITY_TEXTS",
    "SIGNATURE_SEARCH_LIMIT",
    "TARGET_DELETED",
    "TARGET_DISK",
    "TARGET_FIELD",
    "TARGET_PARTITION",
    "TARGET_SLOT",
    "TIME_FORMAT",
    "AnalysisLog",
    "LogEntry",
    "LogStep",
    "LogTarget",
    "build_failed_open_log",
    "build_open_log",
    "log_to_markdown",
    "log_to_text",
    "max_severity",
]
