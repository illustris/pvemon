"""
Unit tests for pvemon module.
"""

import unittest
from unittest.mock import patch, mock_open, MagicMock
import sys
import os

# Add src to path for imports
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

# Mock config before importing pvemon
sys.modules['config'] = MagicMock()

import pvemon


class TestParseMem(unittest.TestCase):
    """Test the parse_mem function."""

    def test_parse_simple_numeric_memory(self):
        """Test parsing simple numeric memory specification."""
        cmdline = ['-m', '4096', '-name', 'test']
        result = pvemon.parse_mem(cmdline)
        self.assertEqual(result, 4096 * 1024)

    def test_parse_numa_memory(self):
        """Test parsing NUMA memory specification."""
        cmdline = [
            '-object', 'memory-backend-ram,size=2048M,id=ram-node0',
            '-object', 'memory-backend-ram,size=2048M,id=ram-node1',
            '-m', 'size=4096,slots=255,maxmem=8192M'
        ]
        result = pvemon.parse_mem(cmdline)
        # Should sum up the memory-backend-ram sizes: 2048 + 2048 = 4096MB = 4096 * 1024 bytes
        self.assertEqual(result, 4096 * 1024)

    def test_parse_single_numa_node(self):
        """Test parsing single NUMA node."""
        cmdline = [
            '-object', 'memory-backend-ram,size=8192M,id=ram-node0',
            '-m', 'size=8192,slots=255'
        ]
        result = pvemon.parse_mem(cmdline)
        self.assertEqual(result, 8192 * 1024)


class TestFlagToLabelValue(unittest.TestCase):
    """Test the flag_to_label_value function."""

    def test_extract_simple_flag(self):
        """Test extracting a simple flag value."""
        cmdline = ['-id', '100', '-name', 'test-vm']
        result = pvemon.flag_to_label_value(cmdline, '-id')
        self.assertEqual(result, '100')

    def test_extract_flag_with_comma(self):
        """Test that comma-separated values are split."""
        cmdline = ['-cpu', 'host,flags=+aes', '-name', 'test']
        result = pvemon.flag_to_label_value(cmdline, '-cpu')
        self.assertEqual(result, 'host')

    def test_missing_flag_returns_unknown(self):
        """Test that missing flag returns 'unknown'."""
        cmdline = ['-name', 'test-vm']
        result = pvemon.flag_to_label_value(cmdline, '-id')
        self.assertEqual(result, 'unknown')


class TestGetMemoryInfo(unittest.TestCase):
    """Test the get_memory_info function."""

    def test_parse_proc_status(self):
        """Test parsing /proc/[pid]/status file."""
        mock_status = """Name:   qemu-system-x86
VmPeak:  8388608 kB
VmSize:  8388608 kB
VmLck:         0 kB
VmRSS:   4194304 kB
RssAnon: 4194304 kB
VmData:  6291456 kB
Hugetlb:       0 kB"""

        with patch('builtins.open', mock_open(read_data=mock_status)):
            result = pvemon.get_memory_info(12345)

        # Values should be converted from kB to bytes
        self.assertEqual(result['vmsize'], 8388608 * 1024)
        self.assertEqual(result['vmrss'], 4194304 * 1024)
        self.assertEqual(result['vmdata'], 6291456 * 1024)
        self.assertEqual(result['hugetlb'], 0)


class TestGetPoolInfo(unittest.TestCase):
    """Test the get_pool_info function."""

    def test_parse_pool_config(self):
        """Test parsing pool configuration file."""
        mock_config = """user:root@pam:1:0:::root@example.com:::
pool:production::production VMs:100,101,102
pool:development/backend::backend dev VMs:200,201
pool:development/frontend::frontend dev VMs:202"""

        with patch('os.path.getmtime', return_value=1234567890):
            with patch('builtins.open', mock_open(read_data=mock_config)):
                vm_pool_map, pools = pvemon.get_pool_info()

        # Check VM mappings
        self.assertEqual(vm_pool_map['100'], 'production')
        self.assertEqual(vm_pool_map['101'], 'production')
        self.assertEqual(vm_pool_map['200'], 'development/backend')
        self.assertEqual(vm_pool_map['202'], 'development/frontend')

        # Check pool hierarchy
        self.assertEqual(pools['production']['level_count'], 1)
        self.assertEqual(pools['production']['level1'], 'production')
        self.assertEqual(pools['development/backend']['level_count'], 2)
        self.assertEqual(pools['development/backend']['level1'], 'development')
        self.assertEqual(pools['development/backend']['level2'], 'backend')

    def test_cache_based_on_mtime(self):
        """Test that pool info is cached based on file modification time."""
        mock_config = "pool:test::test:100"

        with patch('os.path.getmtime', return_value=1234567890):
            with patch('builtins.open', mock_open(read_data=mock_config)):
                # First call
                vm_pool_map1, pools1 = pvemon.get_pool_info()
                # Second call with same mtime should return cached data
                vm_pool_map2, pools2 = pvemon.get_pool_info()

        # Should be the same cached objects
        self.assertIs(vm_pool_map1, vm_pool_map2)
        self.assertIs(pools1, pools2)


if __name__ == '__main__':
    unittest.main()
