"""Exercise the retry workflow's selection and artifact preparation with a fake gh."""
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import textwrap
import unittest
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]
WORKFLOW = (ROOT / ".github/workflows/retry-marketplace.yml").read_text(encoding="utf-8")
VERSION = "0.8.2+mc26.3"
TAG = f"v{VERSION}"
PUBLIC_NOTES = "- Updated compatibility to Minecraft 26.3 for Fabric and NeoForge."
ORIGINAL_JAR = b"original GitHub Release asset"
RUN_COMMAND = subprocess.run


def run_block(name):
    step = WORKFLOW.split(f"      - name: {name}\n", 1)[1].split("\n      - name: ", 1)[0]
    return textwrap.dedent(step.split("        run: |\n", 1)[1])


class RetryMarketplaceTest(unittest.TestCase):
    def setUp(self):
        fixture = tempfile.TemporaryDirectory()
        self.addCleanup(fixture.cleanup)
        self.root = Path(fixture.name)
        self.released = self.root / "release-source"
        self.released.mkdir()
        (self.released / "CHANGELOG.md").write_text(f"## {VERSION}\n\n{PUBLIC_NOTES}\n", encoding="utf-8")
        (self.root / "scripts").mkdir()
        for name in ("extract-changelog-section.py", "release_note_style.py"):
            shutil.copyfile(ROOT / "scripts" / name, self.root / "scripts" / name)
        self.addCleanup(os.chdir, Path.cwd())
        os.chdir(self.root)
        self.download_calls = []
        self.env = {
            "DISPATCH_REF": "refs/heads/trunk",
            "DEFAULT_BRANCH": "trunk",
            "RELEASE_REF": TAG,
            "MARKETPLACE": "curseforge",
            "LOADER": "fabric",
            "GITHUB_REPOSITORY": "TnTBass/multigolem",
            "MOCK_DOWNLOAD": "ok",
        }

    def run_command(self, args, **kwargs):
        if args[0] != "gh":
            self.assertEqual(args[1], "scripts/extract-changelog-section.py")
            return RUN_COMMAND(args, stderr=subprocess.PIPE, **kwargs)

        self.download_calls.append(args)
        outcome = os.environ["MOCK_DOWNLOAD"]
        if outcome == "missing":
            raise subprocess.CalledProcessError(1, args)
        asset = args[args.index("--pattern") + 1]
        destination = Path(args[args.index("--dir") + 1])
        (destination / asset).write_bytes(b"" if outcome == "empty" else ORIGINAL_JAR)
        return subprocess.CompletedProcess(args, 0)

    def step(self, name, **env):
        with patch.dict(os.environ, {**self.env, **env}), patch("subprocess.run", side_effect=self.run_command):
            exec(compile(run_block(name), f"{name} workflow step", "exec"), {})

    def test_downloads_only_the_selected_original_jar_with_tagged_loader_notes(self):
        overrides = self.released / "changelogs" / VERSION
        overrides.mkdir(parents=True)
        (overrides / "neoforge.md").write_text("- Tagged NeoForge notes.\n", encoding="utf-8")
        for marketplace in ("modrinth", "curseforge"):
            for loader, notes in (
                ("fabric", PUBLIC_NOTES.replace("Fabric and NeoForge", "Fabric")),
                ("neoforge", "- Tagged NeoForge notes."),
            ):
                with self.subTest(marketplace=marketplace, loader=loader):
                    selection = {"MARKETPLACE": marketplace, "LOADER": loader}
                    self.step("validate retry selection", **selection)
                    self.step("prepare the selected release artifact and notes", **selection)
                    asset = f"multigolem-{loader}-{VERSION}.jar"
                    self.assertEqual(self.download_calls, [[
                        "gh", "release", "download", TAG, "--repo", "TnTBass/multigolem",
                        "--pattern", asset, "--dir", "build/retry",
                    ]])
                    self.download_calls.clear()
                    jar = self.root / "build/retry" / asset
                    self.assertEqual(jar.read_bytes(), ORIGINAL_JAR)
                    self.assertEqual(list(jar.parent.iterdir()), [jar])
                    self.assertEqual((self.root / "retry-notes.md").read_text(), f"{notes}\n")
                    jar.unlink()

    def test_rejects_non_tag_or_overbroad_selection(self):
        for selection in (
            {"RELEASE_REF": "main"},
            {"RELEASE_REF": VERSION},
            {"MARKETPLACE": "all"},
            {"LOADER": "*"},
        ):
            with self.subTest(selection=selection), self.assertRaises(SystemExit):
                self.step("validate retry selection", **selection)

    def test_requires_the_configured_default_branch_before_credentials(self):
        self.assertIn("DISPATCH_REF: ${{ github.ref }}", WORKFLOW)
        self.assertIn("DEFAULT_BRANCH: ${{ github.event.repository.default_branch }}", WORKFLOW)
        self.assertLess(WORKFLOW.index("validate retry selection"), WORKFLOW.index("GH_TOKEN:"))
        self.assertLess(WORKFLOW.index("validate retry selection"), WORKFLOW.index("secrets."))
        for ref in ("refs/heads/main", "refs/tags/trunk", "refs/heads/feature"):
            with self.subTest(ref=ref), self.assertRaisesRegex(SystemExit, "default branch"):
                self.step("validate retry selection", DISPATCH_REF=ref)
        with self.assertRaisesRegex(SystemExit, "default branch"):
            self.step("validate retry selection", DISPATCH_REF="refs/heads/", DEFAULT_BRANCH="")

    def test_fails_without_tagged_notes_before_downloading(self):
        (self.released / "CHANGELOG.md").write_text("## Unreleased\n", encoding="utf-8")
        with self.assertRaises(subprocess.CalledProcessError) as failure:
            self.step("prepare the selected release artifact and notes")
        self.assertIn(b"Could not find non-empty changelog section", failure.exception.stderr)
        self.assertEqual(self.download_calls, [])

    def test_fails_without_a_nonempty_download(self):
        for outcome, error in (("missing", subprocess.CalledProcessError), ("empty", SystemExit)):
            with self.subTest(outcome=outcome), self.assertRaises(error):
                self.step("prepare the selected release artifact and notes", MOCK_DOWNLOAD=outcome)

    def test_workflow_only_uploads_to_the_selected_marketplace(self):
        self.assertIn("ref: refs/tags/${{ inputs.release_tag }}", WORKFLOW)
        self.assertNotIn("gradlew", WORKFLOW)
        self.assertNotIn("gh release create", WORKFLOW)
        self.assertEqual(re.findall(r"\./scripts/upload-(\w+)\.ps1", WORKFLOW), ["modrinth", "curseforge"])
        for name, marketplace in (("Modrinth", "modrinth"), ("CurseForge", "curseforge")):
            with self.subTest(marketplace=marketplace):
                self.assertIn(
                    f"      - name: retry {name} upload\n"
                    f"        if: ${{{{ inputs.marketplace == '{marketplace}' }}}}",
                    WORKFLOW,
                )
                upload = run_block(f"retry {name} upload")
                self.assertIn(f"./scripts/upload-{marketplace}.ps1", upload)
                self.assertIn('-JarPath "build/retry/multigolem-$loader-$version.jar"', upload)
                self.assertIn('-ChangelogPath "retry-notes.md"', upload)
        self.assertIn("-SkipDescriptionSync", run_block("retry Modrinth upload"))


if __name__ == "__main__":
    unittest.main()
