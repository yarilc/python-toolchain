"""Host unit tests for python-toolchain recipe, mirror profile, and build.sh."""

import atexit
import json
import os
from pathlib import Path
import re
import shutil
import stat
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
KIT = 'python-toolchain'
VERSION = (ROOT / 'VERSION').read_text(encoding='utf-8').strip()
# The variables of a Hull session that provides the guest cache and scratch.
SESSION = {'PATH': os.environ.get('PATH', '/usr/bin:/bin'),
           'HULL_CACHE_DIR': '/hull-cache', 'HULL_SCRATCH_DIR': '/hull-scratch'}
MAINTAINERS = '\n## Maintainers: working from a clone\n'
# The Hull wrappers that the registration hint of both build scripts names.
WRAPPERS = 'hull-core, hull-amber, hull-cobalt, hull-jade, hull-opal, hull-quartz or hull-slate'
BUILD_SH = ROOT / 'build.sh'
PYTHON_RECIPE = ROOT / 'recipes/python3.13.x86_64.json'
PYTHON_ARM64_RECIPE = ROOT / 'recipes/python3.13.aarch64.json'
MIRROR_PROFILE = ROOT / 'mirrors/pypi.json'


def path_is_trusted(path):
    """Return True when path and every existing ancestor satisfy sandbox trusted()."""
    uid = os.getuid()
    resolved = path.resolve(strict=False)
    for candidate in (path, *path.parents, resolved, *resolved.parents):
        if not os.path.lexists(candidate):
            continue
        info = os.stat(candidate)
        if info.st_uid not in (0, uid) or (info.st_mode & 0o022):
            return False
    return True


def trusted_temp_root():
    """Find a writable directory with trusted ancestors, or return None."""
    candidates = []
    for var in ('PYTHON_TOOLCHAIN_TEST_TMPDIR', 'HULL_TEST_TMPDIR'):
        value = os.environ.get(var, '').strip()
        if value:
            candidates.append(Path(value))
    home = Path.home()
    candidates.extend([home / '.cache', home, Path(tempfile.gettempdir())])
    for candidate in candidates:
        try:
            candidate.mkdir(mode=0o700, parents=True, exist_ok=True)
        except OSError:
            continue
        if candidate.is_dir() and os.access(candidate, os.W_OK | os.X_OK) and path_is_trusted(candidate):
            return candidate
    return None


_ASSEMBLED_REFERENCES = {}


def _resolve_reference_tree(checkout):
    """Return an assembled hull-core tree when checkout is the hull monorepo."""
    if (checkout / 'agent' / 'profile.json').is_file():
        return checkout
    if not (
        (checkout / 'tools' / 'assemble.py').is_file()
        and (checkout / 'products' / 'hull-core' / 'agent' / 'profile.json').is_file()
    ):
        return checkout
    key = str(checkout.resolve())
    cached = _ASSEMBLED_REFERENCES.get(key)
    if cached is not None and (cached / 'agent' / 'profile.json').is_file():
        return cached
    dest = Path(tempfile.mkdtemp(prefix='hull-ref-'))
    os.chmod(dest, 0o700)
    atexit.register(shutil.rmtree, dest, True)
    subprocess.run(
        [sys.executable, '-I', str(checkout / 'tools' / 'assemble.py'), 'build', 'hull-core', '--output', str(dest)],
        check=True,
        capture_output=True,
        text=True,
    )
    tree = dest / 'hull-core'
    _ASSEMBLED_REFERENCES[key] = tree
    return tree


def find_sandbox_container():
    """Locate sibling hull checkout for real cross-validation, if present."""
    override = os.environ.get('HULL_REFERENCE_DIR', '').strip()
    candidates = [Path(override)] if override else []
    candidates.append(ROOT.parent / 'hull')
    for candidate in candidates:
        if (candidate / 'setup/toolchains.py').is_file() and (candidate / 'setup/mirrors.py').is_file():
            return _resolve_reference_tree(candidate)
    return None


class RecipeAndMirrorTests(unittest.TestCase):
    def test_python313_recipe_is_pinned_schema_2(self):
        recipe = json.loads(PYTHON_RECIPE.read_text(encoding='utf-8'))
        self.assertEqual(recipe['schema'], 2)
        self.assertEqual(recipe['name'], 'python3.13')
        self.assertEqual(recipe['version'], '3.13.18+20261215')
        self.assertIs(recipe['default'], False)
        self.assertEqual(recipe['path'], ['bin'])
        self.assertEqual(recipe['env'], {'PIP_CACHE_DIR': {'value': '/hull-cache/pip'}})
        self.assertEqual(recipe['registries'], ['pypi'])
        self.assertEqual(recipe['check'], ['python3.13', '--version'])
        self.assertEqual(recipe['sources'], [{
            'url': (
                'https://github.com/astral-sh/python-build-standalone/releases/download/20261215/'
                'cpython-3.13.18%2B20261215-x86_64-unknown-linux-gnu-install_only.tar.gz'
            ),
            'sha256': 'f047c0214cc4e037b2189b0d48be9e499bb51d8342fe981d4584b2e1414f9740',
            'strip_components': 1,
        }])
        self.assertTrue(all(0 < len(note) <= 300 for note in recipe['notes']))
        self.assertTrue(any('env.sh' in note and 'venv' in note for note in recipe['notes']))
        self.assertTrue(any('--hull-mirror add <file>' in note for note in recipe['notes']))

    def test_python313_aarch64_recipe_is_pinned_schema_2(self):
        x86 = json.loads(PYTHON_RECIPE.read_text(encoding='utf-8'))
        arm = json.loads(PYTHON_ARM64_RECIPE.read_text(encoding='utf-8'))
        self.assertEqual(arm['sources'], [{
            'url': (
                'https://github.com/astral-sh/python-build-standalone/releases/download/20261215/'
                'cpython-3.13.18%2B20261215-aarch64-unknown-linux-gnu-install_only.tar.gz'
            ),
            'sha256': 'afa942232391bfac4d2be350fc27cb5d9cff324ec3f1e6c512d7d3d9d59d8737',
            'strip_components': 1,
        }])
        for key in ('schema', 'name', 'version', 'path', 'env', 'registries', 'notes', 'check', 'default'):
            self.assertEqual(arm[key], x86[key], f'mismatch in {key}')

    def test_recipes_keep_data_off_memory_and_home_storage(self):
        # toolchain-kit-storage: caches go to /hull-cache, executed data to /hull-scratch.
        for path in (PYTHON_RECIPE, PYTHON_ARM64_RECIPE):
            recipe = json.loads(path.read_text(encoding='utf-8'))
            self.assertNotIn('TMPDIR', recipe['env'], f'{path.name} sets TMPDIR')
            for name, item in recipe['env'].items():
                with self.subTest(recipe=path.name, variable=name):
                    self.assertNotRegex(item.get('value', ''), r'(^|[\s=:])(/tmp|/var/tmp|/hull-home)(/|:|\s|$)',
                                        f'{path.name}: {name} names /tmp, /var/tmp or /hull-home')

    def test_pypi_mirror_profile_is_reviewed_public_schema_1(self):
        profile = json.loads(MIRROR_PROFILE.read_text(encoding='utf-8'))
        self.assertEqual(profile, {
            'schema': 1,
            'name': 'pypi',
            'revision': '1',
            'default': False,
            'upstreams': [{
                'id': 'pypi',
                'ecosystem': 'pypi',
                'base_url': 'https://pypi.org/',
                'artifact_bases': [{
                    'base_url': 'https://files.pythonhosted.org/packages/',
                }],
            }],
        })

    def test_repo_text_files_use_lf_and_no_bom(self):
        patterns = ('.gitignore', '.gitattributes', 'build.sh', 'build.ps1', 'README.md',
                    'recipes/*.json', 'mirrors/*.json', 'tests/*.py', 'tests/*.sh', 'tests/*.ps1')
        checked = 0
        for pattern in patterns:
            for path in sorted(ROOT.glob(pattern)):
                if not path.is_file():
                    continue
                checked += 1
                raw = path.read_bytes()
                self.assertNotIn(b'\r', raw, f'CRLF found in {path.relative_to(ROOT)}')
                self.assertFalse(raw.startswith(b'\xef\xbb\xbf'), f'UTF-8 BOM found in {path.relative_to(ROOT)}')
        self.assertGreaterEqual(checked, 5)


class BuildShTests(unittest.TestCase):
    def setUp(self):
        self.trusted_root = trusted_temp_root()
        if self.trusted_root is not None:
            self.tmp = tempfile.TemporaryDirectory(prefix='python-tc-test-', dir=str(self.trusted_root))
            self.addCleanup(self.tmp.cleanup)
            self.work = Path(self.tmp.name)
            os.chmod(self.work, 0o700)
        else:
            self.work = None

    def require_trusted_work(self):
        if self.work is None:
            self.skipTest('No private trusted temp root found; set PYTHON_TOOLCHAIN_TEST_TMPDIR to a 0700 directory')
        return self.work

    def run_build(self, *args, script=BUILD_SH, env=None, cwd=None):
        run_env = dict(os.environ) if env is None else dict(env)
        return subprocess.run(
            ['bash', str(script), *args],
            cwd=str(cwd or script.parent),
            env=run_env,
            capture_output=True,
            text=True,
            timeout=30,
        )

    def base_env(self, home):
        return {
            'PATH': os.environ.get('PATH', '/usr/bin:/bin'),
            'HOME': str(home),
        }

    def test_help_exits_zero(self):
        result = self.run_build('--help')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('--arch', result.stdout)
        self.assertIn('--mirror-name', result.stdout)
        self.assertIn('--mirror-default', result.stdout)

    def test_default_install_creates_0700_dir_and_separate_registration_hints(self):
        work = self.require_trusted_work()
        home = work / 'home'
        home.mkdir(mode=0o700)
        result = self.run_build('--arch', 'x86_64', env=self.base_env(home))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn(f'any sandbox wrapper ({WRAPPERS})', result.stdout)

        out_dir = home / '.config/python-toolchain'
        recipe_out = out_dir / 'python3.13-3.13.18+20261215.json'
        mirror_out = out_dir / 'pypi-mirror-1.json'
        self.assertTrue(out_dir.is_dir())
        self.assertEqual(stat.S_IMODE(out_dir.stat().st_mode), 0o700)
        self.assertEqual(recipe_out.read_bytes(), PYTHON_RECIPE.read_bytes())
        self.assertEqual(mirror_out.read_bytes(), MIRROR_PROFILE.read_bytes())
        self.assertEqual(
            sorted(p.name for p in out_dir.iterdir()),
            ['pypi-mirror-1.json', 'python3.13-3.13.18+20261215.json'],
        )
        tc_idx = result.stdout.find('--hull-toolchain add ' + str(recipe_out))
        mirror_idx = result.stdout.find('--hull-mirror add ' + str(mirror_out))
        self.assertGreater(tc_idx, -1)
        self.assertGreater(mirror_idx, tc_idx)
        self.assertIn('hull-core --hull-mirror verify pypi', result.stdout)
        self.assertIn('.hull-mirrors.json', result.stdout)

    def test_xdg_config_home_arch_normalization_and_special_chars(self):
        work = self.require_trusted_work()
        home = work / 'home'
        xdg = work / 'xdg'
        home.mkdir(mode=0o700)
        xdg.mkdir(mode=0o700)
        env = self.base_env(home)
        env['XDG_CONFIG_HOME'] = str(xdg)
        result = self.run_build('--arch', 'amd64', env=env)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue((xdg / 'python-toolchain/python3.13-3.13.18+20261215.json').is_file())
        self.assertTrue((xdg / 'python-toolchain/pypi-mirror-1.json').is_file())

        spaced = work / "operator's python dir"
        result = self.run_build('--arch', 'x64', '--recipe-dir', str(spaced), env=env)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("operator'\"'\"'s python dir/python3.13-3.13.18+20261215.json", result.stdout)
        self.assertIn("operator'\"'\"'s python dir/pypi-mirror-1.json", result.stdout)

    def test_atomic_reinstall_replaces_both_files(self):
        work = self.require_trusted_work()
        out_dir = work / 'out'
        out_dir.mkdir(mode=0o700)
        for name in ('python3.13-3.13.18+20261215.json', 'pypi-mirror-1.json'):
            (out_dir / name).write_text('{"stale": true}\n', encoding='utf-8')
        result = self.run_build('--arch', 'x86_64', '--recipe-dir', str(out_dir), env=self.base_env(work))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual((out_dir / 'python3.13-3.13.18+20261215.json').read_bytes(), PYTHON_RECIPE.read_bytes())
        self.assertEqual((out_dir / 'pypi-mirror-1.json').read_bytes(), MIRROR_PROFILE.read_bytes())
        self.assertEqual(len(list(out_dir.iterdir())), 2)

    def test_aarch64_and_arm64_install_exact_aarch64_recipe(self):
        work = self.require_trusted_work()
        for arch_arg in ('aarch64', 'arm64'):
            with self.subTest(arch=arch_arg):
                out_dir = work / f'out-{arch_arg}'
                result = self.run_build('--arch', arch_arg, '--recipe-dir', str(out_dir), env=self.base_env(work))
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual((out_dir / 'python3.13-3.13.18+20261215.json').read_bytes(),
                                 PYTHON_ARM64_RECIPE.read_bytes())
                self.assertEqual((out_dir / 'pypi-mirror-1.json').read_bytes(), MIRROR_PROFILE.read_bytes())
                self.assertIn('; aarch64;', result.stdout)

    def test_unsupported_architecture_fails_without_writing(self):
        work = self.require_trusted_work()
        out_dir = work / 'arch-out'
        for bad_arch in ('riscv64', 'ppc64le'):
            with self.subTest(arch=bad_arch):
                result = self.run_build('--arch', bad_arch, '--recipe-dir', str(out_dir), env=self.base_env(work))
                self.assertNotEqual(result.returncode, 0)
                self.assertIn('aarch64', result.stderr)
                self.assertIn('x86_64', result.stderr)
                self.assertFalse(out_dir.exists())

    def test_refuses_root_user(self):
        work = self.require_trusted_work()
        fake_bin = work / 'fake-bin'
        fake_bin.mkdir(mode=0o700)
        fake_id = fake_bin / 'id'
        fake_id.write_text('#!/bin/sh\necho 0\n', encoding='utf-8')
        os.chmod(fake_id, 0o755)
        out_dir = work / 'root-out'
        env = self.base_env(work)
        env['PATH'] = f"{fake_bin}:{env['PATH']}"
        result = self.run_build('--arch', 'x86_64', '--recipe-dir', str(out_dir), env=env)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('root', result.stderr.lower())
        self.assertFalse(out_dir.exists())

    def test_refuses_recipe_dir_inside_kit(self):
        for target in (ROOT, ROOT / 'nested-recipes'):
            with self.subTest(target=target):
                result = self.run_build('--arch', 'x86_64', '--recipe-dir', str(target))
                self.assertNotEqual(result.returncode, 0)
                self.assertIn('inside the kit', result.stderr)

    def test_refuses_untrusted_ancestor_and_symlink_recipe_dir(self):
        result = self.run_build('--arch', 'x86_64', '--recipe-dir', '/tmp/python-toolchain-untrusted-test')
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('unsafe directory permissions', result.stderr)

        work = self.require_trusted_work()
        gw = work / 'gw-parent'
        gw.mkdir(mode=0o700)
        os.chmod(gw, 0o775)
        target = gw / 'out'
        result = self.run_build('--arch', 'x86_64', '--recipe-dir', str(target), env=self.base_env(work))
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('chmod 700', result.stderr)
        self.assertFalse(target.exists())

        real_dir = work / 'real-out'
        real_dir.mkdir(mode=0o700)
        link_dir = work / 'link-out'
        link_dir.symlink_to(real_dir)
        result = self.run_build('--arch', 'x86_64', '--recipe-dir', str(link_dir), env=self.base_env(work))
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('symlink', result.stderr)

    def test_kit_cloned_in_home_uses_tests_as_register_dir(self):
        work = self.require_trusted_work()
        home = work / 'home'
        home.mkdir(mode=0o700)
        kit_copy = home / 'python-toolchain'
        (kit_copy / 'recipes').mkdir(parents=True)
        (kit_copy / 'mirrors').mkdir(parents=True)
        (kit_copy / 'tests').mkdir(parents=True)
        shutil.copy2(BUILD_SH, kit_copy / 'build.sh')
        shutil.copy2(PYTHON_RECIPE, kit_copy / 'recipes/python3.13.x86_64.json')
        shutil.copy2(MIRROR_PROFILE, kit_copy / 'mirrors/pypi.json')
        result = self.run_build('--arch', 'x86_64', script=kit_copy / 'build.sh', env=self.base_env(home))
        self.assertEqual(result.returncode, 0, result.stderr)
        expected_cd = f'cd {kit_copy / "tests"} && '
        self.assertIn(expected_cd + 'hull-core --hull-toolchain add', result.stdout)
        self.assertIn(expected_cd + 'hull-core --hull-mirror add', result.stdout)

    def test_kit_in_home_without_tests_directory_is_refused(self):
        work = self.require_trusted_work()
        home = work / 'home'
        home.mkdir(mode=0o700)
        kit_copy = home / f'{KIT}-v{VERSION}'
        (kit_copy / 'recipes').mkdir(parents=True)
        (kit_copy / 'mirrors').mkdir(parents=True)
        shutil.copy2(BUILD_SH, kit_copy / 'build.sh')
        shutil.copy2(PYTHON_RECIPE, kit_copy / 'recipes/python3.13.x86_64.json')
        shutil.copy2(MIRROR_PROFILE, kit_copy / 'mirrors/pypi.json')
        result = self.run_build('--arch', 'x86_64', script=kit_copy / 'build.sh', env=self.base_env(home))
        self.assertNotEqual(result.returncode, 0)
        self.assertIn(f'the kit has no tests directory ({kit_copy / "tests"}); move the kit into a subdirectory '
                      'such as ~/kits/ and run the build again', result.stderr)
        self.assertEqual(sorted(path.name for path in home.iterdir()), [kit_copy.name])

    def test_custom_mirror_name_default_preserves_artifact_bases_and_no_register_hint(self):
        work = self.require_trusted_work()
        out_dir = work / 'custom-mirror'
        result = self.run_build(
            '--arch', 'x86_64',
            '--recipe-dir', str(out_dir),
            '--mirror-name', 'corporate-pypi',
            '--mirror-default',
            '--no-register-hint',
            env=self.base_env(work),
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        mirror_out = out_dir / 'corporate-pypi-mirror-1.json'
        raw = mirror_out.read_bytes()
        self.assertNotIn(b'\r', raw)
        self.assertFalse(raw.startswith(b'\xef\xbb\xbf'))
        data = json.loads(raw.decode('utf-8'))
        self.assertEqual(data['name'], 'corporate-pypi')
        self.assertIs(data['default'], True)
        self.assertEqual(data['upstreams'], [{
            'id': 'pypi',
            'ecosystem': 'pypi',
            'base_url': 'https://pypi.org/',
            'artifact_bases': [{'base_url': 'https://files.pythonhosted.org/packages/'}],
        }])
        self.assertNotIn('--hull-toolchain add', result.stdout)
        self.assertNotIn('--hull-mirror add', result.stdout)

    def test_rejects_invalid_mirror_name_without_writing(self):
        work = self.require_trusted_work()
        out_dir = work / 'bad-mirror'
        for bad in ('BadName', '', '../escape', 'my pypi'):
            with self.subTest(bad=bad):
                result = self.run_build('--arch', 'x86_64', '--recipe-dir', str(out_dir),
                                        '--mirror-name', bad, env=self.base_env(work))
                self.assertNotEqual(result.returncode, 0)
                self.assertFalse(out_dir.exists())


class SandboxCrossValidationTests(unittest.TestCase):
    def test_installed_files_pass_sandbox_container_validation(self):
        sandbox_root = find_sandbox_container()
        if sandbox_root is None:
            self.skipTest('Sibling hull checkout not found; set HULL_REFERENCE_DIR to cross-validate')
        trusted_root = trusted_temp_root()
        if trusted_root is None:
            self.skipTest('No private trusted temp root found; set PYTHON_TOOLCHAIN_TEST_TMPDIR to a 0700 directory')

        with tempfile.TemporaryDirectory(prefix='python-tc-xval-', dir=str(trusted_root)) as raw_tmp:
            work = Path(raw_tmp)
            os.chmod(work, 0o700)
            home = work / 'home'
            home.mkdir(mode=0o700)
            xdg_data = work / 'xdg-data'
            xdg_data.mkdir(mode=0o700)

            kit_copy = home / 'python-toolchain'
            (kit_copy / 'recipes').mkdir(parents=True)
            (kit_copy / 'mirrors').mkdir(parents=True)
            (kit_copy / 'tests').mkdir(parents=True)
            shutil.copy2(BUILD_SH, kit_copy / 'build.sh')
            shutil.copy2(PYTHON_RECIPE, kit_copy / 'recipes/python3.13.x86_64.json')
            shutil.copy2(PYTHON_ARM64_RECIPE, kit_copy / 'recipes/python3.13.aarch64.json')
            shutil.copy2(MIRROR_PROFILE, kit_copy / 'mirrors/pypi.json')

            env = {
                'PATH': os.environ.get('PATH', '/usr/bin:/bin'),
                'HOME': str(home),
                'XDG_DATA_HOME': str(xdg_data),
            }
            res = subprocess.run(
                ['bash', str(kit_copy / 'build.sh'), '--arch', 'x86_64'],
                cwd=str(kit_copy),
                env=env,
                capture_output=True,
                text=True,
                timeout=30,
            )
            self.assertEqual(res.returncode, 0, res.stderr)

            custom_res = subprocess.run(
                ['bash', str(kit_copy / 'build.sh'), '--arch', 'x86_64',
                 '--mirror-name', 'corporate-pypi', '--mirror-default', '--no-register-hint'],
                cwd=str(kit_copy),
                env=env,
                capture_output=True,
                text=True,
                timeout=30,
            )
            self.assertEqual(custom_res.returncode, 0, custom_res.stderr)

            arm_dir = work / 'arm64-out'
            arm_res = subprocess.run(
                ['bash', str(kit_copy / 'build.sh'), '--arch', 'aarch64', '--recipe-dir', str(arm_dir),
                 '--no-register-hint'],
                cwd=str(kit_copy),
                env=env,
                capture_output=True,
                text=True,
                timeout=30,
            )
            self.assertEqual(arm_res.returncode, 0, arm_res.stderr)

            out_dir = home / '.config/python-toolchain'
            recipe_out = out_dir / 'python3.13-3.13.18+20261215.json'
            arm_recipe_out = arm_dir / 'python3.13-3.13.18+20261215.json'
            mirror_out = out_dir / 'pypi-mirror-1.json'
            custom_mirror_out = out_dir / 'corporate-pypi-mirror-1.json'

            checker = """
import os, sys
from pathlib import Path

sandbox = Path(sys.argv[1])
recipe_path = Path(sys.argv[2])
arm_recipe_path = Path(sys.argv[3])
mirror_path = Path(sys.argv[4])
custom_mirror_path = Path(sys.argv[5])
client_dir = Path(sys.argv[6])

sys.path.insert(0, str(sandbox / 'setup'))
sys.path.insert(0, str(sandbox / 'network'))

import toolchains
import mirrors
import mirror_settings

for path in (recipe_path, arm_recipe_path):
    toolchains.check_recipe_location(path, os.environ)
    recipe = toolchains.load_recipe(path)
    assert recipe['name'] == 'python3.13' and recipe['default'] is False

assert mirrors.main(['add', str(mirror_path)], env=os.environ) == 0
assert mirrors.main(['add', str(custom_mirror_path)], env=os.environ) == 0

lib = mirrors.library_path(os.environ)
installed = mirrors.installed_profiles(lib)
assert set(installed) == {'pypi', 'corporate-pypi'}, installed
assert installed['pypi']['default'] is False
assert installed['corporate-pypi']['default'] is True

pip_env = mirror_settings.settings(client_dir, {'pypi': installed['pypi']})
assert pip_env == {
    'PIP_INDEX_URL': 'http://127.0.0.1:18081/mirror/pypi/pypi/simple/',
    'PIP_EXTRA_INDEX_URL': '',
}, pip_env
"""
            xval = subprocess.run(
                [sys.executable, '-I', '-c', checker,
                 str(sandbox_root), str(recipe_out), str(arm_recipe_out), str(mirror_out),
                 str(custom_mirror_out), str(work / 'client')],
                cwd=str(kit_copy / 'tests'),
                env=env,
                capture_output=True,
                text=True,
                timeout=30,
            )
            self.assertEqual(xval.returncode, 0, xval.stdout + '\n' + xval.stderr)


class SmokeScriptTests(unittest.TestCase):
    def setUp(self):
        root = trusted_temp_root()
        self.tmp = tempfile.TemporaryDirectory(prefix='python-tc-smoke-', dir=str(root) if root is not None else None)
        self.addCleanup(self.tmp.cleanup)
        self.work = Path(self.tmp.name)

    def make_fake_toolchain(self):
        tc_root = self.work / 'toolchains'
        py_bin = tc_root / 'python3.13/bin'
        py_bin.mkdir(parents=True)
        host_py = sys.executable

        fake_py = py_bin / 'python3.13'
        fake_py.write_text(
            '#!/usr/bin/env bash\n'
            'set -euo pipefail\n'
            f'HOST_PY={json.dumps(host_py)}\n'
            'if [ "${1:-}" = "--version" ]; then\n'
            '  echo "Python 3.13.18"\n'
            '  exit 0\n'
            'fi\n'
            'if [ "${1:-}" = "-c" ]; then\n'
            '  exec "$HOST_PY" -c "$2"\n'
            'fi\n'
            'if [ "${1:-}" = "-m" ] && [ "${2:-}" = "venv" ]; then\n'
            '  venv_dir=$3\n'
            '  mkdir -p "$venv_dir/bin"\n'
            '  cat > "$venv_dir/bin/python" <<\'VENVPY\'\n'
            '#!/usr/bin/env bash\n'
            'set -euo pipefail\n'
            'venv_root=$(cd -- "$(dirname -- "$0")/.." && pwd -P)\n'
            'if [ "${1:-}" = "-c" ]; then\n'
            '  echo "venv-ok"\n'
            '  exit 0\n'
            'fi\n'
            'if [ "${1:-}" = "-m" ] && [ "${2:-}" = "pip" ] && [ "${3:-}" = "--version" ]; then\n'
            '  echo "pip 25.0 from $venv_root/lib/python3.13/site-packages/pip (python 3.13)"\n'
            '  exit 0\n'
            'fi\n'
            'if [ "${1:-}" = "-m" ] && [ "${2:-}" = "pip" ] && [ "${3:-}" = "install" ]; then\n'
            '  shift 3\n'
            '  seen_no_cache=0\n'
            '  pkg=""\n'
            '  while (($#)); do\n'
            '    case "$1" in\n'
            '      --no-cache-dir) seen_no_cache=1; shift ;;\n'
            '      --disable-pip-version-check) shift ;;\n'
            '      --) shift; pkg=${1:-}; shift ;;\n'
            '      *) pkg=$1; shift ;;\n'
            '    esac\n'
            '  done\n'
            '  [ "$seen_no_cache" = 1 ] && [ -n "$pkg" ] || exit 1\n'
            '  printf "%s\\n" "$pkg" > "$venv_root/.installed"\n'
            '  exit 0\n'
            'fi\n'
            'if [ "${1:-}" = "-" ] && [ -n "${2:-}" ]; then\n'
            '  cat >/dev/null\n'
            '  grep -Fxq "$2" "$venv_root/.installed" || exit 1\n'
            '  echo "installed $2 0.0.test"\n'
            '  exit 0\n'
            'fi\n'
            'exit 1\n'
            'VENVPY\n'
            '  chmod 0755 "$venv_dir/bin/python"\n'
            '  exit 0\n'
            'fi\n'
            'exit 1\n',
            encoding='utf-8',
        )
        os.chmod(fake_py, 0o755)
        (py_bin / 'python3').symlink_to(fake_py)

        (tc_root / 'python3.13/env.sh').write_text(
            "export PIP_CACHE_DIR='/hull-cache/pip'\n"
            f"export PATH='{py_bin}':\"$PATH\"\n",
            encoding='utf-8',
        )
        return tc_root

    def test_smoke_python_reports_missing_toolchain_with_no_leftovers(self):
        workspace = self.work / 'ws-missing'
        workspace.mkdir()
        env = {**SESSION, 'HULL_TOOLCHAINS_MOUNT': str(self.work / 'missing')}
        result = subprocess.run(['bash', str(ROOT / 'tests/smoke-python.sh')], cwd=str(workspace),
                                env=env, capture_output=True, text=True, timeout=30)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('python3.13', result.stderr)
        self.assertIn('README.md', result.stderr)
        self.assertEqual(list(workspace.iterdir()), [])

    def test_smoke_python_refuses_shadowed_runtime_python3(self):
        tc_root = self.make_fake_toolchain()
        workspace = self.work / 'ws-shadow'
        workspace.mkdir()
        env = {
            **SESSION,
            'PATH': f"{tc_root / 'python3.13/bin'}:{os.environ.get('PATH', '/usr/bin:/bin')}",
            'HULL_TOOLCHAINS_MOUNT': str(tc_root),
        }
        result = subprocess.run(['bash', str(ROOT / 'tests/smoke-python.sh')], cwd=str(workspace),
                                env=env, capture_output=True, text=True, timeout=30)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('shadowed', result.stderr)
        self.assertEqual(list(workspace.iterdir()), [])

    def test_smoke_python_passes_with_fake_toolchain_and_cleans_up(self):
        tc_root = self.make_fake_toolchain()
        workspace = self.work / 'ws-ok'
        workspace.mkdir()
        env = {**SESSION, 'HULL_TOOLCHAINS_MOUNT': str(tc_root)}
        result = subprocess.run(['bash', str(ROOT / 'tests/smoke-python.sh')], cwd=str(workspace),
                                env=env, capture_output=True, text=True, timeout=30)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('Python offline smoke test passed (python3.13 3.13.18+20261215).', result.stdout)
        self.assertEqual(list(workspace.iterdir()), [])

    def test_smoke_tests_require_hull_cache_and_scratch(self):
        tc_root = self.make_fake_toolchain()
        workspace = self.work / 'ws-guard'
        workspace.mkdir()
        for script in ('tests/smoke-python.sh', 'tests/smoke-pypi-mirror.sh'):
            for missing in ('HULL_CACHE_DIR', 'HULL_SCRATCH_DIR'):
                with self.subTest(script=script, missing=missing):
                    env = {**SESSION, 'HULL_TOOLCHAINS_MOUNT': str(tc_root)}
                    del env[missing]
                    result = subprocess.run(['bash', str(ROOT / script)], cwd=str(workspace),
                                            env=env, capture_output=True, text=True, timeout=30)
                    self.assertNotEqual(result.returncode, 0)
                    self.assertIn('HULL_CACHE_DIR=/hull-cache and HULL_SCRATCH_DIR=/hull-scratch', result.stderr)
                    self.assertIn('README prerequisites', result.stderr)
                    self.assertEqual(list(workspace.iterdir()), [])

    def test_smoke_pypi_mirror_checks_env_and_cleans_up(self):
        tc_root = self.make_fake_toolchain()
        workspace = self.work / 'ws-mirror'
        workspace.mkdir()
        base = {
            **SESSION,
            'HULL_TOOLCHAINS_MOUNT': str(tc_root),
        }

        no_index = subprocess.run(['bash', str(ROOT / 'tests/smoke-pypi-mirror.sh')], cwd=str(workspace),
                                  env=base, capture_output=True, text=True, timeout=30)
        self.assertNotEqual(no_index.returncode, 0)
        self.assertIn('PIP_INDEX_URL', no_index.stderr)
        self.assertIn('.hull-mirrors.json', no_index.stderr)

        extra_index = subprocess.run(
            ['bash', str(ROOT / 'tests/smoke-pypi-mirror.sh')], cwd=str(workspace),
            env={
                **base,
                'PIP_INDEX_URL': 'http://127.0.0.1:18081/mirror/pypi/pypi/simple/',
                'PIP_EXTRA_INDEX_URL': 'https://evil.example/simple/',
            },
            capture_output=True, text=True, timeout=30,
        )
        self.assertNotEqual(extra_index.returncode, 0)
        self.assertIn('PIP_EXTRA_INDEX_URL', extra_index.stderr)

        bad_spec = subprocess.run(
            ['bash', str(ROOT / 'tests/smoke-pypi-mirror.sh'), '--index-url=https://evil.example'],
            cwd=str(workspace),
            env={**base, 'PIP_INDEX_URL': 'http://127.0.0.1:18081/mirror/pypi/pypi/simple/'},
            capture_output=True, text=True, timeout=30,
        )
        self.assertNotEqual(bad_spec.returncode, 0)
        self.assertIn('Invalid package specification', bad_spec.stderr)

        ok = subprocess.run(
            ['bash', str(ROOT / 'tests/smoke-pypi-mirror.sh')], cwd=str(workspace),
            env={
                **base,
                'PIP_INDEX_URL': 'http://127.0.0.1:18081/mirror/pypi/pypi/simple/',
                'PIP_EXTRA_INDEX_URL': '',
            },
            capture_output=True, text=True, timeout=30,
        )
        self.assertEqual(ok.returncode, 0, ok.stderr)
        self.assertIn('PyPI mirror smoke test passed (packaging).', ok.stdout)
        self.assertEqual(list(workspace.iterdir()), [])


class ReadmeTests(unittest.TestCase):
    def test_readme_covers_platforms_non_default_mirror_and_smoke_tests(self):
        text = (ROOT / 'README.md').read_text(encoding='utf-8')
        for expected in (
            'Linux and WSL2',
            'Windows (Podman Machine)',
            'macOS (Apple Silicon Podman Machine)',
            'recipes/python3.13.x86_64.json',
            'recipes/python3.13.aarch64.json',
            'afa942232391bfac4d2be350fc27cb5d9cff324ec3f1e6c512d7d3d9d59d8737',
            'mirrors/pypi.json',
            'aarch64',
            './build.sh',
            '.\\build.ps1',
            '--arch',
            '--recipe-dir',
            '--mirror-name',
            '--mirror-default',
            '--no-register-hint',
            '-MirrorDefault',
            '--hull-toolchain add',
            '--hull-toolchain remove python3.13',
            '--hull-mirror add',
            '--hull-mirror verify pypi',
            '--hull-mirror remove pypi',
            '/toolchains/python3.13/env.sh',
            'python3.13 -m venv .venv',
            'PIP_CACHE_DIR=/hull-cache/pip',
            'PIP_INDEX_URL',
            'PIP_EXTRA_INDEX_URL',
            '.hull-mirrors.json',
            'host CA trust',
            'tests/smoke-python.sh',
            'tests/smoke-pypi-mirror.sh',
            'tests\\build_ps1_tests.ps1',
            'PYTHON_TOOLCHAIN_TEST_TMPDIR',
        ):
            with self.subTest(expected=expected):
                self.assertIn(expected, text)
        self.assertNotIn('hull-ref-', text)
        self.assertNotIn('cd ~ &&', text)
        self.assertNotIn('cd "$HOME" &&', text)


    def test_readme_describes_libraries_and_podman_machine_recreation(self):
        text = (ROOT / 'README.md').read_text(encoding='utf-8')

        def section(heading):
            start = text.index(heading + '\n')
            match = re.search(r'^(?:##|###) ', text[start + len(heading) + 1:], re.M)
            end = start + len(heading) + 1 + match.start() if match else len(text)
            return text[start:end]

        operators = section('## Operators')
        windows = section('### Windows (Podman Machine)')
        macos = section('### macOS (Apple Silicon Podman Machine)')
        for expected in (
            '~/.local/share/hull-toolchains',
            '~/.local/share/hull-mirrors',
            'standalone WSL2',
            '%USERPROFILE%\\.config\\hull\\shared\\',
            '~/.config/hull/shared/',
        ):
            with self.subTest(section='Operators', expected=expected):
                self.assertIn(expected, operators)
        for expected in (
            '%USERPROFILE%\\.config\\hull\\shared\\mirrors\\',
            '%USERPROFILE%\\.config\\hull\\shared\\toolchains\\',
            'hull-core --hull-toolchain restore',
            'podman machine stop hull',
            'podman machine set hull --import-native-ca',
            'podman machine start hull',
        ):
            with self.subTest(section='Windows', expected=expected):
                self.assertIn(expected, windows)
        for expected in (
            '~/.config/hull/shared/mirrors/',
            '~/.config/hull/shared/toolchains/',
            'hull-core --hull-toolchain restore',
        ):
            with self.subTest(section='macOS', expected=expected):
                self.assertIn(expected, macos)
        with self.subTest(section='README'):
            self.assertNotIn('its toolchain and mirror libraries are removed', text)
            self.assertNotRegex(text, r'podman machine (?:stop|start|set)(?! hull\b)')

    def test_readme_names_the_minimum_hull_in_every_platform_section(self):
        text = (ROOT / 'README.md').read_text(encoding='utf-8')
        for title in ('### Linux and WSL2', '### Windows (Podman Machine)',
                      '### macOS (Apple Silicon Podman Machine)'):
            start = text.index(title + '\n')
            match = re.search(r'^(?:##|###) ', text[start + len(title) + 1:], re.M)
            end = start + len(title) + 1 + match.start() if match else len(text)
            section = text[start:end]
            for expected in ('**a Hull release at `v1.2.0` or later**',
                             'HULL_CACHE_DIR=/hull-cache',
                             'HULL_SCRATCH_DIR=/hull-scratch',
                             'echo "$HULL_CACHE_DIR $HULL_SCRATCH_DIR"'):
                with self.subTest(section=title, expected=expected):
                    self.assertIn(expected, section)

    def test_readme_installs_the_release_of_version(self):
        text = (ROOT / 'README.md').read_text(encoding='utf-8')
        operator, heading, maintainers = text.partition(MAINTAINERS)
        self.assertTrue(heading, 'missing maintainer section')
        for repo_only in ('git clone', 'git pull', 'tests/', 'tests\\', 'unittest', 'this checkout'):
            with self.subTest(repo_only=repo_only):
                self.assertNotIn(repo_only, operator)
        self.assertIn(f'git clone https://github.com/yarilc/{KIT}.git', maintainers)
        self.assertIn('git pull', maintainers)
        download = f'https://github.com/yarilc/{KIT}/releases/download/v{VERSION}/'
        attestation = f'--signer-workflow yarilc/{KIT}/.github/workflows/release.yml'
        sections = {
            '### Linux and WSL2': (f'{download}{KIT}-v{VERSION}.tar.gz', f"grep ' {KIT}-v{VERSION}.tar.gz$' SHA256SUMS | sha256sum -c -",
                                   f'tar -xzf {KIT}-v{VERSION}.tar.gz', f'cd ~/kits/{KIT}-v{VERSION}'),
            '### Windows (Podman Machine)': (f'{download}{KIT}-v{VERSION}.zip', 'Get-FileHash', 'Unblock-File',
                                             f'Expand-Archive -LiteralPath {KIT}-v{VERSION}.zip -DestinationPath C:\\Kits',
                                             f'Set-Location -LiteralPath C:\\Kits\\{KIT}-v{VERSION}'),
            '### macOS (Apple Silicon Podman Machine)': (f'{download}{KIT}-v{VERSION}.tar.gz',
                                                         f"grep ' {KIT}-v{VERSION}.tar.gz$' SHA256SUMS | shasum -a 256 -c -",
                                                         f'cd ~/kits/{KIT}-v{VERSION}'),
        }
        headings = list(sections)
        for index, title in enumerate(headings):
            start = operator.index(title + '\n')
            end = operator.index('\n## ', start)
            if index + 1 < len(headings):
                end = min(end, operator.index(headings[index + 1] + '\n'))
            section = operator[start:end]
            for expected in ('#### Install from a release', f'{download}SHA256SUMS', 'gh attestation verify',
                             attestation, *sections[title]):
                with self.subTest(section=title, expected=expected):
                    self.assertIn(expected, section)
        for expected in (f'cd /home/me/kits/{KIT}-v{VERSION} && hull-core --hull-toolchain add',
                         f"Set-Location -LiteralPath 'C:\\Kits\\{KIT}-v{VERSION}'",
                         'does not prove where the archive came from', '## Upgrading and rolling back',
                         'hull-core --hull-toolchain verify python3.13'):
            with self.subTest(expected=expected):
                self.assertIn(expected, operator)


if __name__ == '__main__':
    unittest.main()
