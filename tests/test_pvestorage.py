"""
Unit tests for pvestorage module.
"""

import unittest
from unittest.mock import patch, mock_open, MagicMock
import sys
import os

# Add src to path for imports
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

import pvestorage


class TestSanitizeKey(unittest.TestCase):
    """Test the sanitize_key lambda function."""

    def test_sanitize_valid_key(self):
        """Test that valid keys are not modified."""
        result = pvestorage.sanitize_key('valid_key_123')
        self.assertEqual(result, 'valid_key_123')

    def test_sanitize_hyphens(self):
        """Test that hyphens are replaced with underscores."""
        result = pvestorage.sanitize_key('storage-name')
        self.assertEqual(result, 'storage_name')

    def test_sanitize_special_chars(self):
        """Test that special characters are replaced."""
        result = pvestorage.sanitize_key('storage@host:path')
        self.assertEqual(result, 'storage_host_path')


class TestParseStorageCfg(unittest.TestCase):
    """Test the parse_storage_cfg function."""

    def test_parse_simple_storage(self):
        """Test parsing simple storage configuration."""
        mock_config = """dir: local
        path /var/lib/vz
        content iso,backup

zfspool: zfs-pool
        pool rpool/data
        content rootdir,images"""

        with patch('os.path.exists', return_value=True):
            with patch('os.path.getmtime', return_value=1234567890):
                with patch('builtins.open', mock_open(read_data=mock_config)):
                    storages = pvestorage.parse_storage_cfg('/test/path')

        self.assertEqual(len(storages), 2)

        # Check first storage
        self.assertEqual(storages[0]['type'], 'dir')
        self.assertEqual(storages[0]['name'], 'local')
        self.assertEqual(storages[0]['path'], '/var/lib/vz')

        # Check second storage
        self.assertEqual(storages[1]['type'], 'zfspool')
        self.assertEqual(storages[1]['name'], 'zfs_pool')
        self.assertEqual(storages[1]['pool'], 'rpool/data')

    def test_parse_boolean_flags(self):
        """Test parsing boolean flags without values."""
        mock_config = """dir: backup
        path /mnt/backup
        shared
        is_mountpoint 1"""

        with patch('os.path.exists', return_value=True):
            with patch('os.path.getmtime', return_value=1234567890):
                with patch('builtins.open', mock_open(read_data=mock_config)):
                    storages = pvestorage.parse_storage_cfg('/test/path')

        self.assertEqual(storages[0]['shared'], True)
        self.assertEqual(storages[0]['is_mountpoint'], '1')

    def test_cache_invalidation_on_mtime_change(self):
        """Test that cache is invalidated when file is modified."""
        mock_config1 = "dir: local\n        path /var/lib/vz"
        mock_config2 = "dir: local\n        path /new/path"

        with patch('os.path.exists', return_value=True):
            # First call with mtime 100
            with patch('os.path.getmtime', return_value=100):
                with patch('builtins.open', mock_open(read_data=mock_config1)):
                    storages1 = pvestorage.parse_storage_cfg('/test/path')

            # Second call with mtime 200 (file changed)
            with patch('os.path.getmtime', return_value=200):
                with patch('builtins.open', mock_open(read_data=mock_config2)):
                    storages2 = pvestorage.parse_storage_cfg('/test/path')

        # Should re-parse and get new path
        self.assertEqual(storages1[0]['path'], '/var/lib/vz')
        self.assertEqual(storages2[0]['path'], '/new/path')

    def test_skip_comments_and_empty_lines(self):
        """Test that comments and empty lines are ignored."""
        mock_config = """# This is a comment

dir: local
        # Another comment
        path /var/lib/vz

        content iso"""

        with patch('os.path.exists', return_value=True):
            with patch('os.path.getmtime', return_value=1234567890):
                with patch('builtins.open', mock_open(read_data=mock_config)):
                    storages = pvestorage.parse_storage_cfg('/test/path')

        self.assertEqual(len(storages), 1)
        self.assertEqual(storages[0]['content'], 'iso')


if __name__ == '__main__':
    unittest.main()
