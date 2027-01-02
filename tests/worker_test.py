"""Read-only worker transport/presentation contract."""
import contextlib
import io
import json
import subprocess
import unittest
from unittest.mock import patch

from hal.worker import read_worker_status
from hal.worker_view import main, render


class WorkerTests(unittest.TestCase):
    report = {'schema': 'mq.agent-worker-status.v1', 'available': True, 'error': None,
              'tasks': [{'task_id': 'task-example', 'agent': 'codex', 'state': 'FUTURE',
                         'reason': 'reason\x1b[2J', 'next_action': 'inspect', 'verification_status': 'MISSING'}]}

    def read(self, raw=None, code=0):
        output = json.dumps(self.report) + '\n' if raw is None else raw
        with patch('hal.worker.find_mq_agent', return_value='/fixture/mq-agent'), patch('hal.worker.subprocess.run') as run:
            run.return_value = subprocess.CompletedProcess([], code, output, '')
            value = read_worker_status()
            self.assertEqual(run.call_args.args[0], ['/fixture/mq-agent', 'queue', 'worker', 'status', '--json'])
            return value

    def test_only_read_command_and_json_preserved(self):
        value = self.read()
        self.assertTrue(value.ok)
        with patch('hal.worker_view.read_worker_status', return_value=value), contextlib.redirect_stdout(io.StringIO()) as out:
            self.assertEqual(main(['--json']), 0)
        self.assertEqual(out.getvalue(), value.raw)

    def test_failures_never_look_like_empty_queue(self):
        for raw, code in [('no json', 0), ('[]', 0), ('{}', 0),
                          ('{"schema":"mq.agent-worker-status.v1","tasks":null}', 0),
                          (json.dumps(self.report), 9)]:
            self.assertFalse(self.read(raw, code).ok)
        with patch('hal.worker.find_mq_agent', return_value=None):
            self.assertEqual(read_worker_status().returncode, 127)
        with patch('hal.worker.find_mq_agent', return_value='fixture'), patch('hal.worker.subprocess.run', side_effect=subprocess.TimeoutExpired('fixture', 1)):
            self.assertEqual(read_worker_status(1).returncode, 124)

    def test_presentation_preserves_future_state_and_escapes_control(self):
        with contextlib.redirect_stdout(io.StringIO()) as out:
            render(self.report)
        self.assertIn('FUTURE', out.getvalue())
        self.assertIn('MISSING', out.getvalue())
        self.assertNotIn('\x1b', out.getvalue())

    def test_producer_unavailable_is_displayed(self):
        report = dict(self.report, available=False, error='worker_state_unavailable', tasks=[])
        with contextlib.redirect_stdout(io.StringIO()) as out:
            render(report)
        self.assertIn('worker_state_unavailable', out.getvalue())
