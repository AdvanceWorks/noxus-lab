# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added
- `OpenAIClassify` node: single-label classifier (text + newline-
  separated label list → chosen label). Snaps the model reply to the
  closest declared label, with optional fallback.
- GitHub Actions CI: ruff + pytest on Python 3.11 and 3.12, sdist
  build artifact.

## [0.1.0] - 2026-05-27

### Added
- Initial scaffold: `OpenAIChat` node + `OpenAIIntegration` with an
  `api_key` credential.
- Offline test suite covering manifest generation and node execution
  against a stubbed OpenAI client.
