"""
Unit tests for qmblock module.
"""

import unittest
from unittest.mock import patch, MagicMock
import json
import sys
import os

# Add src to path for imports
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

# Mock pvecommon before importing qmblock
sys.modules['pvecommon'] = MagicMock()

import qmblock


class TestHandleJsonPath(unittest.TestCase):
    """Test the handle_json_path function."""

    def test_parse_json_host_device(self):
        """Test parsing JSON path with host_device driver."""
        json_data = {
            "driver": "raw",
            "file": {
                "driver": "host_device",
                "filename": "/dev/sda"
            }
        }
        json_path = "json:" + json.dumps(json_data)
        result = qmblock.handle_json_path(json_path)
        self.assertEqual(result, "/dev/sda")

    def test_parse_nested_json(self):
        """Test parsing deeply nested JSON structure."""
        json_data = {
            "driver": "qcow2",
            "file": {
                "driver": "file",
                "filename": {
                    "driver": "host_device",
                    "filename": "/dev/zvol/pool/disk"
                }
            }
        }
        json_path = "json:" + json.dumps(json_data)
        result = qmblock.handle_json_path(json_path)
        self.assertEqual(result, "/dev/zvol/pool/disk")

    def test_missing_host_device_raises_error(self):
        """Test that missing host_device driver raises ValueError."""
        json_data = {
            "driver": "raw",
            "file": {
                "driver": "file"
            }
        }
        json_path = "json:" + json.dumps(json_data)
        with self.assertRaises(ValueError):
            qmblock.handle_json_path(json_path)


class TestGetDevice(unittest.TestCase):
    """Test the get_device function."""

    def test_get_device_from_symlink(self):
        """Test extracting device name from symlink."""
        with patch('os.readlink', return_value='/dev/dm-5'):
            result = qmblock.get_device('/dev/zvol/pool/disk')
        self.assertEqual(result, 'dm-5')

    def test_get_device_with_full_path(self):
        """Test extracting device from full path."""
        with patch('os.readlink', return_value='/sys/devices/virtual/block/dm-10'):
            result = qmblock.get_device('/dev/rbd0')
        self.assertEqual(result, 'dm-10')

    def test_get_device_os_error_returns_none(self):
        """Test that OSError returns None."""
        with patch('os.readlink', side_effect=OSError()):
            result = qmblock.get_device('/dev/nonexistent')
        self.assertIsNone(result)


class TestExtractDiskInfoFromMonitor(unittest.TestCase):
    """Test the extract_disk_info_from_monitor function."""

    def test_parse_zvol_disk(self):
        """Test parsing ZFS zvol disk info."""
        mock_output = """drive-scsi0 (#block100): /dev/zvol/rpool/vm-100-disk-0 (host_device, read-only)
    Attached to:      /machine/peripheral/scsi0/scsi.0/legacy[0]
    Cache mode:       writeback, direct
    Detect zeroes:    on"""

        mock_qm_term_cmd = MagicMock(return_value=mock_output)
        with patch('pvecommon.qm_term_cmd', mock_qm_term_cmd):
            with patch('os.readlink', return_value='dm-5'):
                result = qmblock.extract_disk_info_from_monitor('100')

        self.assertIn('scsi0', result)
        disk = result['scsi0']
        self.assertEqual(disk['disk_type'], 'zvol')
        self.assertEqual(disk['pool'], 'rpool')
        self.assertEqual(disk['vol_name'], 'vm-100-disk-0')
        self.assertEqual(disk['device'], 'dm-5')
        self.assertEqual(disk['read_only'], 'true')
        self.assertEqual(disk['cache_mode_writeback'], 'true')
        self.assertEqual(disk['cache_mode_direct'], 'true')
        self.assertEqual(disk['detect_zeroes'], 'on')

    def test_parse_rbd_disk(self):
        """Test parsing RBD (Ceph) disk info."""
        mock_output = """drive-scsi0 (#block100): /dev/rbd-pve/cluster1/pool1/vm-100-disk-0 (host_device)
    Attached to:      /machine/peripheral/scsi0/scsi.0/legacy[0]"""

        mock_qm_term_cmd = MagicMock(return_value=mock_output)
        with patch('pvecommon.qm_term_cmd', mock_qm_term_cmd):
            with patch('os.readlink', return_value='rbd0'):
                result = qmblock.extract_disk_info_from_monitor('100')

        disk = result['scsi0']
        self.assertEqual(disk['disk_type'], 'rbd')
        self.assertEqual(disk['cluster_id'], 'cluster1')
        self.assertEqual(disk['pool'], 'pool1')
        self.assertEqual(disk['vol_name'], 'vm-100-disk-0')

    def test_parse_lvm_disk(self):
        """Test parsing LVM disk info."""
        mock_output = """drive-scsi0 (#block100): /dev/vg-storage/vm-100-disk-0 (host_device)
    Attached to:      scsi0-0-0-0"""

        mock_qm_term_cmd = MagicMock(return_value=mock_output)
        with patch('pvecommon.qm_term_cmd', mock_qm_term_cmd):
            with patch('os.readlink', return_value='dm-10'):
                result = qmblock.extract_disk_info_from_monitor('100')

        disk = result['scsi0']
        self.assertEqual(disk['disk_type'], 'lvm')
        self.assertEqual(disk['vg_name'], 'vg-storage')
        self.assertEqual(disk['vol_name'], 'vm-100-disk-0')

    def test_skip_efidisk(self):
        """Test that efidisk entries are skipped."""
        mock_output = """drive-efidisk0 (#block100): /dev/zvol/rpool/vm-100-disk-1 (host_device)
    Attached to:      /machine/peripheral/pflash0"""

        mock_qm_term_cmd = MagicMock(return_value=mock_output)
        with patch('pvecommon.qm_term_cmd', mock_qm_term_cmd):
            result = qmblock.extract_disk_info_from_monitor('100')

        # efidisk should be skipped
        self.assertEqual(len(result), 0)


if __name__ == '__main__':
    unittest.main()
