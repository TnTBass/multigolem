"""Exercise the retry workflow's selection and artifact preparation with a fake gh."""
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import textwrap
import unittest


ROOT = Path(__file__).resolve().parents[1]
WORKFLOW = (ROOT / ".github/workflows/retry-marketplace.yml").read_text(encoding="utf-8")
VERSION = "0.8.2+mc26.3"
TAG = f"v{VERSION}"
PUBLIC_NOTES = "- Updated compatibility to Minecraft 26.3 for Fabric and NeoForge."
ORIGINAL_JAR = b"original GitHub Release asset"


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
        (self.root / "scripts").symlink_to(ROOT / "scripts")
        (self.root / "python").symlink_to(sys.executable)
        self.gh = self.root / "gh"
        self.gh.write_text(
            f"#!{sys.executable}\n" + textwrap.dedent(f"""\
            import json
            import os
            from pathlib import Path
            import sys

            Path("gh-call.json").write_text(json.dumps(sys.argv[1:]))
            if os.environ.get("MOCK_DOWNLOAD") == "missing":
                sys.exit(1)
            asset = Path(sys.argv[sys.argv.index("--dir") + 1]) / sys.argv[sys.argv.index("--pattern") + 1]
            asset.write_bytes(b"" if os.environ.get("MOCK_DOWNLOAD") == "empty" else {ORIGINAL_JAR!r})
            """),
            encoding="utf-8",
        )
        self.gh.chmod(0o755)
        self.env = {
            **os.environ,
            "PATH": f"{self.root}{os.pathsep}{os.environ['PATH']}",
            "RELEASE_REF": TAG,
            "MARKETPLACE": "curseforge",
            "LOADER": "fabric",
            "GITHUB_REPOSITORY": "TnTBass/multigolem",
            "MOCK_DOWNLOAD": "ok",
        }

    def step(self, name, **env):
        return subprocess.run(
            ["bash", "--noprofile", "--norc", "-eo", "pipefail", "-c", run_block(name)],
            cwd=self.root, env={**self.env, **env}, text=True, capture_output=True,
        )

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
                    validation = self.step("validate retry selection", **selection)
                    self.assertEqual(validation.returncode, 0, validation.stderr)
                    prep = self.step("prepare the selected release artifact and notes", **selection)
                    self.assertEqual(prep.returncode, 0, prep.stderr)
                    asset = f"multigolem-{loader}-{VERSION}.jar"
                    self.assertEqual(json.loads((self.root / "gh-call.json").read_text()), [
                        "release", "download", TAG, "--repo", "TnTBass/multigolem",
                        "--pattern", asset, "--dir", "build/retry",
                    ])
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
            with self.subTest(selection=selection):
                self.assertNotEqual(self.step("validate retry selection", **selection).returncode, 0)

    def test_fails_without_tagged_notes_before_downloading(self):
        (self.released / "CHANGELOG.md").write_text("## Unreleased\n", encoding="utf-8")
        prep = self.step("prepare the selected release artifact and notes")
        self.assertNotEqual(prep.returncode, 0)
        self.assertFalse((self.root / "gh-call.json").exists())

    def test_fails_without_a_nonempty_download(self):
        for outcome in ("missing", "empty"):
            with self.subTest(outcome=outcome):
                prep = self.step("prepare the selected release artifact and notes", MOCK_DOWNLOAD=outcome)
                self.assertNotEqual(prep.returncode, 0)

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
