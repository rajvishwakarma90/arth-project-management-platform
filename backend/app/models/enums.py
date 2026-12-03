"""
Fixed lists of allowed values.

Using an Enum instead of free text means a task can NEVER have a status
like "done" or "finished" - only the three values below are possible.
Inheriting from `str` makes them behave like normal strings in JSON.
"""

from enum import Enum


class TaskStatus(str, Enum):
    TODO = "Todo"
    IN_PROGRESS = "In Progress"
    COMPLETED = "Completed"


class TaskPriority(str, Enum):
    LOW = "Low"
    MEDIUM = "Medium"
    HIGH = "High"


class DocumentType(str, Enum):
    SOP = "SOP"      # Standard Operating Procedure - HOW the work is done
    SOW = "SOW"      # Statement of Work - WHAT is delivered (scope, deadlines)
    OTHER = "Other"  # anything else: design files, specs, notes ...
