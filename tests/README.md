# PVEmon Tests

This directory contains unit tests for the PVEmon project.

## Running Tests

To run all tests:

```bash
python -m unittest discover tests
```

To run a specific test file:

```bash
python -m unittest tests.test_pvemon
```

To run a specific test class:

```bash
python -m unittest tests.test_pvemon.TestParseMem
```

To run with verbose output:

```bash
python -m unittest discover tests -v
```

## Test Coverage

- `test_pvemon.py`: Tests for the main pvemon module (parsing, pool info, memory info)
- `test_pvecommon.py`: Tests for the pvecommon module (caching)
- `test_pvestorage.py`: Tests for the pvestorage module (storage config parsing)
- `test_qmblock.py`: Tests for the qmblock module (disk info extraction)

## Notes

Some tests use mocking to avoid requiring actual Proxmox infrastructure.
The tests are designed to run in any Python environment without dependencies on Proxmox.
