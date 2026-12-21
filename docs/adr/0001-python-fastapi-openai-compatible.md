# ADR 0001: Python, FastAPI, and the OpenAI API shape

- **Status**: accepted
- **Date**: 2026-12-18

## Context

The gateway must be easy to read and contribute to, and work with existing clients.

## Decision

Use Python with FastAPI and pydantic. Expose the OpenAI chat-completions API so any OpenAI SDK works by changing `base_url`. Forward unknown request fields unchanged.

## Alternatives considered

- Go: faster and a single binary, but a higher bar for contributors who work with LLM tooling in Python.
- Own request format: simpler internally, but every client would need an adapter.

## Consequences

Clients need no changes. Throughput is bounded by Python's async I/O, which is enough for a proxy where model latency dominates.