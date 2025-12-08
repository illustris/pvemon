# CLAUDE.md - AI Assistant Guide for PVEmon

## Project Overview

PVEmon is a **Prometheus exporter for Proxmox VE (PVE)** that collects metrics locally from the host system instead of using the PVE API. This provides more accurate and detailed metrics by directly accessing system resources and the QEMU monitor.

- **Current Version**: 1.3.3
- **License**: MIT
- **Author**: Harikrishnan R (illustris)
- **Language**: Python 3
- **Packaging**: Nix flake with .deb output support

## Repository Structure

```
pvemon/
├── src/                        # Source code
│   ├── pvemon/__init__.py      # Main exporter entry point
│   ├── pvecommon/__init__.py   # Common utilities (qm terminal commands)
│   ├── pvestorage/__init__.py  # Storage metrics collection
│   ├── qmblock/__init__.py     # Disk/block device metrics
│   └── setup.py                # Python package setup
├── utils/
│   └── update-release.sh       # Version bump and release script
├── .github/workflows/
│   └── build_and_release.yml   # CI/CD for building .deb packages
├── flake.nix                   # Nix flake definition
├── flake.lock                  # Nix dependency lock file
├── README.md                   # User documentation
└── LICENSE                     # MIT License
```

## Architecture

### Core Modules

1. **`pvemon`** - Main module with HTTP server and metric collector
   - Starts Prometheus HTTP server on configurable port (default: 9116)
   - Implements `PVECollector` class that yields metrics for scraping
   - Collects KVM process metrics via `psutil`
   - Manages threading for concurrent metric collection

2. **`pvecommon`** - Shared utilities
   - `qm_term_cmd()`: Executes commands via `qm monitor` with caching
   - TTL-based cache with randomization to prevent thundering herd
   - Deferred closing mechanism for unresponsive monitor sessions

3. **`pvestorage`** - Storage metrics
   - Parses `/etc/pve/storage.cfg` for storage pool configuration
   - Collects size/free space for ZFS pools, directories, NFS, and CephFS
   - Uses `zpool list` for accurate ZFS metrics

4. **`qmblock`** - Block device metrics
   - Extracts disk info from QEMU monitor (`info block`)
   - Handles ZFS zvols, RBD, LVM, and qcow2 formats
   - Resolves symlinks to find actual device names

### Metrics Exposed

All metrics are prefixed with the configured prefix (default: `pve_`)

**KVM Metrics:**
- `kvm_cpu` - CPU time by mode (user/system/iowait)
- `kvm_vcores` - vCores allocated
- `kvm_maxmem` - Maximum memory allocated
- `kvm_memory_percent` - Host memory percentage
- `kvm_memory_extended` - Detailed memory metrics (VmRSS, VmHWM, etc.)
- `kvm_threads` - Thread count
- `kvm_io_*` - I/O statistics (read/write counts, bytes, chars)
- `kvm_ctx_switches` - Context switches (voluntary/involuntary)
- `kvm_nic_*` - Network interface statistics
- `kvm_disk_size` - Virtual disk sizes

**Storage Metrics:**
- `node_storage_size` - Storage pool total size
- `node_storage_free` - Storage pool free space
- `node_storage` (info) - Storage pool configuration

## Development Workflow

### Prerequisites

- **Nix** with flakes enabled (for building)
- **Python 3** with: pexpect, prometheus-client, psutil
- Access to a Proxmox VE host for testing

### Building

```bash
# Build the Python application
nix build

# Build .deb package for PVE servers
nix build .#deb

# Run the update-release helper
nix run .#updateRelease
```

### Running Locally

```bash
# From source (requires dependencies installed)
python -m pvemon --port 9116 --loglevel DEBUG

# After building
./result/bin/pvemon --help
```

### CLI Arguments

| Argument | Default | Description |
|----------|---------|-------------|
| `--port` | 9116 | HTTP server port |
| `--host` | 0.0.0.0 | Host address to bind |
| `--collect-running-vms` | true | Enable VM metrics |
| `--collect-storage` | true | Enable storage metrics |
| `--metrics-prefix` | pve | Prefix for metric names |
| `--loglevel` | INFO | Log level |
| `--profile` | false | Run profiler |
| `--qm-terminal-timeout` | 10 | Timeout for qm commands |
| `--qm-max-ttl` | 600 | Cache TTL for qm monitor data |
| `--qm-rand` | 60 | Cache TTL randomization factor |
| `--qm-monitor-defer-close` | true | Defer closing unresponsive sessions |

## Version Management

**Version is defined in two places (must stay in sync):**
1. `src/setup.py` - Line: `version = "X.Y.Z"`
2. `flake.nix` - Line: `version = "X.Y.Z";`

Use the helper script for version bumps:
```bash
./utils/update-release.sh
# Or via Nix:
nix run .#updateRelease
```

The script:
1. Prompts for new version
2. Updates both files
3. Shows diff for confirmation
4. Commits with message "Bump version to X.Y.Z"
5. Creates git tag vX.Y.Z
6. Optionally pushes to origin

## Release Process

1. Bump version using `update-release.sh`
2. Push commit and tag to origin
3. GitHub Actions automatically:
   - Builds the .deb package via Nix
   - Uploads it to the GitHub release

## Code Conventions

### Python Style
- No strict linting enforced
- Use logging module for debug/warning output
- Lambda functions used for simple transforms
- Global state accessed via `builtins.cli_args` hack

### Key Patterns

**Metric Collection:**
```python
# Gauges are defined with labels
gauge_settings = [
    ('metric_name', 'Description', ['label1', 'label2']),
]

# Create GaugeMetricFamily instances
gauge_dict[name] = GaugeMetricFamily(f"{prefix}_{name}", desc, labels=labels)

# Add metric values
gauge_dict[name].add_metric([label_values...], value)
```

**QM Monitor Commands:**
```python
# Cached command execution with TTL
raw_output = pvecommon.qm_term_cmd(vm_id, 'info block')
# Invalidate cache if needed
pvecommon.qm_term_cmd.invalidate_cache(vm_id, 'info block')
```

### Error Handling
- Use try/except around process iteration (NoSuchProcess, AccessDenied)
- Log warnings for non-fatal issues (missing files, permission errors)
- Skip VMs without config files (migration in progress)

## Important Files to Know

| File | Purpose |
|------|---------|
| `/etc/pve/storage.cfg` | Storage pool configuration |
| `/etc/pve/user.cfg` | Pool membership (VM to pool mapping) |
| `/etc/pve/qemu-server/{vmid}.conf` | VM configuration files |
| `/sys/class/net/*/statistics/` | Network interface stats |
| `/proc/{pid}/status` | Process memory details |

## Common Tasks for AI Assistants

### Adding a New Metric

1. Add to `gauge_settings` list in appropriate module
2. Create gauge in the collect function
3. Add metric value with appropriate labels
4. Yield the metric in the generator

### Supporting a New Storage Type

1. Add handler in `pvestorage.get_storage_size()`
2. Check storage type from parsed config
3. Return `{"total": bytes, "free": bytes}` dict

### Supporting a New Disk Type

1. Add detection logic in `qmblock.extract_disk_info_from_monitor()`
2. Set appropriate `disk_type` key
3. Extract pool/volume names as needed

## Testing

No automated test suite exists. Testing is done manually:

1. Run on a PVE host with VMs
2. Curl the metrics endpoint: `curl localhost:9116/metrics`
3. Verify metrics appear correctly
4. Check logs for errors

For profiling:
```bash
pvemon --profile true
```

## Known Limitations

- LXC container metrics not yet supported
- LVM thin provisioning metrics not implemented
- RBD storage size metrics not implemented
- EFI disk metrics skipped

## Dependencies

**Python packages:**
- `prometheus-client` - Prometheus metric exposition
- `pexpect` - For `qm monitor` interaction
- `psutil` - Process metrics collection

**System dependencies:**
- `qm` command (Proxmox VE)
- `zpool` command (for ZFS metrics)
