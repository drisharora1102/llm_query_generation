"""Neo4j execution client for Cypher evaluation."""

from __future__ import annotations

import os
import time
from typing import Any, Dict, Optional

from neo4j import GraphDatabase, Query


class Neo4jClient:
    def __init__(self, uri: str, user: str, password: str, database: Optional[str] = None) -> None:
        self.uri = uri
        self.user = user
        self.password = password
        self.database = database
        self.driver = GraphDatabase.driver(uri, auth=(user, password))

    @classmethod
    def from_env(cls, database: Optional[str] = None) -> "Neo4jClient":
        uri = os.getenv("NEO4J_URI", "bolt://localhost:7687")
        user = os.getenv("NEO4J_USER", "neo4j")
        password = os.getenv("NEO4J_PASSWORD")
        db = database or os.getenv("NEO4J_DATABASE")
        if not password:
            raise ValueError("NEO4J_PASSWORD is required")
        return cls(uri=uri, user=user, password=password, database=db)

    def execute(self, cypher: str, params: Optional[Dict[str, Any]], timeout_ms: int) -> Dict[str, Any]:
        started = time.perf_counter()
        try:
            query = Query(cypher, timeout=max(timeout_ms, 1) / 1000.0)
            with self.driver.session(database=self.database) as session:
                result = session.run(query, parameters=params or {})
                rows = [record.data() for record in result]

            latency_ms = int((time.perf_counter() - started) * 1000)
            return {"rows": rows, "latency_ms": latency_ms, "error": None}
        except Exception as exc:  # pragma: no cover - runtime DB errors are expected during eval.
            latency_ms = int((time.perf_counter() - started) * 1000)
            return {"rows": [], "latency_ms": latency_ms, "error": str(exc)}

    def close(self) -> None:
        self.driver.close()

    def __enter__(self) -> "Neo4jClient":
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        self.close()
