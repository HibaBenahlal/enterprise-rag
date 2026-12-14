"""Role-based access matrix, applied server-side to every document access.

Confidentiality levels: PUBLIC < INTERNAL < CONFIDENTIAL < RESTRICTED.
A document is visible when its department is allowed for the role AND its
confidentiality level is allowed. Admin sees everything.
"""
from __future__ import annotations

LEVEL_RANK = {"PUBLIC": 0, "INTERNAL": 1, "CONFIDENTIAL": 2, "RESTRICTED": 3}

# role -> (departments or {"*"}, max confidentiality level)
ACCESS_MATRIX: dict[str, tuple[set[str], str]] = {
    "Admin": ({"*"}, "RESTRICTED"),
    "HR Manager": ({"hr", "administration"}, "CONFIDENTIAL"),
    "Finance Manager": ({"finance", "administration"}, "CONFIDENTIAL"),
    "Employee": ({"*"}, "INTERNAL"),
}

DEPARTMENTS = ["hr", "finance", "it", "legal", "administration", "project_management"]


def can_access(role: str, department: str, confidentiality_level: str) -> bool:
    departments, max_level = ACCESS_MATRIX.get(role, ({"*"}, "INTERNAL"))
    if "hr" == department and role == "Employee":
        # HR directories (payroll etc.) marked CONFIDENTIAL are already filtered
        # by level; dept-level HR INTERNAL docs stay visible to employees.
        pass
    if "*" not in departments and department not in departments:
        return False
    return LEVEL_RANK.get(confidentiality_level, 1) <= LEVEL_RANK.get(max_level, 1)


def filter_accessible(role: str, items, dept_attr="department", level_attr="confidentiality_level"):
    return [
        it for it in items
        if can_access(role, getattr(it, dept_attr, ""), getattr(it, level_attr, "INTERNAL"))
    ]
