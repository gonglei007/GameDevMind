import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from openpyxl import Workbook

from excel_to_json import export


class ExportTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.src = self.root / "config.xlsx"
        self.dst = self.root / "hero.json"
        self.dst.write_bytes(b'{"old":true}')
        self.book = Workbook()
        self.addCleanup(self.book.close)
        self.ws = self.book.active
        self.ws.title = "hero"
        self.ws.append(["id", "name", "rare", "weapon", "speed"])
        self.ws.append(["int", "string", "bool", "ref:items", "float"])
        self.ws.append(["编号", "名称", "稀有", "装备", "速度"])
        self.ws.append([7, "剑士", False, 101, 1.5])
        self.items = self.book.create_sheet("items")
        for row in [("id",), ("int",), ("编号",), (101,)]:
            self.items.append(row)

    def publish(self):
        self.book.save(self.src)
        return export(self.src, self.dst)

    def reject(self, pattern):
        with self.assertRaisesRegex(ValueError, pattern):
            self.publish()
        self.assertEqual(self.dst.read_bytes(), b'{"old":true}')
        self.assertEqual(set(self.root.iterdir()), {self.src, self.dst})

    def test_valid_repeated_export_is_stable(self):
        self.assertEqual(self.publish(), 1)
        first = self.dst.read_bytes()
        self.assertEqual(json.loads(first)["7"], dict(id=7, name="剑士", rare=False,
                                                     weapon=101, speed=1.5))
        self.publish()
        self.assertEqual(first, self.dst.read_bytes())

    def test_duplicate_normalized_id_has_both_lines(self):
        self.ws.append(["007", "法师", True, 101, 2])
        self.reject("hero 第5行 id 重复 ID 7.*第4行")

    def test_missing_values_and_invalid_types(self):
        for cell, value in [("A4", None), ("A4", 1.2), ("B4", "  "), ("C4", "maybe"),
                            ("D4", "=101"), ("E4", "nan"), ("E4", "inf")]:
            with self.subTest(cell=cell, value=value):
                old = self.ws[cell].value
                self.ws[cell] = value
                self.reject("hero 第4行")
                self.ws[cell] = old

    def test_invalid_header_and_custom_primary_key(self):
        for cell, value in [("B1", "id"), ("B1", None), ("A1", "uid"), ("C2", "flag")]:
            old = self.ws[cell].value
            self.ws[cell] = value
            self.reject("hero 第[12]行")
            self.ws[cell] = old
        self.ws["A1"] = "uid"
        self.book.save(self.src)
        self.assertEqual(export(self.src, self.dst, id_field="uid"), 1)

    def test_missing_reference_and_duplicate_target(self):
        self.ws["D4"] = 999
        self.reject("hero 第4行 weapon 引用不存在 items.999")
        self.ws["D4"] = 101
        self.items.append([101])
        self.reject("items 第5行 id 重复 ID")
        self.book.remove(self.items)
        self.reject("hero 第4行 weapon 缺少引用表")

    def test_nested_reference_and_cycle(self):
        for n, value in enumerate(["owner", "ref:hero", "归属", 7], 1):
            self.items.cell(n, 2, value)
        self.items["B4"] = 8
        self.reject("items 第4行 owner 引用不存在 hero.8")
        self.items["B4"] = 7
        self.assertEqual(self.publish(), 1)

    def test_empty_table_or_header_only(self):
        self.ws.delete_rows(4)
        self.reject("没有数据")
        self.dst.unlink()
        with self.assertRaises(ValueError):
            self.publish()
        self.assertFalse(self.dst.exists())

    def test_write_or_replace_failure_preserves_previous_bytes(self):
        self.book.save(self.src)
        for action in ("fsync", "replace"):
            with patch("excel_to_json.os." + action, side_effect=OSError("disk error")):
                with self.assertRaises(OSError):
                    export(self.src, self.dst)
            self.assertEqual(self.dst.read_bytes(), b'{"old":true}')
            self.assertEqual(set(self.root.iterdir()), {self.dst, self.src})

    def test_input_cannot_be_the_output(self):
        self.book.save(self.src)
        before = self.src.read_bytes()
        with self.assertRaises(ValueError):
            export(self.src, self.src)
        self.assertEqual(self.src.read_bytes(), before)


if __name__ == "__main__":
    unittest.main()
