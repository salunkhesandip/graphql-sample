"""FastAPI application with Strawberry GraphQL."""

from fastapi import FastAPI
from strawberry.fastapi import GraphQLRouter
from app.schema import schema

app = FastAPI(
    title="GraphQL Sample API",
    description="A sample employee management API using GraphQL",
    version="0.1.0",
)

# GraphQL endpoint
graphql_app = GraphQLRouter(schema)
app.include_router(graphql_app, prefix="/graphql")


@app.get("/")
def root():
    """Health check endpoint."""
    return {
        "message": "GraphQL Sample API",
        "graphql_endpoint": "/graphql",
        "graphiql": "http://127.0.0.1:8000/graphql (open in browser)",
    }
