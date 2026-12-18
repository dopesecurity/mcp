# Changelog

All notable changes to this project will be documented in this file.

## [0.3.0] - 2026-12-10

- Add tools to get, list (all, by policy, by group or user), create, update and
  delete global exceptions. Create and update are gated on
  `DOPE_ENABLE_MUTATIONS`; delete additionally requires
  `DOPE_ENABLE_DESTRUCTIVE`.
- The partner spec copy now includes the global exception routes.

## [0.2.2] - 2026-12-08

- Update `opentelemetry-api` to fix Dependabot alerts.

## [0.2.1] — 2026-11-02

- Update `certifi` to 2026.10.23 and require `certifi>=2026.10.23` directly.

## [0.2.0] — 2026-09-30

- Upgrade to `mcp` 2.x (`mcp>=2.2,<3`); requires `pydantic>=2.12`.

## [0.1.2] — 2026-10-05

- Fix Dependabot alerts.

## [0.1.1] — 2026-09-30

- Pin `mcp<2`. `mcp` 2.x removed `mcp.server.fastmcp`, so fresh `uvx`
  installs fail on startup with `ModuleNotFoundError`.

## [0.1.0] — 2026-05-29

Initial public release.
