"""Adversarial manifest cases for the dependency boundary policy."""
import importlib.util
from pathlib import Path
import tempfile
import unittest

SPEC = importlib.util.spec_from_file_location(
    "check_architecture", Path(__file__).resolve().parents[2] / "tools/check_architecture.py")
POLICY = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(POLICY)


class Boundaries(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.root = Path(self.directory.name)
        (self.root / "Cargo.toml").write_text(
            '[workspace]\nmembers = []\n[workspace.package]\nversion = "0.1.0"\n')
        for name in ("tilewright-ui", "tilewright-app", "tilewright-ui-render", "tilewright-ui-ffi"):
            path = self.root / "crates" / name
            (path / "src").mkdir(parents=True)
            (path / "src/lib.rs").write_text('#![forbid(unsafe_code)]\n')
            publish = '["crates-io"]\nversion.workspace = true' if name in POLICY.PUBLISHED else "false"
            (path / "Cargo.toml").write_text(
                f'[package]\nname = "{name}"\npublish = {publish}\n')

    def add(self, text, name="tilewright-ui"):
        with (self.root / "crates" / name / "Cargo.toml").open("a") as out:
            out.write(text)

    def test_minimal_graph(self):
        self.assertEqual(POLICY.check(self.root), [])

    def test_exactly_three_crates_are_published(self):
        self.assertEqual(POLICY.PUBLISHED, ("tilewright-ui", "tilewright-app", "tilewright-ui-render"))

    def write(self, name, text):
        (self.root / "crates" / name / "Cargo.toml").write_text(text)

    def test_unpublished_package_cannot_be_published(self):
        for publish in ('["crates-io"]', "true", '["other"]'):
            self.write("tilewright-ui-ffi", f'[package]\nname = "tilewright-ui-ffi"\npublish = {publish}\n')
            self.assertIn("crates/tilewright-ui-ffi/Cargo.toml: tilewright-ui-ffi is not published and must set publish = false",
                          POLICY.check(self.root))

    def test_publish_setting_is_required_by_default(self):
        self.write("tilewright-ui-ffi", '[package]\nname = "tilewright-ui-ffi"\n')
        self.assertTrue(any("must set publish = false" in e for e in POLICY.check(self.root)))

    def test_new_package_is_refused(self):
        path = self.root / "crates/tilewright-extra"
        path.mkdir()
        (path / "Cargo.toml").write_text('[package]\nname = "tilewright-extra"\npublish = ["crates-io"]\n')
        self.assertTrue(any("no reviewed dependency policy" in e for e in POLICY.check(self.root)))

    def test_published_crate_publishes_only_to_crates_io(self):
        for publish in ("false", "true", '["crates-io", "other"]'):
            self.write("tilewright-app", f'[package]\nname = "tilewright-app"\nversion.workspace = true\npublish = {publish}\n')
            self.assertTrue(any('tilewright-app must set publish = ["crates-io"]' in e for e in POLICY.check(self.root)))

    def test_published_crate_takes_the_workspace_version(self):
        self.write("tilewright-app", '[package]\nname = "tilewright-app"\nversion = "0.1.0"\npublish = ["crates-io"]\n')
        self.assertTrue(any("take the workspace version" in e for e in POLICY.check(self.root)))

    def test_published_internal_edges_require_the_exact_version(self):
        self.add('\n[dependencies]\ntilewright-ui = { path = "../tilewright-ui", version = "=0.1.0" }\n', "tilewright-app")
        self.assertEqual(POLICY.check(self.root), [])
        for version in ("", ', version = "0.1.0"', ', version = "=0.0.9"'):
            self.write("tilewright-app", '[package]\nname = "tilewright-app"\nversion.workspace = true\npublish = ["crates-io"]\n'
                       f'[dependencies]\ntilewright-ui = {{ path = "../tilewright-ui"{version} }}\n')
            self.assertTrue(any("must require exactly =0.1.0" in e for e in POLICY.check(self.root)), version)

    def test_published_crate_cannot_depend_on_unpublished_package(self):
        self.add('\n[dependencies]\ntilewright-ui-ffi = { path = "../tilewright-ui-ffi", version = "=0.1.0" }\n', "tilewright-app")
        self.assertTrue(any("cannot depend on unpublished tilewright-ui-ffi" in e for e in POLICY.check(self.root)))

    def test_target_dev_dependency_cannot_hide_network(self):
        self.add('\n[target.\'cfg(unix)\'.dev-dependencies]\nnet = { package = "reqwest", version = "=1.0.0" }\n')
        self.assertTrue(any("forbidden edge tilewright-ui -> reqwest" in e for e in POLICY.check(self.root)))

    def test_build_dependency_cannot_reverse_application_edge(self):
        self.add('\n[build-dependencies]\ntilewright-app = { path = "../tilewright-app" }\n')
        self.assertTrue(any("forbidden edge" in e for e in POLICY.check(self.root)))

    def test_git_and_external_path_are_rejected(self):
        self.add('\n[dependencies]\nunicode-segmentation = { version = "=1.13.3", git = "https://example.invalid/source", path = "../../../outside" }\n')
        errors = POLICY.check(self.root)
        self.assertTrue(any("external path" in e for e in errors))
        self.assertTrue(any("reviewed crates.io" in e for e in errors))

    def test_local_dependency_identity_is_checked(self):
        self.add('\n[dependencies]\ntilewright-ui = { path = "../tilewright-app" }\n', "tilewright-app")
        self.assertTrue(any("local workspace package" in e for e in POLICY.check(self.root)))

    def test_unpinned_registry_version_is_rejected(self):
        self.add('\n[dependencies]\nunicode-segmentation = "1.13"\n')
        self.assertTrue(any("one exact version" in e for e in POLICY.check(self.root)))

    def test_inherited_dependencies_are_checked(self):
        (self.root / "Cargo.toml").write_text('[workspace.dependencies]\nnet = { package = "reqwest", version = "=1.0.0" }\n')
        self.add('\n[dependencies]\nnet.workspace = true\n')
        self.assertTrue(any("forbidden edge" in e for e in POLICY.check(self.root)))

    def test_renderer_override_is_rejected(self):
        with (self.root / "Cargo.toml").open("a") as out:
            out.write('\n[patch.crates-io]\ntilewright-scene = { path = "../renderer" }\n')
        self.assertTrue(any("overrides" in e for e in POLICY.check(self.root)))

    def test_unsafe_policy_is_required(self):
        (self.root / "crates/tilewright-ui/src/lib.rs").write_text('')
        self.assertTrue(any("forbid unsafe" in e for e in POLICY.check(self.root)))

    def test_unused_workspace_override_is_rejected(self):
        (self.root / "Cargo.toml").write_text('[workspace.dependencies]\nunused = { path = "../outside" }\n')
        self.assertTrue(any("escapes or misses" in e for e in POLICY.check(self.root)))

    def test_renderer_does_not_depend_on_app(self):
        self.add('\n[dependencies]\ntilewright-app = { path = "../tilewright-app" }\n', "tilewright-ui-render")
        self.assertTrue(any("forbidden edge" in e for e in POLICY.check(self.root)))

    def test_renderer_recovery_cohort_is_pinned(self):
        self.add('\n[dependencies]\ntilewright-scene = "=0.26.1"\n', "tilewright-ui-render")
        self.assertEqual(POLICY.check(self.root), [])
        path = self.root / "crates/tilewright-ui-render/Cargo.toml"
        current = path.read_text()
        for previous in ("=0.6.1", "=0.6.2", "=0.6.3", "=0.7.0", "=0.7.1", "=0.7.2", "=0.7.3", "=0.7.4", "=0.7.5", "=0.8.0", "=0.9.0", "=0.10.0"):
            with self.subTest(previous=previous):
                path.write_text(current.replace("=0.26.1", previous))
                self.assertTrue(any("must retain =0.26.1" in e for e in POLICY.check(self.root)))

    def test_unused_workspace_renderer_pin_is_checked(self):
        for previous in ("=0.6.1", "=0.6.2", "=0.6.3", "=0.7.0", "=0.7.1", "=0.7.2", "=0.7.3", "=0.7.4", "=0.7.5", "=0.8.0", "=0.9.0", "=0.10.0"):
            with self.subTest(previous=previous):
                (self.root / "Cargo.toml").write_text(f'[workspace.dependencies]\ntilewright-render-sdl3 = "{previous}"\n')
                self.assertTrue(any("must use =0.26.1" in e for e in POLICY.check(self.root)))

    def test_wasm_bindgen_cli_matches_library_pin(self):
        web = self.root / "examples/web"
        web.mkdir(parents=True)
        (web / "build.sh").write_text("if [[ \"$actual\" != 'wasm-bindgen 0.2.127' ]]; then\n")
        (web / "README.md").write_text("Use wasm-bindgen 0.2.127 and Python 3.\n")
        (self.root / "Cargo.toml").write_text('[workspace.dependencies]\nwasm-bindgen = "=0.2.127"\n')
        self.assertEqual(POLICY.check(self.root), [])
        (self.root / "Cargo.toml").write_text('[workspace.dependencies]\nwasm-bindgen = "=0.2.128"\n')
        errors = POLICY.check(self.root)
        for name in ("examples/web/build.sh", "examples/web/README.md"):
            with self.subTest(name=name):
                self.assertIn(f"{name}: wasm-bindgen CLI 0.2.127 must equal the workspace pin 0.2.128", errors)
        (web / "build.sh").write_text("cargo build\n")
        (web / "README.md").write_text("Use wasm-bindgen 0.2.128.\n")
        self.assertEqual(POLICY.check(self.root),
                         ["examples/web/build.sh: must name the wasm-bindgen 0.2.128 CLI"])
        (self.root / "Cargo.toml").write_text("[workspace.dependencies]\n")
        self.assertIn("examples/web/README.md: names a wasm-bindgen CLI but the workspace has no wasm-bindgen pin",
                      POLICY.check(self.root))


if __name__ == "__main__":
    unittest.main()
