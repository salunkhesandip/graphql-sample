"""In-memory data store for employees."""

from typing import Dict, Any

# Storage
_employees: Dict[int, Any] = {}
_next_id: int = 1


def get_employees() -> Dict[int, Any]:
    """Return all employees."""
    return _employees


def get_next_id() -> int:
    """Get and increment the next ID."""
    global _next_id
    current = _next_id
    _next_id += 1
    return current


def reset() -> None:
    """Reset the store to initial state (used in tests)."""
    global _employees, _next_id
    _employees = {}
    _next_id = 1
