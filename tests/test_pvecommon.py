"""
Unit tests for pvecommon module.
"""

import unittest
from unittest.mock import patch, MagicMock
import time
import sys
import os

# Add src to path for imports
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

import pvecommon


class TestTTLCacheWithRandomness(unittest.TestCase):
    """Test the TTL cache with randomness decorator."""

    def test_cache_returns_same_result_within_ttl(self):
        """Test that cached function returns same result within TTL."""
        call_count = 0

        @pvecommon.ttl_cache_with_randomness(max_ttl=10, randomness_factor=0)
        def test_func(x):
            nonlocal call_count
            call_count += 1
            return x * 2

        # First call
        result1 = test_func(5)
        self.assertEqual(result1, 10)
        self.assertEqual(call_count, 1)

        # Second call should use cache
        result2 = test_func(5)
        self.assertEqual(result2, 10)
        self.assertEqual(call_count, 1)

    def test_cache_different_args(self):
        """Test that cache differentiates between different arguments."""
        call_count = 0

        @pvecommon.ttl_cache_with_randomness(max_ttl=10, randomness_factor=0)
        def test_func(x):
            nonlocal call_count
            call_count += 1
            return x * 2

        result1 = test_func(5)
        result2 = test_func(10)

        self.assertEqual(result1, 10)
        self.assertEqual(result2, 20)
        self.assertEqual(call_count, 2)

    def test_cache_invalidation(self):
        """Test manual cache invalidation."""
        call_count = 0

        @pvecommon.ttl_cache_with_randomness(max_ttl=10, randomness_factor=0)
        def test_func(x):
            nonlocal call_count
            call_count += 1
            return x * 2

        # First call
        result1 = test_func(5)
        self.assertEqual(call_count, 1)

        # Invalidate cache
        test_func.invalidate_cache(5)

        # Next call should re-execute
        result2 = test_func(5)
        self.assertEqual(call_count, 2)


if __name__ == '__main__':
    unittest.main()
