# Changelog

## 1.14.0 — work-in-progress checkpoint

Partial code published for continued development. Known issues: STATUS.md.

## 1.13.0 — work-in-progress checkpoint

Partial code published for continued development. Known issues: STATUS.md.

## 1.13.0 — memory retention workflow

### Added
- POST /memories API endpoint with append and replace modes
- Memory bank verification before memory creation
- Tag support and metadata storage on memory entries
- Pagination support for memory listing (page/page_size)
- Memory service layer with create and list_by_bank operations
- Memory model with bank_id foreign key, mode, tags, extra_data, created_at
- Targeted unit tests for memory retention workflow (5 tests passing)

### Changed
- Updated PLAN.md to reflect memory-retention as current round
- Updated feature-plan.json with memory-retention status
- Updated README with memory retention section

### Fixed
- Fixed `metadata` column name conflict with SQLAlchemy Declarative API
  - Renamed column from `metadata` to `extra_data` in Memory model
  - Added mapping in service layer to maintain `metadata` terminology in responses

## 1.12.0 — work-in-progress checkpoint

Partial code published for continued development. Known issues: STATUS.md.

## 1.11.0 — work-in-progress checkpoint

Partial code published for continued development. Known issues: STATUS.md.

## 1.10.0 — work-in-progress checkpoint

Partial code published for continued development. Known issues: STATUS.md.

## 1.9.0 — work-in-progress checkpoint

Partial code published for continued development. Known issues: STATUS.md.

## 1.8.0 — work-in-progress checkpoint

Partial code published for continued development. Known issues: STATUS.md.

## 1.7.0 — work-in-progress checkpoint

Partial code published for continued development. Known issues: STATUS.md.

## 1.6.0 — work-in-progress checkpoint

Partial code published for continued development. Known issues: STATUS.md.

## 1.5.0 — work-in-progress checkpoint

Partial code published for continued development. Known issues: STATUS.md.

## 1.4.0 — work-in-progress checkpoint

Partial code published for continued development. Known issues: STATUS.md.

### Fixed
- Fixed `updated_at` timestamp not being properly updated on memory bank updates
  - SQLite doesn't support `onupdate` with `server_default`, so manual timestamp update added in service layer
  - Added `updated_at = datetime.now(timezone.utc)` in `BankService.update()` method
  - Added regression test `test_update_bank_updates_timestamp` to verify timestamp changes on update

## 1.3.0 — work-in-progress checkpoint

Partial code published for continued development. Known issues: STATUS.md.

## 1.2.0 — work-in-progress checkpoint

Partial code published for continued development. Known issues: STATUS.md.

## 1.1.0 — work-in-progress checkpoint

Partial code published for continued development. Known issues: STATUS.md.

## 1.0.0 — work-in-progress checkpoint

Partial code published for continued development. Known issues: STATUS.md.

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).
