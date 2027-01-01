import unittest

from readability import measure


class ReadingTests(unittest.TestCase):
    def test_inline_labels_not_urls_or_fenced_examples(self):
        m = measure("正文\n\n| 项 | 值 |\n|---|---|\n| [链接](https://example.org) | **A** `B` |\n"
                    "\n```md\n| 例 |\n|---|\n| 1 |\n```\n")
        self.assertEqual((m.tables, m.single_column, m.single_row), (1, 0, 1))
        self.assertEqual((m.chars, m.table_chars), (8, 6))

    def test_header_and_adjacency_are_independent(self):
        t = "| 问题 |\n|---|\n| A |\n| B |\n"
        m = measure(t + "\n" + t + "\n说明\n\n" + t.replace("问题", "**问 题**"))
        self.assertEqual((m.tables, m.single_column, m.single_row), (3, 3, 0))
        self.assertEqual((m.adjacent_pairs, m.repeated_headers), (1, 2))
        self.assertEqual(measure(t).repeated_headers, 0)

    def test_toc_needs_an_internal_link_in_section(self):
        self.assertTrue(measure("## 目录\n\n- [标题](#标题)").toc)
        self.assertFalse(measure("## 目录\n\n[上级](../README.md)\n\n## 其他\n\n[返回](#目录)").toc)
        self.assertEqual(measure("").tables, 0)
