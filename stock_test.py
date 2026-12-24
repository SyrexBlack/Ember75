"""Negative tests. No network or HID calls."""
import tempfile,unittest
from unittest.mock import patch
from pathlib import Path
import stock_v110 as stock

class StockTests(unittest.TestCase):
    def test_bad_archive(self):
        with self.assertRaises(ValueError):stock.extract(bytes(stock.SIZE))
    def test_offline_and_existing(self):
        with tempfile.TemporaryDirectory() as d,patch.object(stock,'download',side_effect=AssertionError):
            p=Path(d)/'base.bin'
            with self.assertRaises(FileNotFoundError):stock.ensure(p,True)
            p.write_bytes(bytes(262144))
            with self.assertRaises(ValueError):stock.ensure(p)
            self.assertEqual(p.read_bytes(),bytes(262144))
            p.write_bytes(Path(__file__).with_name('S75-V110-BASE.bin').read_bytes())
            stock.ensure(p)
    def test_invalid_download_leaves_no_files(self):
        with tempfile.TemporaryDirectory() as d,patch.object(stock,'download',return_value=b'wrong'):
            with self.assertRaises(ValueError):stock.ensure(Path(d)/'base.bin')
            self.assertEqual(list(Path(d).iterdir()),[])

if __name__=='__main__':unittest.main()
