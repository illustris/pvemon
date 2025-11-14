"""
Configuration module for PVEmon.

This module holds the application configuration that is shared across
all modules, avoiding the need for global state hacks.
"""

class Config:
    """Application configuration container."""

    def __init__(self):
        # CLI arguments
        self.port = None
        self.host = None
        self.collect_running_vms = None
        self.collect_storage = None
        self.metrics_prefix = None
        self.loglevel = None
        self.profile = None
        self.qm_terminal_timeout = None
        self.qm_max_ttl = None
        self.qm_rand = None
        self.qm_monitor_defer_close = None

    @classmethod
    def from_args(cls, args):
        """Create a Config instance from parsed command-line arguments."""
        config = cls()
        config.port = args.port
        config.host = args.host
        config.collect_running_vms = args.collect_running_vms
        config.collect_storage = args.collect_storage
        config.metrics_prefix = args.metrics_prefix
        config.loglevel = args.loglevel
        config.profile = args.profile
        config.qm_terminal_timeout = args.qm_terminal_timeout
        config.qm_max_ttl = args.qm_max_ttl
        config.qm_rand = args.qm_rand
        config.qm_monitor_defer_close = args.qm_monitor_defer_close
        return config


# Global config instance (set by main())
_config = None


def get_config():
    """Get the global configuration instance."""
    if _config is None:
        raise RuntimeError("Configuration not initialized. Call set_config() first.")
    return _config


def set_config(config):
    """Set the global configuration instance."""
    global _config
    _config = config
