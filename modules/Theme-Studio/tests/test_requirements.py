#:::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::
#::  test_requirements.py // Linux
#:: Author(s):    RTD team
#:: Version:      Repository revision
#::
#:: Purpose:      Simulate local readers, package managers and user approval, never install on the
#::               test host.
#:: Value:        Catch regressions in requirements before deployment.
#:: Usage:        Run from the checkout as a normal user, without sudo.
#:: Examples:     python3 -B -m unittest discover -s modules/Theme-Studio/tests -p test_requirements.py
#:: Dependencies: Python 3 unittest and the local Theme Studio sources.
#:::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::

"""Simulate local readers, package managers and user approval, never install on the test host."""
import hashlib
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import theme_archives
import theme_requirements as deps
import gnome_extensions as extensions


class ReaderTests(unittest.TestCase):
    def setUp(self):
        # Prepare a controlled set of missing requirements.
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.dest = Path(work.name)
        self.archive = self.dest / "verified.7z"
        self.archive.write_bytes(b"fixture")
        self.digest = hashlib.sha256(self.archive.read_bytes()).hexdigest()

    def test_existing_7zip_no_prompt(self):
        # Check existing 7zip no prompt.
        def run(command, **kwargs):
            # Capture the package request without installing software.
            self.assertEqual(command[0:3], ["7zz", "x", "-y"])
            self.assertEqual(command[-2:], ["--", str(self.archive)])
            (Path(command[3][2:]) / self.archive.stem).mkdir()
            return subprocess.CompletedProcess(command, 0)
        with patch.object(theme_archives, "autoar", side_effect=ImportError), \
                patch.object(theme_archives.shutil, "which", side_effect=lambda name: "/usr/bin/7zz" if name == "7zz" else None), \
                patch.object(theme_archives.subprocess, "run", side_effect=run), \
                patch.object(deps, "require", side_effect=AssertionError):
            self.assertTrue(theme_archives.extract(self.archive, self.digest, self.dest).is_dir())

    def test_reader_failure_preserves_choices_and_retries_same_archive(self):
        # Check reader failure preserves choices and retries same archive.
        calls = []
        def unpack(reader, archive, work):
            # Simulate archive extraction with the chosen reader.
            self.assertEqual(archive, self.archive)
            self.assertFalse(any(work.iterdir()))
            calls.append(reader)
            if reader != "bsdtar":
                (work / "partial").touch()
                raise theme_archives.StudioError("unsupported")
            root = work / archive.stem
            root.mkdir()
            return root
        with patch.object(theme_archives, "unpack_with", side_effect=unpack), \
                patch.object(theme_archives.shutil, "which", side_effect=lambda name: "/usr/bin/7z" if name == "7z" else None), \
                patch.object(deps, "require") as repair:
            self.assertTrue(theme_archives.extract(self.archive, self.digest, self.dest).is_dir())
            repair.assert_called_once_with("bsdtar")
            self.assertEqual(calls, ["GnomeAutoar", "7z", "bsdtar"])
            self.assertFalse(list(self.dest.rglob("partial")))

    def test_cancel_does_not_publish_or_reprompt(self):
        # Check cancel does not publish or reprompt.
        with patch.object(theme_archives, "autoar", side_effect=ImportError), \
                patch.object(theme_archives.shutil, "which", return_value=None), \
                patch.object(deps, "require", side_effect=deps.Cancelled) as repair:
            with self.assertRaises(deps.Cancelled):
                theme_archives.extract(self.archive, self.digest, self.dest)
            repair.assert_called_once()
            self.assertEqual(list(self.dest.iterdir()), [self.archive])

    def test_hash_failure_never_prompts_or_unpacks(self):
        # Check hash failure never prompts or unpacks.
        with patch.object(theme_archives, "archive_readers", side_effect=AssertionError):
            with self.assertRaises(theme_archives.StudioError):
                theme_archives.extract(self.archive, "bad", self.dest)


class RequirementsTests(unittest.TestCase):
    def test_suse_resource_and_schema_compilers_have_different_providers(self):
        # Check SUSE resource and schema compilers have different providers.
        self.assertEqual(deps.PROVIDERS["glib-compile-resources"][2], "glib2-devel")
        self.assertEqual(deps.PROVIDERS["glib-compile-schemas"][2], "glib2-tools")
        import install_support
        with patch.object(install_support, "gtk_ready", return_value=True), \
                patch.object(deps, "system_tool", side_effect=lambda n: not n.startswith("glib-compile-")):
            suse = install_support.missing_packages("zypper", False)
        self.assertIn("glib2-devel", suse)
        self.assertIn("glib2-tools", suse)

    def test_only_package_manager_is_elevated_then_rechecked(self):
        # Check only package manager is elevated then rechecked.

        for manager, package in (("apt-get", "libarchive-tools"), ("dnf", "bsdtar"), ("zypper", "bsdtar")):
            with self.subTest(manager=manager), \
                    patch.object(deps.os, "access", side_effect=lambda name, mode: name.endswith("/" + manager)), \
                    patch.object(deps.shutil, "which", side_effect=[None, "/usr/bin/bsdtar"]), \
                    patch.object(deps, "system_tool", return_value="/usr/bin/pkexec"), \
                    patch.object(deps, "confirm", return_value=True) as question, \
                    patch.object(deps.subprocess, "run", return_value=subprocess.CompletedProcess([], 0)) as run:
                deps.require("bsdtar")
                self.assertIn(package, question.call_args.args[0])
                command = run.call_args.args[0]
                self.assertEqual(command[:2], ["/usr/bin/pkexec", "/usr/bin/" + manager])
                self.assertEqual(command[-2:], ["install", package] if manager != "zypper" else ["--no-recommends", package])

    def test_declined_install_never_elevates(self):
        # Check declined install never elevates.
        with patch.object(deps.shutil, "which", return_value=None), \
                patch.object(deps, "system_tool", return_value="/usr/bin/pkexec"), \
                patch.object(deps, "confirm", return_value=False), \
                patch.object(deps.subprocess, "run", side_effect=AssertionError):
            with self.assertRaises(deps.Cancelled):
                deps.require("bsdtar")

    def test_successful_package_status_alone_is_not_enough(self):
        # Check successful package status alone is not enough.
        with patch.object(deps.shutil, "which", return_value=None), \
                patch.object(deps, "system_tool", return_value="/usr/bin/pkexec"), \
                patch.object(deps, "confirm", return_value=True), \
                patch.object(deps.subprocess, "run", return_value=subprocess.CompletedProcess([], 0)):
            with self.assertRaisesRegex(ValueError, "Could not prepare"):
                deps.require("bsdtar")

    def test_untrusted_catalog_cannot_supply_installer_arguments(self):
        # Check untrusted catalog cannot supply installer arguments.
        with patch.object(deps.shutil, "which", return_value=None), patch.object(deps, "confirm", side_effect=AssertionError):
            with self.assertRaisesRegex(ValueError, "verified package mapping"):
                deps.require("--untrusted")

    def test_extension_tool_is_resolved_before_use(self):
        # Check extension tool is resolved before use.
        with patch.object(deps, "require") as ensure, \
                patch.object(extensions.subprocess, "run", return_value=subprocess.CompletedProcess([], 0, stdout="ok")) as run:
            self.assertEqual(extensions.command("gnome-extensions", "install", "local.zip"), "ok")
            ensure.assert_called_once_with("gnome-extensions")
            self.assertEqual(run.call_args.args[0], ("gnome-extensions", "install", "local.zip"))
