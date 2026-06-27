# GraphQL Learning Guide

A ground-up explanation of GraphQL concepts, illustrated with the code in this repository.

---

## Table of Contents

1. [What Is GraphQL?](#1-what-is-graphql)
2. [GraphQL vs REST — Core Differences](#2-graphql-vs-rest--core-differences)
3. [The Type System](#3-the-type-system)
4. [Queries](#4-queries)
5. [Mutations](#5-mutations)
6. [Subscriptions](#6-subscriptions)
7. [Arguments](#7-arguments)
8. [Input Types](#8-input-types)
9. [Errors in GraphQL](#9-errors-in-graphql)
10. [The HTTP Transport](#10-the-http-transport)
11. [Schema — Putting It All Together](#11-schema--putting-it-all-together)
12. [Strawberry — Python Code to GraphQL Schema](#12-strawberry--python-code-to-graphql-schema)
13. [Mounting GraphQL in FastAPI](#13-mounting-graphql-in-fastapi)
14. [In-Memory Store Pattern](#14-in-memory-store-pattern)
15. [Testing GraphQL APIs](#15-testing-graphql-apis)
16. [GraphiQL — The Browser IDE](#16-graphiql--the-browser-ide)
17. [Key Takeaways](#17-key-takeaways)

---

## 1. What Is GraphQL?

GraphQL is a **query language for APIs** and a **runtime for executing those queries**.

It was created by Facebook in 2012 and open-sourced in 2015. The central idea is simple:

> **The client asks for exactly the data it needs. The server returns exactly that — nothing more, nothing less.**

Instead of a collection of fixed endpoints (one URL per resource), a GraphQL API exposes a **single endpoint** (in this repo: `/graphql`). The client sends a document describing what it wants, and the server resolves it.

### Why GraphQL Exists

REST APIs have a well-known problem pattern:

| Problem | Description |
|---------|-------------|
| **Over-fetching** | `GET /employees/1` returns all 20 fields; the client only needs `name` and `email` |
| **Under-fetching** | `GET /employees/1` does not include the department name, so the client must make a second request |
| **Multiple round-trips** | Building a dashboard that needs employees + their departments + their managers requires 3 separate API calls |

GraphQL solves all three in a single request.

---

## 2. GraphQL vs REST — Core Differences

| Aspect | REST | GraphQL |
|--------|------|---------|
| Endpoints | Many (`/employees`, `/employees/{id}`, ...) | One (`/graphql`) |
| Response shape | Fixed by the server | Defined by the client |
| Over-fetching | Common | Impossible — you get only what you ask for |
| Under-fetching | Common (multiple requests) | Solved — request nested data in one query |
| Versioning | URL versioning (`/v2/employees`) | Schema evolution with deprecation markers |
| Documentation | OpenAPI / Swagger | Schema is self-documenting (introspection) |
| Real-time | Requires polling or separate WebSocket setup | First-class subscriptions |

### Example Contrast

**REST**: You need only the employee name.
```
GET /employees/1
→ { "id": 1, "name": "Alice", "email": "...", "department": "...", "salary": 95000 }
```
The full object is returned even though only `name` was needed.

**GraphQL**: You ask for only the fields you want.
```graphql
query {
  employee(id: "1") {
    name
  }
}
```
```json
{ "data": { "employee": { "name": "Alice" } } }
```

---

## 3. The Type System

The type system is the heart of GraphQL. Every GraphQL API is defined by its **schema**, which is a collection of **types** and the relationships between them.

### Scalar Types

Scalars are the leaves of the graph — they hold actual values, not nested objects.

| GraphQL Scalar | Python (Strawberry) | Example value |
|----------------|---------------------|---------------|
| `String` | `str` | `"Alice Johnson"` |
| `Int` | `int` | `42` |
| `Float` | `float` | `95000.0` |
| `Boolean` | `bool` | `true` |
| `ID` | `strawberry.ID` | `"1"` (always serialised as a string) |

### Object Types

Object types group related fields. In this repo the `Employee` type is defined as:

```python
# app/schema.py

@strawberry.type
class Employee:
    id: strawberry.ID      # maps to GraphQL ID scalar
    name: str              # maps to GraphQL String scalar
    email: str
    department: str
    salary: float          # maps to GraphQL Float scalar
```

Strawberry reads the Python class and generates this GraphQL type definition automatically:

```graphql
type Employee {
  id: ID!
  name: String!
  email: String!
  department: String!
  salary: Float!
}
```

The `!` suffix means **non-null** — the field is guaranteed to have a value.

### The `ID` Scalar

`strawberry.ID` is a special string-based scalar. It signals to clients that a field is an identifier. IDs are always serialised as strings in GraphQL responses, even if they are numbers internally. This is why the test asserts:

```python
# tests/test_employees.py
assert employee["id"] == "1"   # string "1", not integer 1
```

### Optional (Nullable) Fields

Wrap a type in `Optional[...]` to make a field nullable — it can return `null`:

```python
@strawberry.field
def employee(self, id: strawberry.ID) -> Optional[Employee]:
    emp_id = int(id)
    return store.get_employees().get(emp_id)   # returns None if not found
```

GraphQL schema equivalent:

```graphql
employee(id: ID!): Employee   # no ! on Employee — it can be null
```

When the employee is not found, the response is:
```json
{ "data": { "employee": null } }
```

### List Types

`List[Employee]` maps to `[Employee!]!` in GraphQL — a non-null list of non-null employees:

```python
def employees(self) -> List[Employee]:
    return list(store.get_employees().values())
```

```graphql
employees: [Employee!]!
```

---

## 4. Queries

A **Query** is a read operation. In GraphQL, all queries are grouped under the root `Query` type. A client can request one or more fields in a single query document.

### Defining Queries in Python

```python
# app/schema.py

@strawberry.type
class Query:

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
```

### Sending a Query

A GraphQL query is sent as a POST request with a JSON body:

```
POST /graphql
Content-Type: application/json

{
  "query": "query { employees { id name salary } }"
}
```

### Selecting Fields (Projection)

The client specifies exactly which fields it wants. Two different clients can query the same endpoint and get different shapes back:

**Client A — needs a summary table:**
```graphql
query {
  employees {
    id
    name
    department
  }
}
```

**Client B — needs salary details:**
```graphql
query {
  employees {
    id
    name
    salary
  }
}
```

### Requesting Multiple Things in One Query

A single query document can include multiple fields from the root `Query` type:

```graphql
query {
  employees {
    id
    name
  }
  employeesByDepartment(department: "Engineering") {
    name
    salary
  }
}
```

Response:
```json
{
  "data": {
    "employees": [...],
    "employeesByDepartment": [...]
  }
}
```

### Named Queries

Queries can be given a name — useful for tooling, logging, and multi-operation documents:

```graphql
query GetAllEmployees {
  employees {
    id
    name
  }
}
```

### Query Variables

Instead of interpolating values into a query string (which risks injection), use **variables**:

```graphql
query GetEmployee($empId: ID!) {
  employee(id: $empId) {
    id
    name
    email
    salary
  }
}
```

Send alongside the query:
```json
{
  "query": "query GetEmployee($empId: ID!) { employee(id: $empId) { id name email salary } }",
  "variables": { "empId": "1" }
}
```

Variables keep query documents static and reusable, which also allows servers to cache parsed queries.

---

## 5. Mutations

A **Mutation** is a write operation — create, update, or delete. In GraphQL they are identical to queries in terms of syntax, but they are under the root `Mutation` type, and by convention they are executed serially (not in parallel).

### Defining Mutations in Python

```python
# app/schema.py

@strawberry.type
class Mutation:

    @strawberry.mutation
    def create_employee(
        self,
        name: str,
        email: str,
        department: str,
        salary: float,
    ) -> Employee:
        emp_id = store.get_next_id()
        employee = Employee(
            id=strawberry.ID(str(emp_id)),
            name=name,
            email=email,
            department=department,
            salary=salary,
        )
        store.get_employees()[emp_id] = employee
        _event_queue.put_nowait(employee)   # notify subscriptions
        return employee
```

### Create

```graphql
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
```

Response:
```json
{
  "data": {
    "createEmployee": {
      "id": "1",
      "name": "Alice Johnson",
      "email": "alice@example.com",
      "department": "Engineering",
      "salary": 95000.0
    }
  }
}
```

**Key point**: The client selects which fields of the newly created object to return — exactly like a query. You do not have to return every field.

### Partial Update

The `update_employee` mutation accepts all fields as optional, so the client sends only the fields it wants to change:

```python
@strawberry.mutation
def update_employee(
    self,
    id: strawberry.ID,
    name: Optional[str] = None,       # omit to keep unchanged
    email: Optional[str] = None,
    department: Optional[str] = None,
    salary: Optional[float] = None,
) -> Employee:
    ...
```

```graphql
mutation {
  updateEmployee(id: "1", salary: 105000.0) {
    id
    name
    salary
  }
}
```

Only `salary` changes. `name`, `email`, and `department` are untouched because they were not provided.

### Delete

```python
@strawberry.mutation
def delete_employee(self, id: strawberry.ID) -> bool:
    emp_id = int(id)
    employees = store.get_employees()
    if emp_id not in employees:
        raise Exception(f"Employee with ID {emp_id} not found")
    del employees[emp_id]
    return True
```

```graphql
mutation {
  deleteEmployee(id: "1")
}
```

Response:
```json
{ "data": { "deleteEmployee": true } }
```

Returning a `bool` is the simplest possible response. Alternatively you could return the deleted `Employee` object to confirm what was removed.

### Mutation Selection Sets Are Required for Object Returns

When a mutation returns an object type (like `Employee`), you **must** specify at least one field — just like a query:

```graphql
# ❌ Error — no selection set
mutation {
  createEmployee(name: "Bob" email: "bob@co.com" department: "Sales" salary: 75000.0)
}

# ✅ Correct
mutation {
  createEmployee(name: "Bob" email: "bob@co.com" department: "Sales" salary: 75000.0) {
    id
  }
}
```

For scalar returns (`bool`, `String`, etc.) no selection set is needed.

---

## 6. Subscriptions

A **Subscription** is a long-lived, real-time operation. The client connects once and the server pushes data whenever an event occurs. Subscriptions are delivered over **WebSockets** rather than plain HTTP.

### How This Repo Implements Subscriptions

An `asyncio.Queue` acts as an in-process event bus:

```python
# app/schema.py

# Module-level event queue — shared across all subscription sessions
_event_queue: asyncio.Queue[Employee] = asyncio.Queue()
```

When a mutation creates or updates an employee, it publishes to the queue:

```python
@strawberry.mutation
def create_employee(self, ...) -> Employee:
    ...
    _event_queue.put_nowait(employee)   # publish
    return employee
```

The subscription resolver is an **async generator** — it yields values one at a time as they arrive:

```python
@strawberry.type
class Subscription:

    @strawberry.subscription
    async def employee_updated(self) -> AsyncGenerator[Employee, None]:
        while True:
            employee = await _event_queue.get()   # blocks until an event arrives
            yield employee                         # pushed to the subscriber
```

### Subscribing

```graphql
subscription {
  employeeUpdated {
    id
    name
    department
    salary
  }
}
```

After the WebSocket handshake, the client receives a message every time an employee is created or updated. The subscribed client selects which fields it wants to receive — just like a query.

### Subscription Lifecycle

```
Client                    Server
  |                          |
  |--- WebSocket connect --→ |
  |--- subscribe document → |
  |                          |  (waits for events)
  |                          |
  |              mutation runs elsewhere
  |                          |
  | ← employee event data -- |
  | ← employee event data -- |
  |                          |
  |--- unsubscribe --------→ |
  |--- WebSocket close ----→ |
```

---

## 7. Arguments

Arguments let callers pass parameters to fields. Any field (on a query, mutation, or object type) can have arguments.

### Scalar Arguments

```python
@strawberry.field
def employee(self, id: strawberry.ID) -> Optional[Employee]:
    return store.get_employees().get(int(id))
```

```graphql
query {
  employee(id: "1") { name }
}
```

### Multiple Arguments

```python
@strawberry.field
def employees_by_department(self, department: str) -> List[Employee]:
    ...
```

```graphql
query {
  employeesByDepartment(department: "Engineering") { name salary }
}
```

### Optional Arguments with Defaults

```python
@strawberry.mutation
def update_employee(
    self,
    id: strawberry.ID,
    name: Optional[str] = None,    # optional — default None
    salary: Optional[float] = None,
) -> Employee:
    ...
```

When an argument has a default value in Python, it is optional in the GraphQL document. The client may omit it entirely.

### Naming Convention

Strawberry automatically converts Python's `snake_case` to GraphQL's `camelCase`:

| Python method/parameter | GraphQL field/argument |
|--------------------------|------------------------|
| `employees_by_department` | `employeesByDepartment` |
| `emp_id` | `empId` |
| `create_employee` | `createEmployee` |

---

## 8. Input Types

When a mutation has many parameters, it is cleaner to group them into an **input type** rather than listing individual arguments.

This repo defines `EmployeeInput` (unused in the mutations directly, but defined for illustration):

```python
# app/schema.py

@strawberry.input
class EmployeeInput:
    name: Optional[str] = None
    email: Optional[str] = None
    department: Optional[str] = None
    salary: Optional[float] = None
```

Input types are different from regular object types:
- Object types (`@strawberry.type`) are for **output** — returned in responses
- Input types (`@strawberry.input`) are for **input** — sent by clients as arguments

You cannot use a regular `@strawberry.type` as a mutation argument. GraphQL enforces this separation.

A mutation that uses an input type would look like:

```python
@strawberry.mutation
def create_employee(self, data: EmployeeInput) -> Employee:
    ...
```

```graphql
mutation {
  createEmployee(data: {
    name: "Alice"
    email: "alice@example.com"
    department: "Engineering"
    salary: 95000.0
  }) {
    id
    name
  }
}
```

---

## 9. Errors in GraphQL

GraphQL has a unique error model: **a 200 HTTP status code does not mean the request succeeded**.

The response envelope always has this shape:

```json
{
  "data": { ... },
  "errors": [ ... ]
}
```

- `data` — the successfully resolved fields (may be partial if only some fields failed)
- `errors` — a list of error objects (present only when errors occurred)

### Application Errors

When a resolver raises a Python exception, Strawberry catches it and places it in the `errors` array:

```python
@strawberry.mutation
def update_employee(self, id: strawberry.ID, ...) -> Employee:
    emp_id = int(id)
    if emp_id not in store.get_employees():
        raise Exception(f"Employee with ID {emp_id} not found")
    ...
```

Client sends:
```graphql
mutation {
  updateEmployee(id: "999", name: "Ghost") { id }
}
```

Response (still HTTP 200):
```json
{
  "data": null,
  "errors": [
    {
      "message": "Employee with ID 999 not found",
      "locations": [{ "line": 2, "column": 3 }],
      "path": ["updateEmployee"]
    }
  ]
}
```

### How Tests Assert Errors

The tests check for `errors` in the response body, not the HTTP status code:

```python
# tests/test_employees.py

async def test_update_nonexistent_employee(self):
    mutation = """
        mutation {
            updateEmployee(id: "999", name: "Ghost Employee") { id }
        }
    """
    response = await client.post("/graphql", json={"query": mutation})

    assert response.status_code == 200          # HTTP is always 200
    data = response.json()
    assert "errors" in data                     # error lives here
    assert "not found" in data["errors"][0]["message"].lower()
```

### Partial Success

If a query requests multiple fields and only one of them fails, the response can contain both `data` (for successful fields) and `errors` (for failed fields). This is different from REST where a single failure returns an error response for the entire request.

---

## 10. The HTTP Transport

GraphQL is transport-agnostic, but the most common transport is HTTP POST.

### Request Format

```
POST /graphql
Content-Type: application/json

{
  "query": "...",           # required — the GraphQL document
  "variables": { ... },    # optional — variable values
  "operationName": "..."   # optional — which operation to run (for multi-op documents)
}
```

### Response Format

```
HTTP/1.1 200 OK
Content-Type: application/json

{
  "data": { ... },         # present when the request resolved successfully (even partially)
  "errors": [ ... ]        # present when errors occurred
}
```

### Why Always POST?

GET requests put data in the URL, which has length limits and can be cached unintentionally. GraphQL queries can be arbitrarily large, so POST is standard. Some implementations also support GET for pure queries, but POST works universally.

### WebSocket Transport (Subscriptions)

Subscriptions require a persistent connection, so they use WebSocket. The Strawberry + FastAPI integration handles the WebSocket upgrade automatically at the same `/graphql` endpoint. The client library (e.g. Apollo Client) chooses HTTP or WebSocket based on the operation type.

---

## 11. Schema — Putting It All Together

The **schema** is the contract between client and server. It declares every type, every field, every argument, and every operation available in the API.

In this repo the schema is assembled at the bottom of `schema.py`:

```python
# app/schema.py

schema = strawberry.Schema(
    query=Query,             # root type for read operations
    mutation=Mutation,       # root type for write operations
    subscription=Subscription,  # root type for real-time operations
)
```

Strawberry generates the full SDL (Schema Definition Language) from these three root types and all types they reference. You can print it:

```python
print(schema.as_str())
```

Output (abbreviated):
```graphql
type Employee {
  id: ID!
  name: String!
  email: String!
  department: String!
  salary: Float!
}

type Query {
  employees: [Employee!]!
  employee(id: ID!): Employee
  employeesByDepartment(department: String!): [Employee!]!
}

type Mutation {
  createEmployee(name: String!, email: String!, department: String!, salary: Float!): Employee!
  updateEmployee(id: ID!, name: String, email: String, department: String, salary: Float): Employee!
  deleteEmployee(id: ID!): Boolean!
}

type Subscription {
  employeeUpdated: Employee!
}
```

### Schema Introspection

GraphQL APIs are self-describing. Any client can query the schema itself:

```graphql
query {
  __schema {
    types {
      name
      fields {
        name
        type {
          name
        }
      }
    }
  }
}
```

This is how GraphiQL builds its autocomplete and documentation panels automatically without any extra work from you.

---

## 12. Strawberry — Python Code to GraphQL Schema

[Strawberry](https://strawberry.rocks/) is a Python GraphQL library that uses type annotations and decorators to define the schema. You write Python; Strawberry generates the GraphQL schema definition automatically.

### Decorator Reference

| Decorator | Purpose | GraphQL equivalent |
|-----------|---------|-------------------|
| `@strawberry.type` | Output object type | `type Foo { ... }` |
| `@strawberry.input` | Input object type | `input FooInput { ... }` |
| `@strawberry.field` | A field on a query type | Field on `Query` type |
| `@strawberry.mutation` | A mutation resolver | Field on `Mutation` type |
| `@strawberry.subscription` | A subscription resolver | Field on `Subscription` type |

### Type Mapping Reference

| Python annotation | GraphQL type |
|-------------------|-------------|
| `str` | `String!` |
| `int` | `Int!` |
| `float` | `Float!` |
| `bool` | `Boolean!` |
| `strawberry.ID` | `ID!` |
| `Optional[str]` | `String` (nullable) |
| `List[Employee]` | `[Employee!]!` |
| `Optional[List[Employee]]` | `[Employee!]` (nullable list) |

### The `strawberry.asdict()` Utility

Strawberry types are dataclass-like and immutable by default. To update a field you convert to a dict, change the value, and reconstruct:

```python
# app/schema.py

if name is not None:
    employee = strawberry.asdict(employee)   # → {"id": "1", "name": "Alice", ...}
    employee["name"] = name
    employee = Employee(**employee)          # reconstruct
```

---

## 13. Mounting GraphQL in FastAPI

FastAPI is used as the HTTP server. Strawberry provides a `GraphQLRouter` that plugs into FastAPI as a standard router:

```python
# app/main.py

from fastapi import FastAPI
from strawberry.fastapi import GraphQLRouter
from app.schema import schema

app = FastAPI(
    title="GraphQL Sample API",
    description="A sample employee management API using GraphQL",
    version="0.1.0",
)

# Mount GraphQL under /graphql
graphql_app = GraphQLRouter(schema)
app.include_router(graphql_app, prefix="/graphql")


@app.get("/")
def root():
    return {
        "message": "GraphQL Sample API",
        "graphql_endpoint": "/graphql",
    }
```

`GraphQLRouter` automatically handles:
- POST requests for queries and mutations
- WebSocket upgrades for subscriptions
- Serving the GraphiQL IDE (in development mode)

### Starting the Server

```bash
# From the repo root
uv run uvicorn app.main:app --reload
```

---

## 14. In-Memory Store Pattern

The store is a plain Python module-level dictionary — no database, no ORM. This keeps the sample focused on GraphQL concepts.

```python
# app/store.py

_employees: Dict[int, Any] = {}
_next_id: int = 1

def get_employees() -> Dict[int, Any]:
    return _employees

def get_next_id() -> int:
    global _next_id
    current = _next_id
    _next_id += 1
    return current

def reset() -> None:
    global _employees, _next_id
    _employees = {}
    _next_id = 1
```

`reset()` is called in tests to ensure each test starts with a clean state.

The store intentionally has no business logic — that lives in the resolvers in `schema.py`. Separating persistence from the GraphQL layer makes it easy to swap in a real database later.

---

## 15. Testing GraphQL APIs

GraphQL tests send real HTTP POST requests with GraphQL documents and assert on the JSON response.

### Test Setup

```python
# tests/test_employees.py

import pytest
from httpx import AsyncClient, ASGITransport
from app.main import app
from app import store

@pytest.fixture(autouse=True)
def reset_store():
    store.reset()   # clean state before every test
    yield
    store.reset()   # clean state after (belt-and-suspenders)
```

`ASGITransport` runs the FastAPI app in-process — no network, no port binding needed. Tests are fast and isolated.

### Asserting a Query

```python
@pytest.mark.asyncio
async def test_employees_empty(self):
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
```

### Asserting a Mutation Then Querying the Result

```python
@pytest.mark.asyncio
async def test_employee_by_id(self):
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:

        # Step 1 — create
        create_mutation = """
            mutation {
                createEmployee(
                    name: "Alice Johnson"
                    email: "alice@example.com"
                    department: "Engineering"
                    salary: 95000.0
                ) { id name }
            }
        """
        create_response = await client.post("/graphql", json={"query": create_mutation})
        created_id = create_response.json()["data"]["createEmployee"]["id"]

        # Step 2 — query
        query = f"""
            query {{
                employee(id: "{created_id}") {{
                    id name email department salary
                }}
            }}
        """
        response = await client.post("/graphql", json={"query": query})
        assert response.status_code == 200
        emp = response.json()["data"]["employee"]
        assert emp["name"] == "Alice Johnson"
        assert emp["salary"] == 95000.0
```

### Asserting Errors

```python
@pytest.mark.asyncio
async def test_delete_nonexistent_employee(self):
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        mutation = """
            mutation {
                deleteEmployee(id: "999")
            }
        """
        response = await client.post("/graphql", json={"query": mutation})
        assert response.status_code == 200            # always 200
        data = response.json()
        assert "errors" in data                       # error is in the body
        assert "not found" in data["errors"][0]["message"].lower()
```

### Running Tests

```bash
uv run pytest -v          # verbose
uv run pytest --cov=app   # with coverage
```

---

## 16. GraphiQL — The Browser IDE

GraphiQL is a browser-based IDE that Strawberry serves automatically at `/graphql` when you open it in a browser.

Visit `http://127.0.0.1:8000/graphql` after starting the server.

### What GraphiQL Gives You

| Feature | Description |
|---------|-------------|
| Query editor | Write and execute queries/mutations/subscriptions |
| Response panel | See the JSON response in real time |
| Schema explorer | Browse all types, fields, and arguments in the schema |
| Autocomplete | As you type, GraphiQL suggests valid fields and arguments |
| Documentation | Click any type or field to see its description |
| Variable editor | Define query variables in a separate JSON panel |
| History | Previous queries are saved across sessions |

### Try It in GraphiQL

Start with a mutation to seed data:

```graphql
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
```

Then query back:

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

Filter by department:

```graphql
query {
  employeesByDepartment(department: "Engineering") {
    name
    salary
  }
}
```

---

## 17. Key Takeaways

### GraphQL Fundamentals

| Concept | One-liner |
|---------|-----------|
| Schema | The contract — every type and operation the API exposes |
| Type | A named shape: scalars (leaves) or objects (nodes with fields) |
| Query | Read operation — maps to SQL SELECT |
| Mutation | Write operation — maps to SQL INSERT / UPDATE / DELETE |
| Subscription | Real-time stream — delivered over WebSocket |
| Resolver | The Python function that fulfils a field's value |
| Selection set | The `{ field1 field2 }` block that says which fields to return |
| Arguments | Parameters passed to a field: `employee(id: "1")` |
| Variables | Named placeholders in a query document, bound at runtime |
| Introspection | The API can describe itself — powers GraphiQL autocomplete |

### The Mental Model

Think of a GraphQL schema as a **graph of types**. Each node in the graph is a type. Each edge is a field that connects types. A query is a **traversal** of this graph — you start at the root `Query` type and follow edges to collect the data you need, selecting exactly the fields you want at each step.

### Common Mistakes to Avoid

| Mistake | Correct Approach |
|---------|-----------------|
| Treating HTTP 200 as success | Always check the `errors` key in the response body |
| Forgetting a selection set on object mutations | Mutations returning objects need `{ field }` after the mutation name |
| Using `@strawberry.type` for mutation arguments | Use `@strawberry.input` for input types |
| Conflating `ID` with `int` | `strawberry.ID` is always a string — cast to `int` manually when needed |
| Checking `data["errors"]` without checking it exists first | Use `"errors" in data` before accessing it |

### File Map

| File | What to study there |
|------|---------------------|
| [app/schema.py](app/schema.py) | Type definitions, all resolvers, subscription queue |
| [app/main.py](app/main.py) | How GraphQL mounts into FastAPI |
| [app/store.py](app/store.py) | Clean separation of persistence from GraphQL |
| [tests/test_employees.py](tests/test_employees.py) | How to write and assert GraphQL tests |
| [EXAMPLES.md](EXAMPLES.md) | Ready-to-paste queries for GraphiQL |
