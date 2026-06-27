"""GraphQL schema definition using Strawberry."""

import asyncio
from typing import Optional, List, AsyncGenerator
import strawberry
from app import store


@strawberry.type
class Employee:
    """Employee GraphQL type."""
    id: strawberry.ID
    name: str
    email: str
    department: str
    salary: float


@strawberry.input
class EmployeeInput:
    """Input type for creating/updating employees."""
    name: Optional[str] = None
    email: Optional[str] = None
    department: Optional[str] = None
    salary: Optional[float] = None


# Event queue for subscriptions
_event_queue: asyncio.Queue[Employee] = asyncio.Queue()


@strawberry.type
class Query:
    """GraphQL queries."""

    @strawberry.field
    def employees(self) -> List[Employee]:
        """Get all employees."""
        return list(store.get_employees().values())

    @strawberry.field
    def employee(self, id: strawberry.ID) -> Optional[Employee]:
        """Get employee by ID."""
        emp_id = int(id)
        return store.get_employees().get(emp_id)

    @strawberry.field
    def employees_by_department(self, department: str) -> List[Employee]:
        """Get employees filtered by department (case-insensitive)."""
        dept_lower = department.lower()
        return [
            emp for emp in store.get_employees().values()
            if emp.department.lower() == dept_lower
        ]


@strawberry.type
class Mutation:
    """GraphQL mutations."""

    @strawberry.mutation
    def create_employee(
        self,
        name: str,
        email: str,
        department: str,
        salary: float,
    ) -> Employee:
        """Create a new employee."""
        emp_id = store.get_next_id()
        employee = Employee(
            id=strawberry.ID(str(emp_id)),
            name=name,
            email=email,
            department=department,
            salary=salary,
        )
        store.get_employees()[emp_id] = employee
        
        # Publish event for subscription
        _event_queue.put_nowait(employee)
        
        return employee

    @strawberry.mutation
    def update_employee(
        self,
        id: strawberry.ID,
        name: Optional[str] = None,
        email: Optional[str] = None,
        department: Optional[str] = None,
        salary: Optional[float] = None,
    ) -> Employee:
        """Update an existing employee."""
        emp_id = int(id)
        employees = store.get_employees()
        
        if emp_id not in employees:
            raise Exception(f"Employee with ID {emp_id} not found")
        
        employee = employees[emp_id]
        
        # Update only provided fields
        if name is not None:
            employee = strawberry.asdict(employee)
            employee["name"] = name
            employee = Employee(**employee)
        if email is not None:
            employee = strawberry.asdict(employee)
            employee["email"] = email
            employee = Employee(**employee)
        if department is not None:
            employee = strawberry.asdict(employee)
            employee["department"] = department
            employee = Employee(**employee)
        if salary is not None:
            employee = strawberry.asdict(employee)
            employee["salary"] = salary
            employee = Employee(**employee)
        
        employees[emp_id] = employee
        
        # Publish event for subscription
        _event_queue.put_nowait(employee)
        
        return employee

    @strawberry.mutation
    def delete_employee(self, id: strawberry.ID) -> bool:
        """Delete an employee."""
        emp_id = int(id)
        employees = store.get_employees()
        
        if emp_id not in employees:
            raise Exception(f"Employee with ID {emp_id} not found")
        
        del employees[emp_id]
        return True


@strawberry.type
class Subscription:
    """GraphQL subscriptions."""

    @strawberry.subscription
    async def employee_updated(self) -> AsyncGenerator[Employee, None]:
        """Subscribe to employee updates (create/update operations)."""
        while True:
            employee = await _event_queue.get()
            yield employee


# Create the GraphQL schema
schema = strawberry.Schema(
    query=Query,
    mutation=Mutation,
    subscription=Subscription,
)
