# GraphQL Query Examples

Use these queries with GraphiQL at `http://127.0.0.1:8000/graphql`

## Queries

### Get all employees
```graphql
query {
  employees {
    id
    name
    email
    department
    salary
  }
}
```

### Get employee by ID
```graphql
query {
  employee(id: "1") {
    id
    name
    email
    department
    salary
  }
}
```

### Filter by department
```graphql
query {
  employeesByDepartment(department: "Engineering") {
    id
    name
    email
    salary
  }
}
```

## Mutations

### Create employee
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

### Update employee (partial update)
```graphql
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
```

### Delete employee
```graphql
mutation {
  deleteEmployee(id: "1")
}
```

## Subscriptions

### Subscribe to employee updates
```graphql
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

> **Note**: Subscriptions require WebSocket support. Most GraphQL clients (like GraphiQL, Apollo Client) handle this automatically.

## Combined Example Workflow

1. **Create an employee**:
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
  }
}
```

2. **Query all employees**:
```graphql
query {
  employees {
    id
    name
    department
  }
}
```

3. **Update the employee**:
```graphql
mutation {
  updateEmployee(
    id: "1"
    salary: 80000.0
  ) {
    id
    name
    salary
  }
}
```

4. **Filter by department**:
```graphql
query {
  employeesByDepartment(department: "Sales") {
    id
    name
    salary
  }
}
```

5. **Delete the employee**:
```graphql
mutation {
  deleteEmployee(id: "1")
}
```
