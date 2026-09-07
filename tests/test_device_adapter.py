from __future__ import annotations

import unittest

from stability.app.device_service import DeviceService
from stability.domain import Device, DeviceAvailabilityState, DeviceConnectionState
from stability.domain.errors import AppError
from stability.infrastructure.command_runner import CommandResult
from stability.infrastructure.device_adapter import ADBCollectorDeviceAdapter
from stability.repositories import InMemoryDeviceRepository


class _QueuedCommandRunner:
    def __init__(self, results: list[CommandResult]) -> None:
        self._results = list(results)
        self.commands: list[list[str]] = []

    def run(self, command, *, timeout_seconds=None, timeout=None):
        del timeout_seconds, timeout
        self.commands.append(list(command))
        return self._results.pop(0)


class ADBCollectorDeviceAdapterTest(unittest.TestCase):
    def test_failed_scan_preserves_registered_device_and_reports_error(self) -> None:
        for command_result in (
            CommandResult(127, stderr="adb not found"),
            CommandResult(None, timed_out=True),
            CommandResult(0, stdout=""),
        ):
            with self.subTest(result=command_result):
                repository = InMemoryDeviceRepository()
                device = repository.add(Device(
                    device_id="device-1", serial="device-1",
                    connection_state=DeviceConnectionState.ONLINE,
                    availability_state=DeviceAvailabilityState.RUNNING,
                    current_instance_id="instance-1",
                ))
                runner = _QueuedCommandRunner([command_result])
                service = DeviceService(repository, ADBCollectorDeviceAdapter(command_runner=runner))
                with self.assertRaises(AppError) as caught:
                    service.refresh_devices()
                self.assertEqual(caught.exception.http_status, 503)
                self.assertEqual(device.connection_state, DeviceConnectionState.ONLINE)
                self.assertEqual(device.availability_state, DeviceAvailabilityState.RUNNING)
                self.assertEqual(runner.commands, [["adb", "devices", "-l"]])

    def test_successful_empty_scan_can_mark_missing_devices_offline(self) -> None:
        repository = InMemoryDeviceRepository()
        device = repository.add(Device(device_id="device-1", serial="device-1", connection_state=DeviceConnectionState.ONLINE))
        runner = _QueuedCommandRunner([CommandResult(0, stdout="List of devices attached\n\n")])
        result = DeviceService(repository, ADBCollectorDeviceAdapter(command_runner=runner)).sync_devices()
        self.assertEqual(len(result.marked_offline), 1)
        self.assertEqual(device.connection_state, DeviceConnectionState.OFFLINE)

    def test_restart_adb_server_kills_then_starts_daemon(self) -> None:
        runner = _QueuedCommandRunner(
            [
                CommandResult(returncode=0),
                CommandResult(returncode=0, stderr="* daemon started successfully"),
            ]
        )
        adapter = ADBCollectorDeviceAdapter(command_runner=runner)

        result = adapter.restart_adb_server()

        self.assertEqual(
            runner.commands, [["adb", "kill-server"], ["adb", "start-server"]]
        )
        self.assertTrue(result["attempted"])
        self.assertTrue(result["success"])
        self.assertEqual(result["kill_returncode"], 0)
        self.assertEqual(result["start_returncode"], 0)


if __name__ == "__main__":
    unittest.main()
