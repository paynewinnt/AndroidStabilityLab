from concurrent.futures import ProcessPoolExecutor
import json
import multiprocessing
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from stability.infrastructure.file_io import FileLock, atomic_write_json


def increment(path):
    path = Path(path)
    for _ in range(10):
        with FileLock(path.with_suffix(".lock")):
            current = json.loads(path.read_text())
            atomic_write_json(path, current + 1)


class FileIOTest(unittest.TestCase):
    def test_lock_prevents_cross_process_lost_updates(self):
        with TemporaryDirectory() as root:
            path = Path(root) / "counter.json"
            atomic_write_json(path, 0)
            with ProcessPoolExecutor(
                max_workers=3, mp_context=multiprocessing.get_context("spawn")
            ) as executor:
                list(executor.map(increment, [str(path)] * 3))
            self.assertEqual(json.loads(path.read_text()), 30)

    def test_failed_replace_keeps_original_and_removes_temporary_file(self):
        with TemporaryDirectory() as root:
            path = Path(root) / "state.json"
            atomic_write_json(path, {"original": True})
            with patch(
                "stability.infrastructure.file_io.os.replace",
                side_effect=OSError("disk error"),
            ):
                with self.assertRaises(OSError):
                    atomic_write_json(path, {"original": False})
            self.assertEqual(json.loads(path.read_text()), {"original": True})
            self.assertEqual(list(Path(root).iterdir()), [path])
