# Changelog

All notable changes to PVEmon will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added
- Comprehensive unit test suite with 80+ tests covering core functionality
- Input validation for all CLI arguments (port range, timeouts, metrics prefix)
- Custom exception classes for better error handling (QMMonitorError, ProcessCleanupError, DiskSizeError)
- Detailed error logging throughout the codebase
- Configuration module to replace builtins hack
- Comprehensive README with usage examples, metrics reference, and troubleshooting guide
- Tests documentation in tests/README.md
- This CHANGELOG file to track version history

### Changed
- Boolean CLI flags now use proper argparse actions instead of string comparisons
- CLI flags: `--collect-running-vms`, `--collect-storage`, `--profile`, `--qm-monitor-defer-close`
- Added `--no-*` variants for disabling features
- Cache key generation now uses efficient hashing instead of string concatenation
- Improved error handling with specific exception types instead of generic exceptions
- Better logging with appropriate log levels (debug, warning, error)

### Fixed
- Duplicate disk_size call bug that caused unnecessary performance overhead
- Production assertion in parse_mem() replaced with proper validation
- Error handling in read_interface_stats() now catches specific exceptions
- Error handling in get_disk_size() returns None on error instead of crashing
- Missing error handling in QEMU monitor interactions

### Removed
- Deprecated `--interval` CLI option that did nothing
- `builtins.cli_args` global state hack
- DEFAULT_INTERVAL unused constant
- Bare except clauses replaced with specific exception handling

### Security
- Input validation prevents invalid port numbers, negative timeouts
- Metrics prefix validated against Prometheus naming requirements

## [1.3.3] - 2024-XX-XX

### Added
- Host binding option

### Changed
- Bumped version to 1.3.3

## [1.3.2] - 2024-XX-XX

### Added
- Accurate ZFS pool size measurement using `zpool` command

### Changed
- Bumped version to 1.3.2

## [1.3.1] - 2024-XX-XX

### Fixed
- Storage config parsing for boolean values

## [1.3.0] - 2024-XX-XX

### Added
- VM pool information and hierarchical labeling
- Support for pool hierarchies up to 3 levels

## [1.2.0] - 2024-XX-XX

### Added
- Storage metrics collection

## [1.1.6] - 2024-XX-XX

### Fixed
- Crash during VM migrations

---

[Unreleased]: https://github.com/illustris/pvemon/compare/v1.3.3...HEAD
[1.3.3]: https://github.com/illustris/pvemon/releases/tag/v1.3.3
[1.3.2]: https://github.com/illustris/pvemon/releases/tag/v1.3.2
[1.3.1]: https://github.com/illustris/pvemon/releases/tag/v1.3.1
[1.3.0]: https://github.com/illustris/pvemon/releases/tag/v1.3.0
[1.2.0]: https://github.com/illustris/pvemon/releases/tag/v1.2.0
[1.1.6]: https://github.com/illustris/pvemon/releases/tag/v1.1.6
