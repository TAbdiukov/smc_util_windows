import argparse
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import time
import unittest


ROOT = Path(__file__).resolve().parents[1]
WINDOWS = os.name == 'nt'


class TdmTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix='smc mock ')
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name)
        self.install = self.base / 'install folder'
        self.install.mkdir()
        self.state = self.base / 'state'
        self.state.mkdir()
        self.events = self.base / 'events.log'
        self.writes = self.base / 'writes.log'
        self.env = os.environ.copy()
        self.env.pop('SMC_MOCK_FAIL_WRITE', None)
        self.env.pop('SMC_MOCK_DRIVER_CLOSED', None)
        self.env.update(
            SMC_MOCK_STATE=str(self.base / 'keys.bin'),
            SMC_MOCK_LOG=str(self.writes),
            SMC_MOCK_EVENTS=str(self.events),
        )

        if WINDOWS:
            self.marker = self.state / 'smc_util' / 'tdm_started'
            self.env['LOCALAPPDATA'] = str(self.state)
            self.smc = self.install / ('smc_util_x86.exe' if args.arch == 'x86' else 'smc_util.exe')
            self.driver = self.install / ('InpOut32.dll' if args.arch == 'x86' else 'InpOutx64.dll')
            shutil.copy2(args.driver, self.driver)
            stub = self.install / 'shutdown.exe'
            shutil.copy2(args.shutdown, stub)
            for script in ROOT.glob('tdm_*.bat'):
                shutil.copy2(script, self.install)
        else:
            self.marker = self.state / 'tdm_started'
            self.env['SMC_TDM_STATE_DIR'] = str(self.state)
            self.env['SMC_TDM_OUTPUT'] = 'eDP'
            self.smc = self.install / 'SmcDumpKey'
            for script in ROOT.glob('tdm_*.sh'):
                shutil.copy2(script, self.install)
            shutil.copytree(ROOT / 'acpi', self.install / 'acpi')
            for name in ('shutdown', 'xrandr'):
                stub = self.install / name
                stub.write_text(f'#!/bin/sh\nprintf \'%s\\n\' "{name} $*" >> "$SMC_MOCK_EVENTS"\n')
                stub.chmod(0o755)

        shutil.copy2(args.binary, self.smc)
        self.env['PATH'] = str(self.install) + os.pathsep + self.env['PATH']

    def run_command(self, command, *, ok=True, env=None):
        result = subprocess.run(command, cwd=self.base, env=env or self.env,
                                stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                                stderr=subprocess.STDOUT, text=True, timeout=25)
        if ok:
            self.assertEqual(result.returncode, 0, result.stdout)
        else:
            self.assertNotEqual(result.returncode, 0, result.stdout)
        return result.stdout

    def read(self, key):
        command = [self.smc, '-k', key, '-r'] if WINDOWS else [self.smc, key]
        return self.run_command(command)

    def write(self, key, values, **options):
        if WINDOWS:
            command = [self.smc, '-k', key, '-w', ''.join(f'{n:02x}' for n in values)]
        else:
            command = [self.smc, key, *(str(n) for n in values)]
        return self.run_command(command, **options)

    def tdm(self, mode):
        if WINDOWS:
            arch = ['x86'] if args.arch == 'x86' else []
            return ['cmd.exe', '/d', '/c', 'call', self.install / f'tdm_{mode}.bat', *arch]
        return [self.install / f'tdm_{mode}.sh']

    @staticmethod
    def log(path):
        return path.read_text().splitlines() if path.exists() else []

    def test_read_and_write(self):
        self.assertIn('(bytes 01)' if WINDOWS else 'data="\\x01"', self.read('FNum'))
        self.write('MVHR', [1])
        self.assertIn('(bytes 01)' if WINDOWS else 'data="\\x01"', self.read('MVHR'))
        self.write('TST2', [18, 52])
        self.assertIn('(bytes 12 34)' if WINDOWS else 'data="\\x124"', self.read('TST2'))
        self.assertEqual(self.log(self.writes), ['write MVHR 01', 'write TST2 1234'])
        failure = self.env | {'SMC_MOCK_FAIL_WRITE': 'TST2'}
        self.write('TST2', [1, 2], ok=False, env=failure)
        self.assertIn('(bytes 12 34)' if WINDOWS else 'data="\\x124"', self.read('TST2'))
        self.assertEqual(self.log(self.writes)[-1], 'fail TST2 0102')
        if WINDOWS:
            listing = self.run_command([self.smc, '-l'])
            self.assertIn('TST2', listing)
            self.assertIn('SMC result 84', self.run_command([self.smc, '-k', 'ZZZZ', '-r'], ok=False))

    def test_toggle_on_off_on_and_ignore_stale_marker(self):
        if WINDOWS:
            self.marker.parent.mkdir()
            self.marker.write_text('previous boot')
            (self.marker.parent / 'powerbutton_pressed').write_text('previous boot|0')
        else:
            (self.install / 'tdm_started').touch()
            (self.install / 'acpi' / 'powerbutton_pressed').touch()

        start = time.monotonic()
        self.run_command(self.tdm('toggle'))
        self.assertGreaterEqual(time.monotonic() - start, 2.95)
        self.assertTrue(self.marker.is_file())
        self.run_command(self.tdm('toggle'))
        self.assertFalse(self.marker.exists())
        self.run_command(self.tdm('toggle'))
        self.assertTrue(self.marker.is_file())
        self.assertEqual(self.log(self.writes), [
            'write MVHR 01', 'write MVMR 02', 'write MVHR 00', 'write MVMR 02',
            'write MVHR 01', 'write MVMR 02',
        ])
        if not WINDOWS:
            self.assertEqual(self.log(self.events), [
                'xrandr --output eDP --off', 'xrandr --output eDP --auto',
                'xrandr --output eDP --off',
            ])

    def test_failed_mvmr_write_preserves_marker_and_display(self):
        failure = self.env | {'SMC_MOCK_FAIL_WRITE': 'MVMR'}
        self.run_command(self.tdm('on'), ok=False, env=failure)
        self.assertFalse(self.marker.exists())
        self.assertEqual(self.log(self.events), [])
        self.assertIn('(bytes 00)' if WINDOWS else 'data="\\x00"', self.read('MVMR'))
        self.run_command(self.tdm('on'))
        marker = self.marker.read_bytes()
        events = self.log(self.events)
        self.run_command(self.tdm('off'), ok=False, env=failure)
        self.assertEqual(self.marker.read_bytes(), marker)
        self.assertEqual(self.log(self.events), events)
        self.assertEqual(self.log(self.writes), [
            'write MVHR 01', 'fail MVMR 02', 'write MVHR 01', 'write MVMR 02',
            'write MVHR 00', 'fail MVMR 02',
        ])
        self.run_command(self.tdm('off'))
        self.assertFalse(self.marker.exists())

    def power_press(self):
        if WINDOWS:
            resolved = self.run_command(['powershell.exe', '-NoProfile', '-NonInteractive',
                                         '-Command', '(Get-Command shutdown.exe).Source']).strip()
            self.assertTrue(Path(resolved).samefile(self.install / 'shutdown.exe'), resolved)
            return self.tdm('toggle')
        return [self.install / 'acpi' / 'powerbutton.sh']

    def test_single_press(self):
        self.run_command(self.power_press())
        self.assertTrue(self.marker.exists())
        self.assertEqual(self.log(self.writes), ['write MVHR 01', 'write MVMR 02'])
        self.assertEqual(self.log(self.events), [] if WINDOWS else ['xrandr --output eDP --off'])

    def test_double_press_shuts_down_once(self):
        command = self.power_press()
        popen_args = dict(cwd=self.base, env=self.env, stdin=subprocess.DEVNULL,
                          stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        with subprocess.Popen(command, **popen_args) as first:
            time.sleep(0.12)
            with subprocess.Popen(command, **popen_args) as second:
                for press in (first, second):
                    output, _ = press.communicate(timeout=25)
                    self.assertEqual(press.returncode, 0, output)
        self.assertEqual(self.log(self.writes), ['write MVHR 01', 'write MVMR 02'])
        self.assertCountEqual(self.log(self.events), ['shutdown /s /t 0'] if WINDOWS else [
            'shutdown now', 'xrandr --output eDP --off',
        ])

    @unittest.skipUnless(WINDOWS, 'InpOut is used on Windows')
    def test_missing_driver_and_dll(self):
        command = [self.smc, '-k', 'FNum', '-r']
        failure = self.env | {'SMC_MOCK_DRIVER_CLOSED': '1'}
        self.assertIn('did not open', self.run_command(command, ok=False, env=failure))
        self.driver.unlink()
        self.assertIn(f'could not load {self.driver.name}', self.run_command(command, ok=False))
        self.assertEqual(self.log(self.writes), [])


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--binary', type=Path, required=True)
    if WINDOWS:
        parser.add_argument('--arch', choices=['x64', 'x86'], required=True)
        parser.add_argument('--driver', type=Path, required=True)
        parser.add_argument('--shutdown', type=Path, required=True)
    args = parser.parse_args()
    unittest.main(argv=[__file__], verbosity=2)
