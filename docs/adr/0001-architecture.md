# ADR 0001: Monorepo With Bounded Backend Modules

## Status

Accepted

## Context

The platform spans API routes, agent orchestration, async workers, frontend screens, infrastructure, and evaluation assets. Cross-cutting concerns such as RBAC, audit logging, and quality gates must remain consistent across workflows.

## Decision

Use a monorepo with bounded backend modules and explicit service interfaces. Keep agent implementations isolated behind typed input and output contracts.

## Consequences

- Shared contracts are easy to discover.
- CI can verify platform-level invariants in one place.
- Modules must avoid hidden dependencies and cross-layer imports.
