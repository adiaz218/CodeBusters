"""Exceptions for employee-related operations."""


class EmployeeNotFoundError(Exception):
    """Raised when an employee cannot be found."""

    def __init__(self, employee_id: int):
        super().__init__(f"Employee with id {employee_id} not found.")
