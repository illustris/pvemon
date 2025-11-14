# PVEmon

PVEmon is a Prometheus exporter for Proxmox VE (PVE). Unlike `prometheus-pve-exporter`, this collects metrics **locally** from the host system instead of using the PVE API, providing more detailed and accurate metrics with lower overhead.

## Features

- **VM Metrics**: Collects detailed metrics about KVM virtual machines running on the local host
  - CPU usage (user, system, iowait)
  - Memory usage (RSS, VmSize, Hugetlb, etc.)
  - Disk I/O statistics and sizes
  - Network interface statistics and multiqueue configuration
  - Thread counts and context switches
- **Storage Metrics**: Exports storage pool information
  - Pool sizes and free space
  - Support for ZFS, Directory, NFS, and CephFS backends
- **Pool Organization**: Support for VM pool hierarchies with up to 3 levels
- **Performance**: Efficient caching with TTL and randomization to reduce overhead
- **Low Overhead**: Direct system calls instead of API requests

## Installation

### Building from Source

This project is packaged using Nix. To build a `.deb` package for your PVE servers:

```bash
nix build github:illustris/pvemon#deb
```

The resulting `.deb` file will be in `result/`.

### Installing the Package

Copy and install the `.deb` file on your Proxmox host:

```bash
sudo dpkg -i pvemon_*.deb
```

## Usage

### Basic Usage

Start the exporter with default settings:

```bash
pvemon
```

By default, PVEmon listens on port `9116` and binds to all interfaces (`0.0.0.0`).

### Command-Line Options

```bash
pvemon [OPTIONS]
```

**Network Options:**
- `--port PORT` - Port to listen on (default: 9116)
- `--host HOST` - Host address to bind to (default: 0.0.0.0)

**Collection Options:**
- `--collect-running-vms` - Enable VM metrics collection (default: enabled)
- `--no-collect-running-vms` - Disable VM metrics collection
- `--collect-storage` - Enable storage metrics collection (default: enabled)
- `--no-collect-storage` - Disable storage metrics collection

**Metrics Options:**
- `--metrics-prefix PREFIX` - Prefix for metric names (default: pve)

**QEMU Monitor Options:**
- `--qm-terminal-timeout SECONDS` - Timeout for QEMU monitor commands (default: 10)
- `--qm-max-ttl SECONDS` - Cache TTL for QEMU monitor data (default: 600)
- `--qm-rand SECONDS` - Randomization factor for cache expiry (default: 60)
- `--qm-monitor-defer-close` - Defer closing unresponsive monitors (default: enabled)
- `--no-qm-monitor-defer-close` - Don't defer closing unresponsive monitors

**Logging and Debugging:**
- `--loglevel LEVEL` - Set log level: DEBUG, INFO, WARNING, ERROR, CRITICAL (default: INFO)
- `--profile` - Run once with profiling enabled and exit

### Examples

**Listen on a specific port:**
```bash
pvemon --port 9117
```

**Collect only VM metrics (no storage):**
```bash
pvemon --no-collect-storage
```

**Enable debug logging:**
```bash
pvemon --loglevel DEBUG
```

**Custom metrics prefix:**
```bash
pvemon --metrics-prefix proxmox
```

**Run with profiling:**
```bash
pvemon --profile
```

## Prometheus Configuration

Add the following to your `prometheus.yml`:

```yaml
scrape_configs:
  - job_name: 'pvemon'
    static_configs:
      - targets: ['proxmox-host:9116']
        labels:
          instance: 'pve-node1'
```

For multiple Proxmox hosts:

```yaml
scrape_configs:
  - job_name: 'pvemon'
    static_configs:
      - targets:
        - 'pve-node1:9116'
        - 'pve-node2:9116'
        - 'pve-node3:9116'
```

## Exported Metrics

### VM Metrics

| Metric | Type | Description | Labels |
|--------|------|-------------|--------|
| `pve_kvm_cpu` | Gauge | CPU time in seconds | `id`, `mode` (user/system/iowait) |
| `pve_kvm_vcores` | Gauge | Number of vCPUs allocated | `id` |
| `pve_kvm_maxmem` | Gauge | Maximum memory allocated (bytes) | `id` |
| `pve_kvm_memory_percent` | Gauge | Percentage of host memory used | `id` |
| `pve_kvm_memory_extended` | Gauge | Detailed memory metrics | `id`, `type` |
| `pve_kvm_threads` | Gauge | Number of threads | `id` |
| `pve_kvm_io_read_count` | Gauge | Number of read syscalls | `id` |
| `pve_kvm_io_read_bytes` | Gauge | Bytes read from disk | `id` |
| `pve_kvm_io_write_count` | Gauge | Number of write syscalls | `id` |
| `pve_kvm_io_write_bytes` | Gauge | Bytes written to disk | `id` |
| `pve_kvm_ctx_switches` | Gauge | Context switches | `id`, `type` (voluntary/involuntary) |
| `pve_kvm_nic_queues` | Gauge | Network multiqueue configuration | `id`, `ifname` |
| `pve_kvm_nic_*` | Gauge | Network interface statistics | `id`, `ifname` |
| `pve_kvm_disk_size` | Gauge | Virtual disk size (bytes) | `id`, `disk_name` |
| `pve_kvm` | Info | VM metadata | `id`, `name`, `cpu`, `pool`, etc. |

### Storage Metrics

| Metric | Type | Description | Labels |
|--------|------|-------------|--------|
| `pve_node_storage_size` | Gauge | Total storage pool size (bytes) | `name`, `type` |
| `pve_node_storage_free` | Gauge | Free space in pool (bytes) | `name`, `type` |
| `pve_node_storage` | Info | Storage pool configuration | Various |

## Pool Organization

PVEmon supports VM pool hierarchies defined in `/etc/pve/user.cfg`. Pools can be nested up to 3 levels using `/` as a separator:

```
pool:production::Production VMs:100,101
pool:development/backend::Backend Dev:200,201
pool:development/frontend::Frontend Dev:202,203
```

The exporter adds the following labels to VM metrics:
- `pool` - Full pool path
- `pool_levels` - Number of levels in the pool hierarchy
- `pool1`, `pool2`, `pool3` - Individual pool levels

## Supported Storage Backends

- **ZFS** (zfspool) - Full support with accurate size reporting via `zpool` command
- **Directory** (dir) - Full support
- **NFS** (nfs) - Full support
- **CephFS** (cephfs) - Full support
- **LVM thin** (lvmthin) - Planned
- **RBD** (rbd) - Planned

## Troubleshooting

### Port Already in Use

If port 9116 is already in use, specify a different port:
```bash
pvemon --port 9117
```

### Permission Errors

PVEmon requires access to:
- `/proc` - For process information
- `/sys` - For network and disk statistics
- `/etc/pve/` - For VM configurations and pool info
- QEMU monitor sockets

Run as root or with appropriate permissions.

### High Memory Usage

Adjust cache settings to reduce memory:
```bash
pvemon --qm-max-ttl 300 --qm-rand 30
```

### Debugging

Enable debug logging to see detailed operation:
```bash
pvemon --loglevel DEBUG
```

## Architecture

PVEmon is structured as follows:

- **pvemon** - Main module with metric collection and HTTP server
- **pvecommon** - QEMU monitor interaction and caching
- **qmblock** - Disk information extraction
- **pvestorage** - Storage pool metrics
- **config** - Configuration management

## Limitations

- LXC container support is planned but not yet implemented
- Some storage types (lvmthin, rbd) are not fully supported yet
- Requires local access to the Proxmox host (cannot run remotely)

## Testing

Run the test suite:

```bash
python -m unittest discover tests
```

See `tests/README.md` for more information.

## Contributing

Contributions are welcome! Please ensure:
- Code follows existing style
- Tests are added for new functionality
- Documentation is updated

## License

MIT License - Copyright 2024 Harikrishnan R
