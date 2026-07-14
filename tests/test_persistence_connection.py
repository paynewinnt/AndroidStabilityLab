from __future__ import annotations

from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import MagicMock, patch

from stability.infrastructure.persistence.connection import DatabaseConnectionManager


class DatabaseConnectionManagerTest(unittest.TestCase):
    def test_test_connection_disposes_engine_after_failure(self) -> None:
        with TemporaryDirectory() as temp_dir:
            manager = DatabaseConnectionManager(config_file=str(Path(temp_dir) / "config" / "database.json"))
            test_engine = MagicMock()
            test_engine.connect.side_effect = RuntimeError("connection failed")

            with patch(
                "stability.infrastructure.persistence.connection.create_engine",
                return_value=test_engine,
            ):
                success, message = manager.test_connection()

        self.assertFalse(success)
        self.assertIn("connection failed", message)
        test_engine.dispose.assert_called_once_with()

    def test_connect_prewarms_connection_pool_once(self) -> None:
        with TemporaryDirectory() as temp_dir:
            manager = DatabaseConnectionManager(config_file=str(Path(temp_dir) / "config" / "database.json"))
            manager.config["sqlite_path"] = str(Path(temp_dir) / "data" / "stability.db")
            try:
                self.assertTrue(manager.connect())
                self.assertIsNotNone(manager.connection_pool)
                self.assertEqual(manager.connection_pool.pool.qsize(), 5)
            finally:
                manager.disconnect()

    def test_disconnect_flushes_pending_batch_before_closing_pool(self) -> None:
        with TemporaryDirectory() as temp_dir:
            manager = DatabaseConnectionManager(config_file=str(Path(temp_dir) / "config" / "database.json"))
            connection_pool = MagicMock()
            manager.connection_pool = connection_pool
            pending_item = {"table": "system_performance", "data": {"cpu_percent": 12.5}}
            manager.batch_queue.put(pending_item)

            with patch.object(manager, "_flush_batch") as flush_batch:
                manager.disconnect()

        flush_batch.assert_called_once_with([pending_item])
        connection_pool.close_all.assert_called_once_with()


if __name__ == "__main__":
    unittest.main()
