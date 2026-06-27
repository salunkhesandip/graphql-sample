# graphql-sample

A sample GraphQL API built with [Strawberry GraphQL](https://strawberry.rocks/) and FastAPI, using an in-memory store.

## Features

- Full CRUD for an `Employee` resource via GraphQL
- Queries: list all employees, get employee by ID, filter by department
- Mutations: create, update, and delete employees
- GraphQL subscriptions for real-time employee updates
- Type-safe GraphQL schema using Python dataclasses
- Interactive GraphiQL IDE at `/graphql`
- Test suite with `pytest` and async GraphQL client

## Project Structure

```
graphql-sample/
├── app/
│   ├── main.py              # FastAPI + GraphQL app entry point
│   ├── store.py             # In-memory data store
│   └── schema.py            # GraphQL schema, queries, mutations, subscriptions
├── tests/
│   └── test_employees.py    # Test suite
├── pyproject.toml           # Project metadata & dependencies (uv)
└── .gitignore
```

## Prerequisites

- Python 3.12+
- [uv](https://docs.astral.sh/uv/) — install with:
  ```bash
  # Windows (PowerShell)
  powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"

  # macOS / Linux
  curl -LsSf https://astral.sh/uv/install.sh | sh
  ```

## Getting Started

```bash
# Enter the project
cd graphql-sample

# Sync dependencies and create the virtual environment
uv sync --extra dev

# Run the development server
uv run uvicorn app.main:app --reload
```

If you prefer to use the generated virtual environment directly:

```powershell
# Windows PowerShell
.venv\Scripts\Activate.ps1
```

```bash
# macOS / Linux
source .venv/bin/activate
```

The API will be available at `http://127.0.0.1:8000`.

## GraphiQL IDE

Once the server is running, access the interactive GraphQL IDE at:

**`http://127.0.0.1:8000/graphql`**

You can explore the schema, run queries, and test mutations directly in the browser.

## GraphQL Schema

### Queries

```graphql
# Get all employees
query {
  employees {
    id
    name
    email
    department
    salary
  }
}

# Get employee by ID
query {
  employee(id: "1") {
    id
    name
    email
    department
  }
}

# Filter employees by department
query {
  employeesByDepartment(department: "Engineering") {
    id
    name
    email
    salary
  }
}
```

### Mutations

```graphql
# Create a new employee
mutation {
  createEmployee(
    name: "Alice Johnson"
    email: "alice@example.com"
    department: "Engineering"
    salary: 95000.0
  ) {
    id
    name
    email
    department
    salary
  }
}

# Update an employee
mutation {
  updateEmployee(
    id: "1"
    name: "Alice Smith"
    salary: 105000.0
  ) {
    id
    name
    email
    department
    salary
  }
}

# Delete an employee
mutation {
  deleteEmployee(id: "1")
}
```

### Subscriptions

```graphql
# Subscribe to employee updates
subscription {
  employeeUpdated {
    id
    name
    email
    department
    salary
  }
}
```

## Running Tests

```bash
# Run all tests
uv run pytest

# Run with verbose output
uv run pytest -v

# Run with coverage
uv run pytest --cov=app --cov-report=html
```

## Example Usage

### Creating and Querying Employees

1. Start the server:
   ```bash
   uv run uvicorn app.main:app --reload
   ```

2. Open GraphiQL at `http://127.0.0.1:8000/graphql`

3. Create an employee:
   ```graphql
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
     }
   }
   ```

4. Query all employees:
   ```graphql
   query {
     employees {
       id
       name
       department
       salary
     }
   }
   ```

5. Filter by department:
   ```graphql
   query {
     employeesByDepartment(department: "Sales") {
       id
       name
       email
     }
   }
   ```

## Key Technologies

| Component | Technology |
|-----------|-----------|
| GraphQL Framework | Strawberry GraphQL 0.245+ |
| Web Framework | FastAPI 0.115+ |
| Server | Uvicorn (ASGI) |
| Validation | Pydantic v2 |
| Testing | pytest + httpx |
| Package Manager | uv |

## Learn More

- [Strawberry GraphQL Documentation](https://strawberry.rocks/)
- [GraphQL Specification](https://graphql.org/)
- [FastAPI Documentation](https://fastapi.tiangolo.com/)

## Next Steps

To extend this sample:

- Add authentication and authorization
- Connect to a real database (PostgreSQL, MongoDB)
- Add DataLoader for N+1 query optimization
- Implement pagination with cursor-based connections
- Add field-level permissions
- Integrate with OpenTelemetry for observability
