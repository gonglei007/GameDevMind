"""Guard the problem-first reading paths independently of document counts."""
import re
from unittest import TestCase

from generate_catalog import PROBLEM_GUIDE, problem_routes
from lib_config import ROOT
from lib_links import links_in, local_target, visible_text

GUIDE = ROOT / PROBLEM_GUIDE
# Pin the principal article, failed example and engineering guide for each symptom.
LANDMARKS = {
    "游戏越玩越卡": ("1.1.6", "event-after-exit", "Unity客户端性能与渲染实测"),
    "玩家反馈角色回弹": ("3.2.2", "network-reconciliation", "多人游戏弱网、预测与状态恢复"),
    "支付成功但没有到账": ("6.3.2", "payment-duplicate-delivery", "登录与支付"),
    "切换帐号后数据串了": ("3.3.5", "reconnect-session-boundary", "GGFramework完整业务流程与真机验证"),
    "热更新后无法进入游戏": ("6.2.3", "mixed-release", "可靠热更新"),
    "服务器重启后重复发奖": ("2.2.2", "cross-region-rewards", "服务端多进程与故障恢复实测"),
    "项目临近上线但质量不稳定": ("5.2.2", "release-acceptance", "上线准备"),
}


def destinations(page, text=None):
    if text is None:
        text = page.read_text(encoding="utf-8-sig")
    return [target for link in links_in(text) if (target := local_target(page, link.target))]


class ProblemRoutes(TestCase):
    def setUp(self):
        self.text = GUIDE.read_text(encoding="utf-8")
        self.routes = problem_routes(self.text)

    def test_entries_and_index(self):
        for path in ("README.md", "INDEX.md", "mds/topics/推荐阅读路径.md",
                     "cases/README.md", "docs/工程专题/README.md"):
            with self.subTest(path=path):
                self.assertEqual(destinations(ROOT / path).count((GUIDE, "")), 1)
        self.assertEqual([p["title"] for p in self.routes], list(LANDMARKS))
        index = self.text.split("## ")[1]
        self.assertEqual(destinations(GUIDE, index), [(GUIDE, p["anchor"]) for p in self.routes])

    def test_route_contents_and_exact_backlinks(self):
        sections = re.split(r"^## (.+)$", visible_text(self.text), flags=re.M)
        for title, body in zip(sections[3::2], sections[4::2]):
            with self.subTest(title=title):
                article, case, guide = LANDMARKS[title]
                self.assertIn((GUIDE, "问题索引"), destinations(GUIDE, body))
                fields = dict(re.findall(r"\*\*(\w+)\*\*[　 ]+(\S.*?)(?= · \*\*|$)", body, re.M))
                for label in ("先查", "前置知识", "验证环境", "交付物"):
                    self.assertIn(label, fields)
                self.assertTrue(destinations(GUIDE, fields["复现实验"]))
                for label, folder, landmark in (
                    ("正文", ROOT / "mds", article + "."),
                    ("失败案例", ROOT / "cases", case + ".md"),
                    ("工程专题", ROOT / "docs/工程专题", guide + ".md"),
                ):
                    targets = destinations(GUIDE, fields[label])
                    self.assertTrue(any(p.name.startswith(landmark) for p, _ in targets), label)
                    for page, section in targets:
                        self.assertTrue(page.is_relative_to(folder), page)
                        if label == "正文":
                            self.assertTrue(section, page)
                        self.assertEqual(destinations(page).count((GUIDE, title)), 1, page)

    def test_reject_missing_search_fields_and_duplicate_anchors(self):
        first = self.routes[0]
        for invalid in (
            self.text.replace("> " + first["symptoms"], "", 1),
            self.text.replace("预计阅读", "阅读", 1),
            self.text.replace("## 玩家反馈角色回弹", "## 游戏越玩越卡！", 1),
        ):
            with self.assertRaises(ValueError):
                problem_routes(invalid)
