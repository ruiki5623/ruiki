"""Bounded Windows process-tree telemetry tests."""
import os
import sys
import unittest
from scripts.windows_memory import descendants, windows_tree_rss, MAX_TREE

class MemoryTests(unittest.TestCase):
    def test_descendants_include_only_tree(self):
        self.assertEqual(descendants({1:0,2:1,3:2,4:0},1),[1,2,3])
    def test_tree_limit(self):
        with self.assertRaisesRegex(ValueError,'PROCESS_TREE_LIMIT'):
            descendants({i:1 for i in range(2,MAX_TREE+2)},1)
    @unittest.skipUnless(sys.platform=='win32','native Windows API')
    def test_current_process(self):
        value=windows_tree_rss([os.getpid()])[os.getpid()]
        self.assertIsInstance(value,int)
        self.assertGreater(value,0)
    @unittest.skipIf(sys.platform=='win32','non-Windows fallback')
    def test_unsupported_is_unknown(self):
        self.assertEqual(windows_tree_rss([123]),{123:None})
if __name__=='__main__':unittest.main()
