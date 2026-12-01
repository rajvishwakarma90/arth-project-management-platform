"""
Every action a user can try to perform, written down in ONE list.

WHY AN ENUM?
------------
Instead of typing strings like "project:delete" all over the code (and
making typos), we use Action.PROJECT_DELETE. If you mistype it, Python
fails immediately instead of silently allowing / denying something.

Naming style:  "<resource>:<verb>"
"""

from enum import Enum


class Action(str, Enum):
    # ---- Project actions (resource = a Project) ----
    PROJECT_VIEW = "project:view"                      # see project, its members, its tasks
    PROJECT_UPDATE = "project:update"                  # edit name / description
    PROJECT_DELETE = "project:delete"                  # delete the whole project
    PROJECT_MANAGE_MEMBERS = "project:manage_members"  # add / remove members

    # ---- Task actions ----
    TASK_CREATE = "task:create"      # resource = the Project the task goes into
    TASK_VIEW = "task:view"          # resource = a Task
    TASK_UPDATE = "task:update"      # resource = a Task
    TASK_DELETE = "task:delete"      # resource = a Task
    TASK_COMPLETE = "task:complete"  # resource = a Task (moving status to "Completed")
