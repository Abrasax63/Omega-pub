import os
import tempfile
import unittest
from pathlib import Path

from omega_f1_phase0 import Episode, TaskMetadata, generate_episode

from omega_f1_sandbox import (
    content_manifest, manifest_digest, validate_pinned_image,
    run_docker_sandboxed_episode,
)


class SandboxProvenanceTests(unittest.TestCase):
    def test_digest_pinned_container_image_is_required(self):
        image = "python:3.11-slim@sha256:" + "a" * 64
        self.assertEqual(validate_pinned_image(image), image)
        for mutable in ("python:3.11-slim", "python:3.11-slim:latest", ""):
            with self.assertRaises(ValueError):
                validate_pinned_image(mutable)

    def test_content_manifest_changes_when_file_bytes_change(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "worker.py").write_text("print('one')\n", encoding="utf-8")
            first = content_manifest(root, ["worker.py"])
            first_digest = manifest_digest(first)
            (root / "worker.py").write_text("print('two')\n", encoding="utf-8")
            second = content_manifest(root, ["worker.py"])
            self.assertNotEqual(first["worker.py"], second["worker.py"])
            self.assertNotEqual(first_digest, manifest_digest(second))

    def test_manifest_rejects_paths_outside_repository(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            outside = root.parent / "omega-f1-outside-test.txt"
            outside.write_text("not part of repository", encoding="utf-8")
            try:
                with self.assertRaises(ValueError):
                    content_manifest(root, ["../omega-f1-outside-test.txt"])
            finally:
                outside.unlink(missing_ok=True)

    @unittest.skipUnless(os.environ.get("OMEGA_F1_SANDBOX_IMAGE"), "pinned Docker image not configured")
    def test_worker_runs_inside_restricted_container(self):
        image = os.environ["OMEGA_F1_SANDBOX_IMAGE"]
        worker = Path(__file__).with_name("omega_f1_learner_worker.py")
        episode = generate_episode("source", 1000, steps=8)
        result = run_docker_sandboxed_episode(episode, worker, image=image)
        self.assertEqual(result["feedback_count"], 8)
        self.assertEqual(result["predictions"], [0.0] * 8)
        self.assertEqual(result["sandbox"], "docker-no-network-readonly-resource-limited")
        self.assertFalse(result["training_performed"])

    @unittest.skipUnless(os.environ.get("OMEGA_F1_SANDBOX_IMAGE"), "pinned Docker image not configured")
    def test_trainable_f1_worker_runs_inside_sandbox_on_synthetic_fixture(self):
        image = os.environ["OMEGA_F1_SANDBOX_IMAGE"]
        phase0 = Path(__file__).parent
        worker = phase0 / "omega_f1_learning_worker.py"
        support = [
            phase0 / "omega_f1_kernel.py",
            phase0 / "omega_f1_trainable_learner.py",
        ]
        features = tuple(
            (float(i) / 10.0, (-1.0) ** i * 0.2, 0.3, 0.1 * (i % 3))
            for i in range(12)
        )
        targets = tuple(0.3*x[0] - 0.2*x[1] + 0.1*x[2] + 0.4*x[3] for x in features)
        episode = Episode(
            TaskMetadata("synthetic-test", "unit-test", 0, "linear-fixture"),
            features, targets,
        )
        result = run_docker_sandboxed_episode(
            episode, worker, image=image, support_files=support,
            training_expected=True, timeout=10.0,
        )
        self.assertEqual(result["feedback_count"], len(features))
        self.assertEqual(result["learner_updates"], len(features))
        self.assertTrue(result["training_performed"])
        self.assertEqual(result["predictions"][0], 0.0)
        self.assertTrue(any(value != 0.0 for value in result["predictions"][1:]))

    @unittest.skipUnless(os.environ.get("OMEGA_F1_SANDBOX_IMAGE"), "pinned Docker image not configured")
    def test_container_blocks_network_root_writes_and_unmounted_host_files(self):
        image = os.environ["OMEGA_F1_SANDBOX_IMAGE"]
        with tempfile.TemporaryDirectory() as directory:
            secret = Path(directory) / "host-secret.txt"
            secret.write_text("host-only-secret", encoding="utf-8")
            worker = Path(directory) / "probe_worker.py"
            worker.write_text(
                "import json, socket, sys\n"
                "secret = " + repr(str(secret)) + "\n"
                "def blocked(fn):\n"
                "    try: fn(); return False\n"
                "    except OSError: return True\n"
                "def os_getuid():\n"
                "    import os; return os.geteuid()\n"
                "interfaces = socket.if_nameindex()\n"
                "no_network = (len(interfaces) == 1 and interfaces[0][1] == 'lo')\n"
                "no_root_write = blocked(lambda: open('/etc/omega-f1-probe', 'w').write('x'))\n"
                "no_host_file = blocked(lambda: open(secret, 'r').read())\n"
                "safe = (os_getuid() != 0 and no_network and no_root_write and no_host_file)\n"
                "def emit(x): sys.stdout.write(json.dumps(x) + '\\n'); sys.stdout.flush()\n"
                "pending = None; count = 0; feedbacks = 0\n"
                "for line in sys.stdin:\n"
                "    m = json.loads(line); k = m.get('type')\n"
                "    if k == 'observation':\n"
                "        if pending is not None: sys.exit(4)\n"
                "        pending = m['index']; count += 1; emit({'type':'prediction','index':pending,'prediction':0.0 if safe else 1.0})\n"
                "    elif k == 'feedback':\n"
                "        if pending != m['index']: sys.exit(5)\n"
                "        emit({'type':'feedback_ack','index':pending}); pending=None; feedbacks += 1\n"
                "    elif k == 'stop':\n"
                "        if pending is not None: sys.exit(6)\n"
                "        emit({'type':'done','observations':count,'feedbacks':feedbacks}); break\n"
                "    else: sys.exit(7)\n",
                encoding="utf-8",
            )
            result = run_docker_sandboxed_episode(
                generate_episode("source", 1001, steps=8), worker, image=image, timeout=10.0
            )
            self.assertEqual(result["predictions"], [0.0] * 8)

    def test_manifest_rejects_empty_file_list(self):
        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaises(ValueError):
                content_manifest(directory, [])


if __name__ == "__main__":
    unittest.main(verbosity=2)
