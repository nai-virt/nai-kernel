# SPDX-License-Identifier: GPL-2.0-only
"""Run with python3 -m unittest or nix flake check. No Apple inputs required."""

import contextlib
import io
import json
import os
import plistlib
import runpy
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

plugin = os.environ.get("NAI_KERNEL_SCRIPT", Path(__file__).with_name("nai-kernel"))
kernel = runpy.run_path(str(plugin))


class KernelTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        env = patch.dict(os.environ, NAI_DATA_DIR=str(self.root), NAI_XNU_DIR=str(self.root))
        env.start()
        self.addCleanup(env.stop)
        self.kdk = self.root / "kdk"
        lib = self.kdk / "System/Library/KernelSupport/libvmapple.os.RELEASE.a"
        lib.parent.mkdir(parents=True)
        lib.touch()
        self.cache = self.root / "test.im4p"
        self.cache.write_bytes(b"\x30\x06\x16\x04IM4P")

    def cli(self, *args):
        buf = io.StringIO()
        with patch.object(sys, "argv", ["nai-kernel", *map(str, args)]), \
                contextlib.redirect_stdout(buf), contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(kernel["main"](), 0)
        return json.loads(buf.getvalue())

    def build(self, *args):
        return self.cli("build", "26.5-25F71", "--kdk", self.kdk, *args, "--json")

    def test_registry_uses_build_id(self):
        for target in ("25F71", "26.5-25F71"):
            meta = self.cli("import", self.cache, "--build", target, "--json")
            self.assertEqual(meta["os_version"], "26.5")
            self.assertEqual(meta["os_build"], "25F71")
            self.assertEqual(Path(meta["path"]), self.root / "kernels/25F71/naios/kernelcache.im4p")
            self.assertEqual(self.cli("ls", "--json")["registered"], [meta])

    def test_conflicting_versions(self):
        with self.assertRaisesRegex(RuntimeError, "conflicting"):
            self.cli("import", self.cache, "--build", "25F71", "--os-version", "26.4")
        with self.assertRaisesRegex(RuntimeError, "conflicting"):
            self.cli("build", "26.4-25F71")

    def test_invalid_paths(self):
        with self.assertRaisesRegex(RuntimeError, "invalid build"):
            self.cli("import", self.cache, "--build", "../25F71")
        with self.assertRaises(SystemExit):
            self.cli("import", self.cache, "--build", "25F71", "--name", "../other")

    def test_modes_are_exclusive(self):
        with self.assertRaises(SystemExit):
            self.build("--prebuilt-objects", "--from-source")
        with self.assertRaisesRegex(RuntimeError, "--obj-dir"):
            self.build("--from-source", "--obj-dir", self.root)

    def test_dockerfile_options_require_local_objects(self):
        with self.assertRaisesRegex(RuntimeError, r"missing XNU objects.*justlto\.o"):
            self.build("--prebuilt-objects", "--branch", "naios-26.5", "--out", self.root / "out.im4p")

    def test_branch_mismatch_precedes_make(self):
        (self.root / "Makefile").touch()
        (self.root / ".git").mkdir()
        with patch("subprocess.check_output", return_value="other\n"), patch("subprocess.run") as run:
            with self.assertRaisesRegex(RuntimeError, "expected XNU branch"):
                self.build("--from-source", "--branch", "naios-26.5")
            run.assert_not_called()

    def test_source_uses_local_sdk(self):
        (self.root / "Makefile").touch()
        sdk = self.root / "sdk/MacOSX.sdk"
        sdk.mkdir(parents=True)
        (sdk / "SDKSettings.plist").write_bytes(plistlib.dumps({"Version": "26.5"}))
        with patch("subprocess.run") as run:
            with self.assertRaisesRegex(RuntimeError, "missing XNU objects"):
                self.build("--from-source")
            cmd = run.call_args.args[0]
            self.assertEqual(cmd[0], "make")
            self.assertEqual(run.call_args.kwargs["cwd"], self.root.resolve())
            self.assertIn("TARGET_CONFIGS=RELEASE ARM64 VMAPPLE", cmd)
            self.assertIn("SDKVERSION=26.5", cmd)
            self.assertIn(f"KDKROOT={self.kdk.resolve()}", cmd)

    def test_export_leaves_registry_untouched(self):
        output = self.root / "out/kernelcache.im4p"
        meta = kernel["save_kernel"](self.cache, build="25F71", name="naios", out=output)
        self.assertEqual(meta["path"], str(output))
        self.assertEqual(output.read_bytes(), self.cache.read_bytes())
        self.assertFalse((self.root / "kernels").exists())


if __name__ == "__main__":
    unittest.main()
