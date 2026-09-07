from concurrent.futures import ThreadPoolExecutor
from types import SimpleNamespace
import unittest
from unittest.mock import Mock

from stability.app.run_execution_service import RunExecutionService
from stability.infrastructure.command_runner import CommandResult


class RunStopSafetyTest(unittest.TestCase):
    def build_service(self, statuses):
        instances = [
            SimpleNamespace(
                instance_id=f"instance-{i}",
                device_id=f"device-{i}",
                instance_status=status,
            )
            for i, status in enumerate(statuses)
        ]
        run = SimpleNamespace(
            run_id="run-1",
            task_definition_id="task-1",
            target_device_ids=[item.device_id for item in instances]
            + ["unrelated-device"],
        )
        task = SimpleNamespace(template_type="monkey", target_app="com.example.fixture")
        commands = Mock()
        commands.run.return_value = CommandResult(0)
        scenario = Mock()
        scenario.stop_active_processes.return_value = []

        def cancel(task, run, instance, **kwargs):
            instance.instance_status = "cancelled"

        service = RunExecutionService(
            task_repository=SimpleNamespace(get=lambda _: task),
            run_repository=SimpleNamespace(get=lambda _: run),
            instance_repository=SimpleNamespace(list_by_run=lambda _: instances),
            execution_service=SimpleNamespace(cancel_instance=cancel),
            scenario_runners={"monkey": scenario},
            host_command_runner=commands,
        )
        return service, commands, scenario

    def test_terminal_and_pending_runs_never_send_device_cleanup(self):
        for status in ("success", "failed", "cancelled", "precheck_failed", "pending"):
            with self.subTest(status=status):
                service, commands, scenario = self.build_service([status])
                result = service.stop_run("run-1")
                commands.run.assert_not_called()
                scenario.stop_active_processes.assert_not_called()
                self.assertEqual(
                    result.stopped_instance_count, int(status == "pending")
                )

    def test_mixed_run_only_cleans_active_instance_devices(self):
        service, commands, scenario = self.build_service(
            ["success", "running", "pending"]
        )
        service.stop_run("run-1")
        self.assertEqual(
            {call.args[0][2] for call in commands.run.call_args_list}, {"device-1"}
        )
        self.assertEqual(
            scenario.stop_active_processes.call_args.kwargs["device_ids"], ["device-1"]
        )
        service.stop_run("run-1")
        self.assertEqual(commands.run.call_count, 4)

    def test_concurrent_stop_only_cleans_once(self):
        service, commands, scenario = self.build_service(["running"])
        with ThreadPoolExecutor(max_workers=2) as executor:
            results = list(executor.map(service.stop_run, ["run-1", "run-1"]))
        self.assertEqual(sum(item.stopped_instance_count for item in results), 1)
        self.assertEqual(commands.run.call_count, 4)
        scenario.stop_active_processes.assert_called_once()

    def test_missing_device_id_cannot_trigger_global_scenario_cleanup(self):
        service, commands, scenario = self.build_service(["running"])
        service._instance_repository.list_by_run("run-1")[0].device_id = ""
        service.stop_run("run-1")
        commands.run.assert_not_called()
        scenario.stop_active_processes.assert_not_called()
