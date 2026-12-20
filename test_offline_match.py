import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import numpy as np
from PIL import Image

from offline_match import demo_images


SCRIPT = Path(__file__).resolve().with_name('offline_match.py')


class OfflineCliTests(unittest.TestCase):
    def invoke(self, *args):
        env = os.environ.copy()
        for name in ('DISPLAY', 'WAYLAND_DISPLAY'):
            env.pop(name, None)
        return subprocess.run([sys.executable, str(SCRIPT), *map(str, args)],
                              cwd=self.folder, env=env, capture_output=True,
                              text=True, timeout=15)

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)
        self.frame = self.folder / 'frame.png'
        self.present = self.folder / 'reference crop.png'
        self.absent = self.folder / 'absent.png'
        frame, present, absent = demo_images(np)
        for path, pixels in ((self.frame, frame), (self.present, present),
                             (self.absent, absent)):
            Image.fromarray(pixels).save(path)

    def test_demo_with_no_display(self):
        result = self.invoke('demo')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('Present fixture: matched at (57, 39), score 1.000', result.stdout)
        self.assertIn('Absent fixture: no match', result.stdout)

    def test_scan_paths_with_spaces(self):
        result = self.invoke('scan', self.frame, self.present)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('reference crop.png: matched at (57, 39)', result.stdout)

    def test_scan_without_a_match(self):
        result = self.invoke('scan', self.frame, self.absent)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('absent.png: no match', result.stdout)

    def test_unreadable_template(self):
        self.present.write_text('not an image')
        result = self.invoke('scan', self.frame, self.present)
        self.assertEqual(result.returncode, 2, result.stderr)
        self.assertIn('Cannot read image', result.stderr)
        self.assertNotIn('Traceback', result.stderr)

    def test_larger_template_is_rejected(self):
        result = self.invoke('scan', self.present, self.frame)
        self.assertEqual(result.returncode, 2, result.stderr)
        self.assertIn('Template is larger than the frame', result.stderr)

    def test_solid_colour_template_is_rejected(self):
        Image.new('RGB', (12, 12), (200, 100, 10)).save(self.present)
        result = self.invoke('scan', self.frame, self.present)
        self.assertEqual(result.returncode, 2, result.stderr)
        self.assertIn('Template is a solid colour', result.stderr)

    def test_offline_cli_never_accepts_mouse_control(self):
        result = self.invoke('demo', '--control')
        self.assertEqual(result.returncode, 2, result.stderr)
        self.assertIn('unrecognized arguments: --control', result.stderr)


if __name__ == '__main__':
    unittest.main()
