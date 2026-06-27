"""Tests for employee GraphQL operations."""

import pytest
from httpx import AsyncClient, ASGITransport
from app.main import app
from app import store


@pytest.fixture(autouse=True)
def reset_store():
    """Reset the store before and after each test."""
    store.reset()
    yield
    store.reset()


class TestQueries:
    """Test GraphQL queries."""

    @pytest.mark.asyncio
    async def test_employees_empty(self):
        """Test querying employees when store is empty."""
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            query = """
                query {
                    employees {
                        id
                        name
                    }
                }
            """
            response = await client.post("/graphql", json={"query": query})
            assert response.status_code == 200
            data = response.json()
            assert "data" in data
            assert data["data"]["employees"] == []

    @pytest.mark.asyncio
    async def test_employee_by_id(self):
        """Test querying a specific employee by ID."""
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            # First create an employee
            create_mutation = """
                mutation {
                    createEmployee(
                        name: "Alice Johnson"
                        email: "alice@example.com"
                        department: "Engineering"
                        salary: 95000.0
                    ) {
                        id
                        name
                    }
                }
            """
            create_response = await client.post("/graphql", json={"query": create_mutation})
            assert create_response.status_code == 200
            created_id = create_response.json()["data"]["createEmployee"]["id"]

            # Query the employee
            query = f"""
                query {{
                    employee(id: "{created_id}") {{
                        id
                        name
                        email
                        department
                        salary
                    }}
                }}
            """
            response = await client.post("/graphql", json={"query": query})
            assert response.status_code == 200
            data = response.json()
            assert data["data"]["employee"]["id"] == created_id
            assert data["data"]["employee"]["name"] == "Alice Johnson"
            assert data["data"]["employee"]["email"] == "alice@example.com"
            assert data["data"]["employee"]["department"] == "Engineering"
            assert data["data"]["employee"]["salary"] == 95000.0

    @pytest.mark.asyncio
    async def test_employee_not_found(self):
        """Test querying a non-existent employee."""
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            query = """
                query {
                    employee(id: "999") {
                        id
                        name
                    }
                }
            """
            response = await client.post("/graphql", json={"query": query})
            assert response.status_code == 200
            data = response.json()
            assert data["data"]["employee"] is None

    @pytest.mark.asyncio
    async def test_employees_by_department(self):
        """Test filtering employees by department."""
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            # Create employees in different departments
            employees_to_create = [
                ("Alice", "alice@example.com", "Engineering", 95000.0),
                ("Bob", "bob@example.com", "Sales", 75000.0),
                ("Charlie", "charlie@example.com", "Engineering", 98000.0),
            ]

            for name, email, dept, salary in employees_to_create:
                mutation = f"""
                    mutation {{
                        createEmployee(
                            name: "{name}"
                            email: "{email}"
                            department: "{dept}"
                            salary: {salary}
                        ) {{
                            id
                        }}
                    }}
                """
                await client.post("/graphql", json={"query": mutation})

            # Query Engineering department
            query = """
                query {
                    employeesByDepartment(department: "Engineering") {
                        name
                        department
                    }
                }
            """
            response = await client.post("/graphql", json={"query": query})
            assert response.status_code == 200
            data = response.json()
            employees = data["data"]["employeesByDepartment"]
            assert len(employees) == 2
            assert all(emp["department"] == "Engineering" for emp in employees)


class TestMutations:
    """Test GraphQL mutations."""

    @pytest.mark.asyncio
    async def test_create_employee(self):
        """Test creating a new employee."""
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            mutation = """
                mutation {
                    createEmployee(
                        name: "Bob Smith"
                        email: "bob@example.com"
                        department: "Sales"
                        salary: 75000.0
                    ) {
                        id
                        name
                        email
                        department
                        salary
                    }
                }
            """
            response = await client.post("/graphql", json={"query": mutation})
            assert response.status_code == 200
            data = response.json()
            employee = data["data"]["createEmployee"]
            assert employee["id"] == "1"
            assert employee["name"] == "Bob Smith"
            assert employee["email"] == "bob@example.com"
            assert employee["department"] == "Sales"
            assert employee["salary"] == 75000.0

    @pytest.mark.asyncio
    async def test_update_employee(self):
        """Test updating an existing employee."""
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            # Create an employee
            create_mutation = """
                mutation {
                    createEmployee(
                        name: "Alice Johnson"
                        email: "alice@example.com"
                        department: "Engineering"
                        salary: 95000.0
                    ) {
                        id
                    }
                }
            """
            create_response = await client.post("/graphql", json={"query": create_mutation})
            created_id = create_response.json()["data"]["createEmployee"]["id"]

            # Update the employee
            update_mutation = f"""
                mutation {{
                    updateEmployee(
                        id: "{created_id}"
                        name: "Alice Smith"
                        salary: 105000.0
                    ) {{
                        id
                        name
                        email
                        department
                        salary
                    }}
                }}
            """
            response = await client.post("/graphql", json={"query": update_mutation})
            assert response.status_code == 200
            data = response.json()
            employee = data["data"]["updateEmployee"]
            assert employee["name"] == "Alice Smith"
            assert employee["email"] == "alice@example.com"  # unchanged
            assert employee["department"] == "Engineering"  # unchanged
            assert employee["salary"] == 105000.0

    @pytest.mark.asyncio
    async def test_update_nonexistent_employee(self):
        """Test updating a non-existent employee returns an error."""
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            mutation = """
                mutation {
                    updateEmployee(
                        id: "999"
                        name: "Ghost Employee"
                    ) {
                        id
                    }
                }
            """
            response = await client.post("/graphql", json={"query": mutation})
            assert response.status_code == 200
            data = response.json()
            assert "errors" in data
            assert "not found" in data["errors"][0]["message"].lower()

    @pytest.mark.asyncio
    async def test_delete_employee(self):
        """Test deleting an employee."""
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            # Create an employee
            create_mutation = """
                mutation {
                    createEmployee(
                        name: "Bob Smith"
                        email: "bob@example.com"
                        department: "Sales"
                        salary: 75000.0
                    ) {
                        id
                    }
                }
            """
            create_response = await client.post("/graphql", json={"query": create_mutation})
            created_id = create_response.json()["data"]["createEmployee"]["id"]

            # Delete the employee
            delete_mutation = f"""
                mutation {{
                    deleteEmployee(id: "{created_id}")
                }}
            """
            response = await client.post("/graphql", json={"query": delete_mutation})
            assert response.status_code == 200
            data = response.json()
            assert data["data"]["deleteEmployee"] is True

            # Verify employee is gone
            query = f"""
                query {{
                    employee(id: "{created_id}") {{
                        id
                    }}
                }}
            """
            verify_response = await client.post("/graphql", json={"query": query})
            verify_data = verify_response.json()
            assert verify_data["data"]["employee"] is None

    @pytest.mark.asyncio
    async def test_delete_nonexistent_employee(self):
        """Test deleting a non-existent employee returns an error."""
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            mutation = """
                mutation {
                    deleteEmployee(id: "999")
                }
            """
            response = await client.post("/graphql", json={"query": mutation})
            assert response.status_code == 200
            data = response.json()
            assert "errors" in data
            assert "not found" in data["errors"][0]["message"].lower()
