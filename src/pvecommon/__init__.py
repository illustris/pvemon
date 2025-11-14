import time
import random
import pexpect
import logging
from functools import wraps
from hashlib import sha256
import json

from datetime import datetime, timedelta


class QMMonitorError(Exception):
    """Exception raised when QEMU monitor operations fail."""
    pass


class ProcessCleanupError(Exception):
    """Exception raised when child processes cannot be terminated."""
    pass


qm_monitor_defer_close = True
deferred_closing = []

global_qm_timeout = 10
qm_max_ttl = 600
qm_rand = 60

def _make_cache_key(args, kwargs):
    """
    Create a cache key from function arguments.
    Uses JSON serialization and SHA256 hashing for efficiency.
    """
    try:
        # Try to create a hashable key using tuple (fast path)
        # This works for simple immutable arguments
        key_parts = []
        for arg in args:
            if isinstance(arg, (str, int, float, bool, type(None))):
                key_parts.append(arg)
            else:
                # Fall back to JSON+hash for complex types
                key_data = json.dumps({'args': args, 'kwargs': kwargs}, sort_keys=True, default=str)
                return sha256(key_data.encode('utf-8')).hexdigest()

        # Add kwargs
        if kwargs:
            key_parts.append(tuple(sorted(kwargs.items())))

        return tuple(key_parts)
    except (TypeError, ValueError):
        # If all else fails, use JSON+hash
        key_data = json.dumps({'args': args, 'kwargs': kwargs}, sort_keys=True, default=str)
        return sha256(key_data.encode('utf-8')).hexdigest()


def ttl_cache_with_randomness(max_ttl, randomness_factor):
    cache = {}
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            # Create a key based on the args and kwargs
            key = _make_cache_key(args, kwargs)
            # Check if the key is in the cache and not expired
            if key in cache:
                result, timestamp = cache[key]
                elapsed_time = time.time() - timestamp
                if elapsed_time < max_ttl + random.uniform(-randomness_factor, randomness_factor):
                    return result
            # Call the actual function and store the result in cache
            result = func(*args, **kwargs)
            cache[key] = (result, time.time())
            return result

        def invalidate_cache(*args, **kwargs):
            key = _make_cache_key(args, kwargs)
            if key in cache:
                del cache[key]

        # Attach the invalidation function to the wrapper
        wrapper.invalidate_cache = invalidate_cache

        return wrapper
    return decorator

@ttl_cache_with_randomness(qm_max_ttl, qm_rand)
def qm_term_cmd(vm_id, cmd, timeout=global_qm_timeout): # TODO: ignore cmd timeout in cache key
    global deferred_closing
    try:
        child = pexpect.spawn(f'qm monitor {vm_id}')
    except (OSError, pexpect.exceptions.ExceptionPexpect) as e:
        raise QMMonitorError(f"Failed to spawn qm monitor for VM {vm_id}: {e}")

    try:
        try:
            child.expect('qm>', timeout=timeout)
            child.sendline(cmd)
            child.expect('qm>', timeout=timeout)
            raw_output = child.before.decode('utf-8').strip()
        except pexpect.TIMEOUT as e:
            raise QMMonitorError(f"Timeout waiting for qm monitor response for VM {vm_id}, cmd '{cmd}': {e}")
        except (UnicodeDecodeError, AttributeError) as e:
            raise QMMonitorError(f"Failed to decode qm monitor output for VM {vm_id}: {e}")
    finally:
        try:
            child.close()
        except pexpect.exceptions.ExceptionPexpect as e:
            if qm_monitor_defer_close:
                logging.warning(f"Failed to close qm monitor for VM {vm_id}, cmd '{cmd}'; deferring: {e}")
                deferred_closing.append((child, datetime.now()))

    if qm_monitor_defer_close:
        # Reattempt closing deferred child processes
        still_deferred = []
        for child, timestamp in deferred_closing:
            if datetime.now() - timestamp > timedelta(seconds=10):
                try:
                    child.close()
                except pexpect.exceptions.ExceptionPexpect:
                    still_deferred.append((child, timestamp))
            else:
                still_deferred.append((child, timestamp))

        deferred_closing = still_deferred

        if deferred_closing:
            raise ProcessCleanupError(
                f"Could not terminate {len(deferred_closing)} child process(es) after 10 seconds"
            )

    return raw_output
