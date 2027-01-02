"""Regression tests for the blocking gates and deterministic content generation."""
from contextlib import redirect_stdout
from io import StringIO
import json
from pathlib import Path
import re
from tempfile import TemporaryDirectory
from unittest import TestCase, main
from unittest.mock import patch

from check_images import collect_references
from content_catalog import build_catalog, md_link, title_of
from generate_catalog import article_navigation, main as generate_main, outputs, replace_block
from lib_links import anchors_in, check_links, content_files, links_in, local_target


class EngineeringRouteTests(TestCase):
    root = Path(__file__).resolve().parents[2]

    def destinations(self, page):
        return {dest for link in links_in(page.read_text(encoding="utf-8-sig"))
                if (dest := local_target(page, link.target, self.root))}

    def test_each_route_crosses_domains_and_has_a_return_from_a_topic(self):
        folder = self.root / "docs" / "工程专题"
        index = folder / "README.md"
        entries = self.destinations(index)
        self.assertIn((index, ""), self.destinations(self.root / "README.md"))
        for name in ("客户端框架", "可靠热更新", "登录与支付", "性能排查", "上线准备",
                     "游戏服务器架构与故障恢复", "战斗交互与回放", "技能资源生产与交付",
                     "活动热修与发布决策", "跨区活动运营与复盘", "小地图点选与切场验收",
                     "房间结算与退场排障", "游戏经济与成长", "游戏社交与多人协作", "活动投放与效果分析",
                     "游戏商业化与变现", "游戏安全与合规", "游戏测试与质量保障", "游戏项目管理与团队协作",
                     "游戏研发工具链与自动化交付", "游戏运维与故障应急", "游戏数据分析与用户增长",
                     "游戏发行与市场推广", "游戏出海与全球化运营", "游戏社区运营与玩家服务",
                     "游戏产品全生命周期管理", "游戏策划与核心玩法设计", "游戏美术设计与资源制作",
                     "游戏音频设计与声音系统", "游戏UI设计与用户体验",
                     "游戏世界观与剧情设计", "游戏关卡设计与场景体验", "游戏AI设计与行为实现",
                     "游戏物理与碰撞系统", "游戏图形与渲染系统", "游戏动画与角色表现", "游戏特效与视觉表现", "游戏摄像机与镜头表现", "游戏输入与操作控制"):
            with self.subTest(name=name):
                page = folder / f"{name}.md"
                self.assertIn((page, ""), entries)
                steps = self.destinations(page)
                self.assertIn((index, ""), steps)
                topics = {p for p, _ in steps if p.parent.parent == self.root / "mds"}
                self.assertGreaterEqual(len({p.parent for p in topics}), 2)
                self.assertTrue(any((page, "") in self.destinations(p) for p in topics))
                expected = {
                    "游戏输入与操作控制": {"2.1.3", "2.1.6", "2.1.7", "3.1.1",
                                           "3.1.6", "3.3.1", "3.3.2", "4.1.3"},
                    "游戏摄像机与镜头表现": {"2.1.1", "2.1.2", "2.1.6", "3.1.2",
                                             "3.3.1", "3.3.2", "4.1.1", "4.1.3"},
                    "游戏特效与视觉表现": {"2.1.1", "2.1.5", "3.1.2", "3.1.3",
                                           "3.1.5", "3.3.1", "4.1.1", "4.1.3"},
                    "游戏动画与角色表现": {"1.3.1", "2.1.5", "2.1.6", "3.1.1",
                                           "3.1.3", "3.3.2", "4.1.1", "4.1.3"},
                    "游戏图形与渲染系统": {"1.3.1", "2.1.1", "2.1.6", "3.1.2",
                                           "3.1.3", "3.1.5", "4.1.1", "4.1.3"},
                    "游戏物理与碰撞系统": {"1.2.3", "1.3.1", "2.1.2", "2.1.6",
                                           "3.1.3", "3.2.2", "3.3.2", "4.1.3"},
                    "游戏AI设计与行为实现": {"1.2.1", "1.2.3", "1.3.1", "2.1.2",
                                              "3.3.2", "3.3.4", "4.1.3", "6.2.2"},
                    "游戏关卡设计与场景体验": {"1.2.3", "1.3.1", "3.1.2", "3.1.6", "3.3.3",
                                              "4.1.1", "4.1.3", "4.2.1", "6.2.2"},
                    "游戏世界观与剧情设计": {"2.1.5", "2.3.4", "3.1.2", "3.3.2", "3.3.3",
                                            "4.1.1", "4.1.3", "4.2.3", "6.2.4"},
                    "游戏UI设计与用户体验": {"2.1.3", "2.1.5", "2.3.4", "3.1.3",
                                            "3.1.6", "4.1.1", "5.1.2", "6.2.4"},
                    "游戏音频设计与声音系统": {"2.1.4", "3.1.1", "3.1.2", "4.1.1",
                                             "4.2.3", "5.1.1", "5.1.3", "6.2.4"},
                    "游戏美术设计与资源制作": {"2.1.1", "2.1.5", "3.1.2", "3.1.5",
                                             "3.3.2", "4.1.1", "5.1.1", "5.1.3"},
                    "游戏策划与核心玩法设计": {"1.3.1", "2.1.3", "2.3.4", "3.3.3",
                                             "4.2.1", "4.2.3", "5.3.1", "6.2.2"},
                    "游戏产品全生命周期管理": {"5.1.1", "5.2.2", "5.3.1", "5.3.2", "5.3.6",
                                              "6.1.2", "6.2.7", "6.3.4"},
                    "游戏社区运营与玩家服务": {"3.2.5", "3.3.3", "4.3.2", "5.2.2", "5.3.4",
                                               "6.2.1", "6.2.2", "6.2.5", "6.2.7"},
                    "游戏出海与全球化运营": {"2.1.3", "3.3.5", "5.3.1", "5.3.2", "6.2.4",
                                          "6.2.7", "6.3.2", "6.3.3", "6.3.4"},
                    "游戏发行与市场推广": {"4.1.1", "5.1.1", "5.3.1", "5.3.6", "6.2.2",
                                         "6.2.4", "6.2.5", "6.2.7", "6.3.3"},
                    "游戏数据分析与用户增长": {"2.2.2", "3.1.6", "3.2.4", "5.2.2", "6.2.2",
                                            "6.2.5", "6.2.7", "6.3.2", "6.3.3"},
                    "游戏运维与故障应急": {"3.2.1", "3.2.3", "3.2.4", "4.3.2", "5.3.5",
                                          "6.1.1", "6.1.2", "6.1.4", "6.1.5", "6.2.5"},
                    "游戏研发工具链与自动化交付": {"2.3.1", "2.3.2", "4.1.1", "4.2.2", "4.2.3",
                                                "4.3.3", "5.1.3", "5.3.2", "6.2.3"},
                    "游戏项目管理与团队协作": {"3.1.4", "5.1.1", "5.2.3", "5.3.1", "5.3.2", "5.3.3",
                                            "5.3.4", "5.3.5", "5.3.6"},
                    "游戏测试与质量保障": {"3.1.3", "3.1.6", "3.2.3", "4.3.3", "5.1.1", "5.2.1",
                                        "5.2.2", "5.3.2", "6.3.3"},
                    "游戏安全与合规": {"3.3.5", "5.2.2", "6.1.2", "6.2.1", "6.3.1", "6.3.2", "6.3.3", "6.3.4"},
                    "游戏商业化与变现": {"3.1.6", "3.1.7", "4.2.3", "5.2.2", "6.2.1", "6.2.2",
                                      "6.2.7", "6.3.2", "6.3.3"},
                    "活动投放与效果分析": {"3.3.3", "4.2.3", "5.2.2", "5.3.2", "6.2.1", "6.2.2",
                                      "6.2.3", "6.2.5", "6.2.7"},
                    "游戏社交与多人协作": {"2.2.3", "3.1.4", "3.2.3", "3.2.4", "3.2.5", "3.3.3", "3.3.5", "6.2.2"},
                    "游戏经济与成长": {"2.2.2", "3.2.4", "3.3.2", "3.3.3", "4.2.3", "6.2.1", "6.2.2", "6.2.7"},
                    "游戏服务器架构与故障恢复": {"2.2.2", "2.2.3", "3.1.4", "3.2.1", "3.2.3", "3.2.4",
                                           "3.2.5", "6.1.1", "6.1.2", "6.1.5"},
                    "战斗交互与回放": {"3.1.7", "3.1.2", "3.3.1", "3.3.4", "3.3.2", "2.1.5",
                                      "2.1.2", "3.3.3", "1.2.1", "2.1.6", "3.1.4", "3.2.2"},
                    "技能资源生产与交付": {"4.1.1", "4.1.2", "4.2.1", "4.2.2", "4.3.1", "4.3.2",
                                      "5.1.1", "5.1.2", "5.1.3"},
                    "活动热修与发布决策": {"5.2.1", "5.2.3", "5.3.1", "5.3.2", "5.3.3", "5.3.4",
                                       "5.3.5", "5.3.6", "6.2.5"},
                    "跨区活动运营与复盘": {"5.3.2", "6.1.3", "6.1.4", "6.1.6", "6.2.2", "6.2.4",
                                       "6.2.6", "6.2.7", "6.3.1", "6.3.3", "6.3.4"},
                    "小地图点选与切场验收": {"1.2.2", "1.2.3", "1.2.4", "1.3.1", "1.3.2", "2.1.1",
                                       "2.1.3", "2.1.4", "2.1.6", "2.1.7", "4.1.3", "4.1.4"},
                    "房间结算与退场排障": {"1.1.1", "1.1.2", "1.1.3", "1.1.4", "1.1.5", "1.1.7", "1.3.3",
                                       "1.3.4", "1.3.5", "2.3.1", "2.3.2", "2.3.3", "2.3.4", "2.3.5"},
                }.get(name)
                if expected:
                    self.assertEqual(expected, {".".join(p.name.split(".")[:3]) for p in topics})
                    for topic in topics:
                        self.assertIn((page, ""), self.destinations(topic), topic.name)

    def test_control_lab_links(self):
        lab = self.root / "code/gamedevmind/3.研发能力/3.1.1.客户端底层通用系统/harbor_input"
        article = self.root / "mds/3.研发能力/3.1.1.客户端底层通用系统.md"
        guide = self.root / "docs/工程专题/游戏输入与操作控制.md"
        for page in (article, guide, lab / "README.md", self.root / "mds/3.研发能力/3.3.2.角色.md",
                     self.root / "mds/2.技术能力/2.1.6.游戏引擎概念与应用.md"):
            self.assertIn("https://gonglei007.github.io/GameDevMind/code/gamedevmind/3.研发能力/3.1.1.客户端底层通用系统/harbor_input/timing.html", page.read_text(encoding="utf-8"))
        for diagram in ("input-early", "input-pair", "input-half"):
            self.assertIn(f"/{diagram}.svg)", article.read_text(encoding="utf-8"))
        self.assertIn((article, "按下的那一刻属于哪一步"), self.destinations(lab / "README.md"))
        for page in (guide, article):
            self.assertIn((lab / "README.md", ""), self.destinations(page))

    def test_harbor_input_round_trip(self):
        guide = self.root / "docs/工程专题/游戏输入与操作控制.md"
        steps = self.destinations(guide)
        lab = self.root / "code/gamedevmind/3.研发能力/3.1.1.客户端底层通用系统/harbor_input"
        for name in ("index.html", "input.css", "input.js", "Pilot.cs", "capture.py",
                     "capture.json", "check_input.py", "test_input.py", "pilot-320.png",
                     "records/track.csv", "records/devices.csv"):
            self.assertIn((lab / name, ""), steps)
        self.assertIn(f"](../../{(lab / 'pilot-compare.png').relative_to(self.root).as_posix()})",
                      guide.read_text(encoding="utf-8"))
        for page in ("cases/modal-tap.md", "cases/mixed-frame.md", "cases/skill-acceptance.md",
                     "cases/cast-interrupt.md", "docs/工程专题/游戏摄像机与镜头表现.md",
                     "docs/工程专题/战斗交互与回放.md", "mds/阅读说明.md", "tools/check/browser/README.md"):
            self.assertIn((guide, "复测雾港输入"), self.destinations(self.root / page))
        for page in ("docs/工程专题/小地图点选与切场验收.md", "mds/阅读说明.md"):
            self.assertIn((guide, "从设备到玩家反馈"), self.destinations(self.root / page))
        self.assertIn((guide, ""), self.destinations(self.root / "mds/3.研发能力/3.1.客户端产品研发.md"))

    def test_camera_space_lesson(self):
        article = self.root / "mds/3.研发能力/3.3.1.摄像机控制.md"
        guide = self.root / "docs/工程专题/游戏摄像机与镜头表现.md"
        lab = self.root / "code/gamedevmind/3.研发能力/3.3.1.摄像机控制/harbor_lens"
        for page in (guide, article):
            self.assertIn("https://gonglei007.github.io/GameDevMind/code/gamedevmind/3.研发能力/3.3.1.摄像机控制/harbor_lens/space.html", page.read_text(encoding="utf-8"))
            self.assertIn((lab / "README.md", ""), self.destinations(page))
        for name in ("shoulder.svg", "corner.svg", "recovery.svg"):
            self.assertIn(f"](../../{(lab / name).relative_to(self.root).as_posix()})",
                          article.read_text(encoding="utf-8"))
        self.assertIn((article, "第一步先把机位画在地图上"), self.destinations(guide))

    def test_harbor_lens_round_trip(self):
        guide = self.root / "docs/工程专题/游戏摄像机与镜头表现.md"
        steps = self.destinations(guide)
        lab = self.root / "code/gamedevmind/3.研发能力/3.3.1.摄像机控制/harbor_lens"
        for name in ("index.html", "lens.css", "lens.js", "Lens.cs", "Quayside.cs", "Lens.shader",
                     "capture.py", "capture.json", "check_lens.py", "test_lens.py", "lens-320.png",
                     "frames/track.csv"):
            self.assertIn((lab / name, ""), steps)
        self.assertIn(f"](../../{(lab / 'lens-compare.png').relative_to(self.root).as_posix()})",
                      guide.read_text(encoding="utf-8"))
        for mode in ("blend", "ray", "safe", "late"):
            self.assertIn((lab / "frames" / (mode + ".png"), ""), steps)
        for page in ("cases/camera-corner.md", "cases/mixed-frame.md", "cases/skill-acceptance.md",
                     "cases/frame-probe.md", "docs/工程专题/Unity角色碰撞与镜头恢复实测.md",
                     "docs/工程专题/战斗交互与回放.md", "mds/阅读说明.md", "tools/check/browser/README.md"):
            self.assertIn((guide, "复测雾港镜头"), self.destinations(self.root / page))
        for page in ("docs/工程专题/游戏特效与视觉表现.md", "mds/阅读说明.md"):
            self.assertIn((guide, "从输入到最终机位"), self.destinations(self.root / page))
        self.assertIn((guide, ""), self.destinations(self.root / "mds/3.研发能力/3.3.业务层功能.md"))

    def test_spray_lab_links(self):
        lab = self.root / "code/gamedevmind/2.技术能力/2.1.5.动画与特效/harbor_signal"
        article = self.root / "mds/2.技术能力/2.1.5.动画与特效.md"
        guide = self.root / "docs/工程专题/游戏特效与视觉表现.md"
        for page in (article, guide, lab / "README.md", self.root / "mds/3.研发能力/3.1.3.客户端优化.md"):
            self.assertIn("https://gonglei007.github.io/GameDevMind/code/gamedevmind/2.技术能力/2.1.5.动画与特效/harbor_signal/spray.html", page.read_text(encoding="utf-8"))
        for diagram in ("spray-small", "spray-few", "spray-layers"):
            self.assertIn(f"/{diagram}.svg)", article.read_text(encoding="utf-8"))
        self.assertIn((article, "九十六朵水花落在哪里"), self.destinations(lab / "README.md"))
        for page in (guide, article):
            self.assertIn((lab / "README.md", ""), self.destinations(page))

    def test_harbor_signal_round_trip(self):
        guide = self.root / "docs/工程专题/游戏特效与视觉表现.md"
        steps = self.destinations(guide)
        lab = self.root / "code/gamedevmind/2.技术能力/2.1.5.动画与特效/harbor_signal"
        for name in ("index.html", "signal.css", "signal.js", "Signal.cs", "Signal.shader",
                     "capture.py", "capture.json", "check_signal.py", "test_signal.py", "signal-320.png"):
            self.assertIn((lab / name, ""), steps)
        for name in ("signal-front.png", "frames/crowd-on.png"):
            self.assertIn(f"](../../{(lab / name).relative_to(self.root).as_posix()})",
                          guide.read_text(encoding="utf-8"))
        for mode in ("clear", "crowd", "small", "few", "front", "mist", "close"):
            self.assertIn((lab / "frames" / (mode + "-on.png"), ""), steps)
        for page in ("cases/camera-corner.md", "cases/effect-replay.md", "cases/skill-acceptance.md",
                     "cases/frame-probe.md", "docs/工程专题/游戏动画与角色表现.md",
                     "docs/工程专题/战斗交互与回放.md", "mds/阅读说明.md", "tools/check/browser/README.md"):
            self.assertIn((guide, "复测雾港预警"), self.destinations(self.root / page))
        for page in ("docs/工程专题/游戏图形与渲染系统.md", "mds/阅读说明.md"):
            self.assertIn((guide, "从发射器到玩家视野"), self.destinations(self.root / page))
        self.assertIn((guide, ""), self.destinations(self.root / "mds/2.技术能力/2.1.客户端技术.md"))

    def test_reach_lab_links(self):
        lab = self.root / "code/gamedevmind/2.技术能力/2.1.5.动画与特效/harbor_pose"
        article = self.root / "mds/2.技术能力/2.1.5.动画与特效.md"
        guide = self.root / "docs/工程专题/游戏动画与角色表现.md"
        for page in (article, guide, lab / "README.md", self.root / "mds/1.基础能力/1.3.1.数学.md"):
            self.assertIn("https://gonglei007.github.io/GameDevMind/code/gamedevmind/2.技术能力/2.1.5.动画与特效/harbor_pose/reach.html", page.read_text(encoding="utf-8"))
        for diagram in ("arcs", "limit", "lag"):
            self.assertIn(f"/{diagram}.svg)", article.read_text(encoding="utf-8"))
        self.assertIn((article, "两个姿势都对为什么中间会滑"), self.destinations(lab / "README.md"))
        for page in (guide, article):
            self.assertIn((lab / "README.md", ""), self.destinations(page))

    def test_harbor_pose_round_trip(self):
        guide = self.root / "docs/工程专题/游戏动画与角色表现.md"
        steps = self.destinations(guide)
        lab = self.root / "code/gamedevmind/2.技术能力/2.1.5.动画与特效/harbor_pose"
        for name in ("index.html", "pose.css", "pose.js", "Keeper.cs", "poses.csv",
                     "capture.py", "capture.json", "check_pose.py", "test_pose.py"):
            self.assertIn((lab / name, ""), steps)
        for name in ("pose-blend.png", "pose-320.png"):
            self.assertIn(f"](../../{(lab / name).relative_to(self.root).as_posix()})",
                          guide.read_text(encoding="utf-8"))
        for page in ("cases/mixed-frame.md", "cases/skill-closure.md", "cases/skill-acceptance.md",
                     "cases/frame-probe.md", "docs/工程专题/游戏美术设计与资源制作.md",
                     "docs/工程专题/战斗交互与回放.md", "mds/阅读说明.md", "tools/check/browser/README.md"):
            self.assertIn((guide, "复测雾港动作"), self.destinations(self.root / page))
        for page in ("docs/工程专题/游戏图形与渲染系统.md", "mds/阅读说明.md"):
            self.assertIn((guide, "从骨骼到握点"), self.destinations(self.root / page))
        self.assertIn((guide, ""), self.destinations(self.root / "mds/2.技术能力/2.1.客户端技术.md"))

    def test_shading_lab_links(self):
        lab = self.root / "code/gamedevmind/2.技术能力/2.1.1.图形与渲染/harbor_light"
        article = self.root / "mds/2.技术能力/2.1.1.图形与渲染.md"
        guide = self.root / "docs/工程专题/游戏图形与渲染系统.md"
        for page in (article, guide, lab / "README.md"):
            self.assertIn("https://gonglei007.github.io/GameDevMind/code/gamedevmind/2.技术能力/2.1.1.图形与渲染/harbor_light/shade.html", page.read_text(encoding="utf-8"))
        for diagram in ("incidence", "transfer", "depth-gap"):
            self.assertIn(f"/{diagram}.svg)", article.read_text(encoding="utf-8"))
        self.assertIn((article, "同色地砖明暗为何不同"), self.destinations(lab / "README.md"))
        for page in (guide, article):
            self.assertIn((lab / "README.md", ""), self.destinations(page))

    def test_harbor_light_round_trip(self):
        guide = self.root / "docs/工程专题/游戏图形与渲染系统.md"
        steps = self.destinations(guide)
        lab = self.root / "code/gamedevmind/2.技术能力/2.1.1.图形与渲染/harbor_light"
        for name in ("index.html", "light.css", "light.js", "Quay.cs", "Quay.shader", "Display.shader",
                     "capture.py", "capture.json", "check_light.py", "test_light.py"):
            self.assertIn((lab / name, ""), steps)
        for name in ("light-stripe.png", "frames/mapped.png"):
            self.assertIn(f"](../../{(lab / name).relative_to(self.root).as_posix()})",
                          guide.read_text(encoding="utf-8"))
        for name in ("base", "normals", "sun", "stripe", "shadow", "mapped", "half"):
            self.assertIn((lab / "frames" / (name + ".png"), ""), steps)
        for page in ("cases/dark-edge.md", "cases/camera-corner.md", "cases/drawcall-optimization.md",
                     "cases/frame-probe.md", "docs/工程专题/游戏美术设计与资源制作.md",
                     "docs/工程专题/Unity客户端性能与渲染实测.md", "mds/阅读说明.md", "tools/check/browser/README.md"):
            self.assertIn((guide, "复测雾港渲染"), self.destinations(self.root / page))
        for page in ("docs/工程专题/游戏关卡设计与场景体验.md", "mds/阅读说明.md"):
            self.assertIn((guide, "从三角形到屏幕像素"), self.destinations(self.root / page))
        self.assertIn((guide, ""), self.destinations(self.root / "mds/2.技术能力/2.1.客户端技术.md"))

    def test_pier_experiment_links(self):
        lab = self.root / "code/gamedevmind/2.技术能力/2.1.2.物理/harbor_impact"
        article = self.root / "mds/2.技术能力/2.1.2.物理.md"
        guide = self.root / "docs/工程专题/游戏物理与碰撞系统.md"
        for page in (article, guide, lab / "README.md", self.root / "cases/fast-projectile.md"):
            self.assertIn("https://gonglei007.github.io/GameDevMind/code/gamedevmind/2.技术能力/2.1.2.物理/harbor_impact/sweep.html", page.read_text(encoding="utf-8"))
        for diagram in ("two", "three", "normal"):
            self.assertIn(f"/{diagram}.svg)", article.read_text(encoding="utf-8"))
        self.assertIn((article, "为什么多采一次反而漏掉了墙"), self.destinations(lab / "README.md"))
        for page in (guide, article):
            self.assertIn((lab / "README.md", ""), self.destinations(page))

    def test_harbor_impact_round_trip(self):
        guide = self.root / "docs/工程专题/游戏物理与碰撞系统.md"
        steps = self.destinations(guide)
        lab = self.root / "code/gamedevmind/2.技术能力/2.1.2.物理/harbor_impact"
        for name in ("trials.json", "index.html", "impact.css", "impact.js", "HarborImpact.cs",
                     "results.csv", "capture.py", "capture.json", "check_impact.py", "test_impact.py"):
            self.assertIn((lab / name, ""), steps)
        for name in ("impact-step.png", "impact-320.png"):
            self.assertIn(f"](../../{(lab / name).relative_to(self.root).as_posix()})",
                          guide.read_text(encoding="utf-8"))
        for page in ("cases/fast-projectile.md", "cases/camera-corner.md", "cases/mixed-frame.md",
                     "cases/frame-probe.md", "docs/工程专题/游戏关卡设计与场景体验.md",
                     "docs/工程专题/Unity角色碰撞与镜头恢复实测.md", "mds/阅读说明.md", "tools/check/browser/README.md"):
            self.assertIn((guide, "复测防波堤碰撞"), self.destinations(self.root / page))
        for page in ("docs/工程专题/战斗交互与回放.md", "mds/阅读说明.md"):
            self.assertIn((guide, "从一步位移到沿墙滑动"), self.destinations(self.root / page))
        self.assertIn((guide, ""), self.destinations(self.root / "mds/2.技术能力/2.1.客户端技术.md"))

    def test_harbor_guard_round_trip(self):
        guide = self.root / "docs/工程专题/游戏AI设计与行为实现.md"
        steps = self.destinations(guide)
        lab = self.root / "code/gamedevmind/3.研发能力/3.3.4.游戏AI系统/harbor_guard"
        for name in ("encounters.json", "index.html", "guard.css", "guard.js", "HarborGuard.cs",
                     "results.csv", "capture.py", "capture.json", "check_guard.py", "test_guard.py"):
            self.assertIn((lab / name, ""), steps)
        for name in ("guard-search.png", "guard-320.png"):
            self.assertIn(f"](../../{(lab / name).relative_to(self.root).as_posix()})",
                          guide.read_text(encoding="utf-8"))
        for page in ("cases/target-thrashing.md", "cases/weighted-detour.md", "cases/cast-interrupt.md",
                     "cases/effect-replay.md", "docs/工程专题/游戏关卡设计与场景体验.md",
                     "docs/工程专题/Unity游戏AI寻路与目标恢复实测.md", "mds/阅读说明.md", "tools/check/browser/README.md"):
            self.assertIn((guide, "复测雾港守卫"), self.destinations(self.root / page))
        for page in ("docs/工程专题/战斗交互与回放.md", "mds/阅读说明.md", "docs/AI/README.md"):
            self.assertIn((guide, "从目击到出手"), self.destinations(self.root / page))
        self.assertIn((guide, ""), self.destinations(self.root / "mds/3.研发能力/3.3.业务层功能.md"))

    def test_path_lab_round_trip(self):
        lab = self.root / "code/gamedevmind/3.研发能力/3.3.4.游戏AI系统/harbor_guard"
        article = self.root / "mds/3.研发能力/3.3.4.游戏AI系统.md"
        guide = self.root / "docs/工程专题/游戏AI设计与行为实现.md"
        for page in (article, guide, lab / "README.md", self.root / "cases/weighted-detour.md"):
            self.assertIn("https://gonglei007.github.io/GameDevMind/code/gamedevmind/3.研发能力/3.3.4.游戏AI系统/harbor_guard/path.html", page.read_text(encoding="utf-8"))
        for mode in ("bfs", "cost", "star"):
            self.assertIn(f"/route-{mode}.svg)", article.read_text(encoding="utf-8"))
        self.assertIn((article, "导航与寻路"), self.destinations(lab / "README.md"))
        self.assertIn((lab / "README.md", ""), self.destinations(guide))

    def test_tide_margin_lab(self):
        lab = self.root / "code/gamedevmind/4.生产能力/4.2.1.编辑器开发/harbor_level"
        article = self.root / "mds/3.研发能力/3.1.2.客户端3D场景开发.md"
        guide = self.root / "docs/工程专题/游戏关卡设计与场景体验.md"
        for page in (article, guide, lab / "README.md", self.root / "mds/1.基础能力/1.3.1.数学.md",
                     self.root / "mds/4.生产能力/4.2.1.编辑器开发.md"):
            self.assertIn("https://gonglei007.github.io/GameDevMind/code/gamedevmind/4.生产能力/4.2.1.编辑器开发/harbor_level/margin.html", page.read_text(encoding="utf-8"))
        for page, names in ((article, ("main", "choice", "south")), (guide, ("narrow", "screen"))):
            for name in names:
                self.assertIn(f"/margin-{name}.svg)", page.read_text(encoding="utf-8"))
            self.assertIn((lab / "README.md", ""), self.destinations(page))
        self.assertIn((article, "最晚在哪一格提醒玩家回头"), self.destinations(lab / "README.md"))

    def test_harbor_level_round_trip(self):
        guide = self.root / "docs/工程专题/游戏关卡设计与场景体验.md"
        steps = self.destinations(guide)
        lab = self.root / "code/gamedevmind/4.生产能力/4.2.1.编辑器开发/harbor_level"
        for name in ("level.json", "index.html", "level.css", "level.js", "HarborLevel.cs",
                     "results.csv", "capture.py", "capture.json", "check_level.py", "test_level.py"):
            self.assertIn((lab / name, ""), steps)
        for name in ("gate-draft.png", "tide-320.png"):
            self.assertIn(f"](../../{(lab / name).relative_to(self.root).as_posix()})",
                          guide.read_text(encoding="utf-8"))
        for page in ("cases/route-turn.md", "cases/map-padding.md", "cases/camera-corner.md",
                     "cases/scene-promise.md", "docs/工程专题/游戏策划与核心玩法设计.md",
                     "docs/工程专题/游戏美术设计与资源制作.md", "mds/阅读说明.md", "tools/check/browser/README.md"):
            self.assertIn((guide, "复测潮门关卡"), self.destinations(self.root / page))
        for page in ("docs/工程专题/游戏世界观与剧情设计.md", "mds/阅读说明.md"):
            self.assertIn((guide, "从关卡目标到场景验收"), self.destinations(self.root / page))
        for page in ("mds/3.研发能力/3.3.业务层功能.md", "mds/4.生产能力/4.2.工具开发.md"):
            self.assertIn((guide, ""), self.destinations(self.root / page))

    def test_harbor_story_clue_lab(self):
        lab = self.root / "code/gamedevmind/3.研发能力/3.3.3.综合业务层功能/harbor_story"
        article = self.root / "mds/2.技术能力/2.3.4.设计工具.md"
        guide = self.root / "docs/工程专题/游戏世界观与剧情设计.md"
        for page in (article, guide, lab / "README.md", self.root / "mds/3.研发能力/3.3.2.角色.md",
                     self.root / "mds/3.研发能力/3.1.2.客户端3D场景开发.md"):
            self.assertIn("https://gonglei007.github.io/GameDevMind/code/gamedevmind/3.研发能力/3.3.3.综合业务层功能/harbor_story/clue.html", page.read_text(encoding="utf-8"))
        for page, names in ((article, ("reef", "missed")), (guide, ("pier", "port"))):
            for name in names:
                self.assertIn(f"/clue-{name}.svg)", page.read_text(encoding="utf-8"))
            self.assertIn((lab / "README.md", ""), self.destinations(page))
        links = self.destinations(lab / "README.md")
        self.assertIn((article, "值夜簿放在哪里才来得及"), links)
        self.assertIn((guide, "复测雾港剧情"), links)

    def test_harbor_story_round_trip(self):
        guide = self.root / "docs/工程专题/游戏世界观与剧情设计.md"
        steps = self.destinations(guide)
        lab = self.root / "code/gamedevmind/3.研发能力/3.3.3.综合业务层功能/harbor_story"
        for name in ("story.json", "index.html", "story.css", "story.js", "HarborStory.cs",
                     "results.csv", "capture.py", "capture.json", "check_story.py", "test_story.py"):
            self.assertIn((lab / name, ""), steps)
        for name in ("short-whistles.png", "watch-320.png"):
            self.assertIn(f"](../../{(lab / name).relative_to(self.root).as_posix()})",
                          guide.read_text(encoding="utf-8"))
        for page in ("cases/effect-replay.md", "cases/quest-fallback.md", "cases/scene-promise.md",
                     "cases/locale-placeholder.md", "docs/工程专题/游戏策划与核心玩法设计.md",
                     "docs/工程专题/游戏UI设计与用户体验.md", "mds/阅读说明.md", "tools/check/browser/README.md"):
            self.assertIn((guide, "复测雾港剧情"), self.destinations(self.root / page))
        for page in ("docs/工程专题/游戏美术设计与资源制作.md", "docs/工程专题/游戏音频设计与声音系统.md", "mds/阅读说明.md"):
            self.assertIn((guide, "从世界规则到可玩的故事"), self.destinations(self.root / page))
        self.assertIn((guide, ""), self.destinations(self.root / "mds/3.研发能力/3.3.业务层功能.md"))

    def test_harbor_article_link_titles(self):
        for name in ("游戏输入与操作控制", "游戏摄像机与镜头表现", "游戏特效与视觉表现", "游戏动画与角色表现", "游戏图形与渲染系统", "游戏物理与碰撞系统", "游戏 AI 设计与行为实现", "游戏关卡设计与场景体验", "游戏世界观与剧情设计",
                     "游戏 UI 设计与用户体验"):
            filename = name.replace(" ", "") + ".md"
            guide = self.root / "docs/工程专题" / filename
            for topic, anchor in self.destinations(guide):
                if topic.parent.parent == self.root / "mds":
                    self.assertTrue(anchor, topic.name)
                    self.assertIn(f"[{name}](../../docs/工程专题/{filename})",
                                  topic.read_text(encoding="utf-8"), topic.name)

    def test_bell_lab_links(self):
        lab = self.root / "code/gamedevmind/2.技术能力/2.1.4.声音/harbor_audio"
        article = self.root / "mds/2.技术能力/2.1.4.声音.md"
        guide = self.root / "docs/工程专题/游戏音频设计与声音系统.md"
        for page in (article, guide, lab / "README.md", self.root / "mds/3.研发能力/3.1.2.客户端3D场景开发.md",
                     self.root / "mds/3.研发能力/3.1.1.客户端底层通用系统.md"):
            self.assertIn("https://gonglei007.github.io/GameDevMind/code/gamedevmind/2.技术能力/2.1.4.声音/harbor_audio/index.html", page.read_text(encoding="utf-8"))
        for diagram in ("bell-east", "bell-turn", "bell-step"):
            self.assertIn(f"/{diagram}.svg)", article.read_text(encoding="utf-8"))
        self.assertIn((article, "右声道减半就能断定船走远了吗"), self.destinations(lab / "README.md"))
        for page in (guide, article):
            self.assertIn((lab / "README.md", ""), self.destinations(page))

    def test_target_lab_links(self):
        lab = self.root / "code/gamedevmind/2.技术能力/2.1.3.UI/harbor_ui"
        article = self.root / "mds/2.技术能力/2.1.3.UI.md"
        guide = self.root / "docs/工程专题/游戏UI设计与用户体验.md"
        for page in (article, guide, lab / "README.md", self.root / "mds/3.研发能力/3.1.6.UI系统.md",
                     self.root / "mds/6.运营能力/6.2.4.产品本地化.md"):
            self.assertIn("https://gonglei007.github.io/GameDevMind/code/gamedevmind/2.技术能力/2.1.3.UI/harbor_ui/targets.html", page.read_text(encoding="utf-8"))
        for diagram in ("route-wide", "route-narrow", "route-layer"):
            self.assertIn(f"/{diagram}.svg)", article.read_text(encoding="utf-8"))
        self.assertIn((article, "两枚按钮什么时候改成上下排"), self.destinations(lab / "README.md"))
        for page in (guide, article):
            self.assertIn((lab / "README.md", ""), self.destinations(page))

    def test_harbor_ui_round_trip(self):
        guide = self.root / "docs/工程专题/游戏UI设计与用户体验.md"
        steps = self.destinations(guide)
        for path, anchor in steps:
            if path.parent.parent == self.root / "mds":
                self.assertTrue(anchor, path.name)
                self.assertIn((guide, ""), self.destinations(path))
        lab = self.root / "code/gamedevmind/2.技术能力/2.1.3.UI/harbor_ui"
        for name in ("index.html", "harbor.css", "harbor.js", "HarborUI.cs", "capture.py",
                     "hits.csv", "route-390.png"):
            self.assertIn((lab / name, ""), steps)
        for name in ("reef.png", "route-320.png", "confirm-320.png"):
            self.assertIn(f"](../../{(lab / name).relative_to(self.root).as_posix()})",
                          guide.read_text(encoding="utf-8"))
        for page in ("cases/modal-tap.md", "cases/ui-retry.md", "cases/panel-reuse.md",
                     "cases/ui-refresh-amplification.md", "docs/工程专题/游戏策划与核心玩法设计.md",
                     "mds/阅读说明.md", "tools/check/browser/README.md"):
            self.assertIn((guide, "复测雾港界面"), self.destinations(self.root / page))
        for page in ("docs/工程专题/游戏美术设计与资源制作.md", "docs/工程专题/游戏音频设计与声音系统.md", "mds/阅读说明.md"):
            self.assertIn((guide, "从信息架构到引擎验收"), self.destinations(self.root / page))
        for page in ("mds/2.技术能力/2.1.客户端技术.md", "mds/5.管理能力/5.1.工作流.md"):
            self.assertIn((guide, ""), self.destinations(self.root / page))

    def test_harbor_audio_round_trip(self):
        guide = self.root / "docs/工程专题/游戏音频设计与声音系统.md"
        steps = self.destinations(guide)
        for path, anchor in steps:
            if path.parent.parent == self.root / "mds":
                self.assertTrue(anchor, path.name)
                self.assertIn((guide, ""), self.destinations(path))
        lab = self.root / "code/gamedevmind/2.技术能力/2.1.4.声音/harbor_audio"
        for name in ("render.py", "check_audio.py", "test_audio.py", "HarborAudio.cs",
                     "levels.csv", "capture.json"):
            self.assertIn((lab / name, ""), steps)
        for page in ("cases/cue-clipping.md", "cases/locale-placeholder.md", "cases/effect-replay.md",
                     "cases/duplicate-resume.md", "docs/工程专题/Unity声音并发与切场释放实测.md", "mds/阅读说明.md"):
            self.assertIn((guide, "复测雾港声音"), self.destinations(self.root / page))
        for page in ("docs/工程专题/游戏策划与核心玩法设计.md", "docs/工程专题/游戏美术设计与资源制作.md", "mds/阅读说明.md"):
            self.assertIn((guide, "从风格定位到引擎验收"), self.destinations(self.root / page))
        self.assertIn((guide, ""), self.destinations(self.root / "mds/2.技术能力/2.1.客户端技术.md"))

    def test_lantern_focus_lab(self):
        lab = self.root / "code/gamedevmind/4.生产能力/4.1.1.数字内容生产/harbor_art"
        article = self.root / "mds/4.生产能力/4.1.1.数字内容生产.md"
        guide = self.root / "docs/工程专题/游戏美术设计与资源制作.md"
        for page in (article, guide, lab / "README.md", self.root / "mds/2.技术能力/2.1.1.图形与渲染.md",
                     self.root / "mds/3.研发能力/3.1.5.渲染与特效.md"):
            self.assertIn("https://gonglei007.github.io/GameDevMind/code/gamedevmind/4.生产能力/4.1.1.数字内容生产/harbor_art/focus.html", page.read_text(encoding="utf-8"))
        for page, names in ((article, ("section", "front")), (guide, ("wide", "trim"))):
            for name in names:
                self.assertIn(f"/focus-{name}.svg)", page.read_text(encoding="utf-8"))
            self.assertIn((lab / "README.md", ""), self.destinations(page))
        links = self.destinations(lab / "README.md")
        self.assertIn((article, "屋檐吃掉了多少光"), links)
        self.assertIn((guide, "复现雾港画面"), links)

    def test_harbor_art_round_trip(self):
        guide = self.root / "docs/工程专题/游戏美术设计与资源制作.md"
        steps = self.destinations(guide)
        for path, anchor in steps:
            if path.parent.parent == self.root / "mds":
                self.assertTrue(anchor, path.name)
                self.assertIn((guide, ""), self.destinations(path))
        lab = self.root / "code/gamedevmind/4.生产能力/4.1.1.数字内容生产/harbor_art"
        for name in ("render.py", "verify.py", "test_harbor.py", "HarborCapture.cs",
                     "Facets.shader", "capture.json", "concept-prompt.txt"):
            self.assertIn((lab / name, ""), steps)
        for name in ("concept.png", "frames/unlit.png", "frames/busy.png", "frames/lit.png", "frames/low.png"):
            self.assertIn(f"](../../{(lab / name).relative_to(self.root).as_posix()})",
                          guide.read_text(encoding="utf-8"))
        for page in ("cases/dark-edge.md", "cases/rig-impact.md", "cases/effect-replay.md",
                     "cases/asset-dependency.md", "docs/工程专题/Unity客户端性能与渲染实测.md", "mds/阅读说明.md"):
            self.assertIn((guide, "复现雾港画面"), self.destinations(self.root / page))
        for page in ("docs/工程专题/游戏策划与核心玩法设计.md", "docs/工程专题/技能资源生产与交付.md", "mds/阅读说明.md"):
            self.assertIn((guide, "从风格定位到引擎落地"), self.destinations(self.root / page))
        self.assertIn((guide, ""), self.destinations(self.root / "mds/4.生产能力/4.1.游戏生产.md"))

    def test_beacon_budget_lab(self):
        lab = self.root / "code/gamedevmind/3.研发能力/3.3.3.综合业务层功能/beacon_design"
        article = self.root / "mds/3.研发能力/3.3.3.综合业务层功能.md"
        guide = self.root / "docs/工程专题/游戏策划与核心玩法设计.md"
        for page in (article, guide, lab / "README.md", self.root / "mds/1.基础能力/1.3.1.数学.md",
                     self.root / "mds/2.技术能力/2.3.4.设计工具.md"):
            self.assertIn("https://gonglei007.github.io/GameDevMind/code/gamedevmind/3.研发能力/3.3.3.综合业务层功能/beacon_design/budget.html", page.read_text(encoding="utf-8"))
        for page, names in ((article, ("sunk", "home")), (guide, ("choice", "tie"))):
            for name in names:
                self.assertIn(f"/budget-{name}.svg)", page.read_text(encoding="utf-8"))
            self.assertIn((lab / "README.md", ""), self.destinations(page))
        links = self.destinations(lab / "README.md")
        self.assertIn((article, "五格油能拿几格绕路"), links)
        self.assertIn((guide, "返港和搁浅怎样核对"), links)
        for name in ("BeaconProbe.cs", "beacon-capture.json", "beacon.csv", "capture_beacon.py", "test_capture.py"):
            self.assertIn((lab / name, ""), links)

    def test_core_gameplay_round_trip(self):
        guide = self.root / "docs/工程专题/游戏策划与核心玩法设计.md"
        steps = self.destinations(guide)
        for path, anchor in steps:
            if path.parent.parent == self.root / "mds":
                self.assertTrue(anchor, path.name)
                self.assertIn((guide, ""), self.destinations(path))
        lab = self.root / "code/gamedevmind/3.研发能力/3.3.3.综合业务层功能/beacon_design"
        for name in ("beacon.py", "test_beacon.py"):
            self.assertIn((lab / name, ""), steps)
        for page in ("cases/weighted-detour.md", "cases/config-duplicate-id.md", "cases/modal-tap.md",
                     "docs/工程专题/游戏产品全生命周期管理.md", "mds/阅读说明.md"):
            self.assertIn((guide, "试玩雾港点灯"), self.destinations(self.root / page))
        for page in ("docs/工程专题/战斗交互与回放.md", "docs/工程专题/游戏数据分析与用户增长.md", "mds/阅读说明.md"):
            self.assertIn((guide, "从创意到迭代验证"), self.destinations(self.root / page))
        self.assertIn((guide, ""), self.destinations(self.root / "mds/3.研发能力/3.3.业务层功能.md"))

    def test_bridge_lifecycle_lab(self):
        lab = self.root / "code/gamedevmind/5.管理能力/5.3.6.项目管理综合/lifecycle_replay"
        article = self.root / "mds/5.管理能力/5.3.6.项目管理综合.md"
        guide = self.root / "docs/工程专题/游戏产品全生命周期管理.md"
        for page in (article, guide, lab / "README.md", self.root / "mds/5.管理能力/5.3.1.项目里程.md",
                     self.root / "mds/6.运营能力/6.2.7.LiveOps.md"):
            self.assertIn("https://gonglei007.github.io/GameDevMind/code/gamedevmind/5.管理能力/5.3.6.项目管理综合/lifecycle_replay/bridge.html", page.read_text(encoding="utf-8"))
        for page, names in ((article, ("pairs", "capacity")), (guide, ("early", "late"))):
            for name in names:
                self.assertIn(f"/bridge-{name}.svg)", page.read_text(encoding="utf-8"))
            self.assertIn((lab / "README.md", ""), self.destinations(page))
        links = self.destinations(lab / "README.md")
        self.assertIn((article, "从两天原型到三关承诺"), links)
        self.assertIn((guide, "重放双人修桥的七次决策"), links)
        for name in ("bridge_replay.py", "bridge-replay.json", "check_bridge.cjs"):
            self.assertIn((lab / name, ""), links)
        for page, _ in self.destinations(guide):
            if page.parent.parent == self.root / "mds":
                self.assertIn("[游戏产品全生命周期管理](../../docs/工程专题/游戏产品全生命周期管理.md)",
                              page.read_text(encoding="utf-8"), page.name)

    def test_product_lifecycle_round_trip(self):
        guide = self.root / "docs/工程专题/游戏产品全生命周期管理.md"
        steps = self.destinations(guide)
        for path, anchor in steps:
            if path.parent.parent == self.root / "mds":
                self.assertTrue(anchor, path.name)
                self.assertIn((guide, ""), self.destinations(path))
        lab = self.root / "code/gamedevmind/5.管理能力/5.3.6.项目管理综合/lifecycle_replay"
        for name in ("lifecycle.py", "test_lifecycle.py"):
            self.assertIn((lab / name, ""), steps)
        for page in ("cases/stale-milestone.md", "cases/release-acceptance.md", "cases/late-retention.md",
                     "cases/event-stop.md", "docs/工程专题/游戏社区运营与玩家服务.md", "mds/阅读说明.md"):
            self.assertIn((guide, "重放双人修桥的七次决策"), self.destinations(self.root / page))
        for page in ("docs/工程专题/游戏项目管理与团队协作.md", "docs/工程专题/游戏发行与市场推广.md", "mds/阅读说明.md"):
            self.assertIn((guide, "从立项到停服收尾"), self.destinations(self.root / page))
        self.assertIn((guide, ""), self.destinations(self.root / "mds/5.管理能力/5.3.项目管理.md"))

    def test_badge_lab(self):
        lab = self.root / "code/gamedevmind/6.运营能力/6.2.5.开发配合/community_replay"
        article = self.root / "mds/6.运营能力/6.2.5.开发配合.md"
        guide = self.root / "docs/工程专题/游戏社区运营与玩家服务.md"
        url = "https://gonglei007.github.io/GameDevMind/code/gamedevmind/6.运营能力/6.2.5.开发配合/community_replay/badge.html"
        for page in (article, guide, lab / "README.md", self.root / "mds/4.生产能力/4.3.2.技术支持.md",
                     self.root / "mds/6.运营能力/6.2.1.GM后台.md", self.root / "mds/6.运营能力/6.2.2.数据统计分析.md"):
            self.assertIn(url, page.read_text(encoding="utf-8"))
        for page, names in ((article, ("missing", "offset")), (guide, ("contacts", "clock"))):
            for name in names:
                self.assertIn(f"/badge-{name}.svg)", page.read_text(encoding="utf-8"))
            self.assertIn((lab / "README.md", ""), self.destinations(page))
        links = self.destinations(lab / "README.md")
        self.assertIn((article, "只查工单会漏掉谁"), links)
        self.assertIn((guide, "重放公会远征争议"), links)
        for name in ("service.py", "badge-replay.json", "check_badge.cjs"):
            self.assertIn((lab / name, ""), links)

    def test_community_service_round_trip(self):
        guide = self.root / "docs/工程专题/游戏社区运营与玩家服务.md"
        steps = self.destinations(guide)
        for path, anchor in steps:
            if path.parent.parent == self.root / "mds":
                self.assertTrue(anchor, path.name)
                self.assertIn((guide, ""), self.destinations(path))
        lab = self.root / "code/gamedevmind/6.运营能力/6.2.5.开发配合/community_replay"
        for name in ("service.py", "test_service.py"):
            self.assertIn((lab / name, ""), steps)
        for page in ("cases/blocked-work.md", "cases/feedback-coverage.md", "cases/gm-duplicate-grant.md",
                     "docs/工程专题/游戏出海与全球化运营.md", "mds/阅读说明.md"):
            self.assertIn((guide, "重放公会远征争议"), self.destinations(self.root / page))
        for page in ("docs/工程专题/游戏社交与多人协作.md", "docs/工程专题/游戏运维与故障应急.md", "mds/阅读说明.md"):
            self.assertIn((guide, "从社区提问到回访"), self.destinations(self.root / page))
        self.assertIn((guide, ""), self.destinations(self.root / "mds/6.运营能力/6.2.产品运营支持.md"))

    def test_global_relay_lab(self):
        lab = self.root / "code/gamedevmind/6.运营能力/6.2.4.产品本地化/global_replay"
        article = self.root / "mds/6.运营能力/6.2.4.产品本地化.md"
        guide = self.root / "docs/工程专题/游戏出海与全球化运营.md"
        url = "https://gonglei007.github.io/GameDevMind/code/gamedevmind/6.运营能力/6.2.4.产品本地化/global_replay/relay.html"
        for page in (article, guide, lab / "README.md", self.root / "mds/6.运营能力/6.2.7.LiveOps.md",
                     self.root / "mds/6.运营能力/6.3.2.帐号与支付.md", self.root / "mds/6.运营能力/6.3.3.第三方服务.md"):
            self.assertIn(url, page.read_text(encoding="utf-8"))
        for page, names in ((article, ("shop",)), (guide, ("autumn", "spring", "sale"))):
            for name in names:
                self.assertIn(f"/relay-{name}.svg)", page.read_text(encoding="utf-8"))
            self.assertIn((lab / "README.md", ""), self.destinations(page))
        links = self.destinations(lab / "README.md")
        self.assertIn((article, "切成日语就该显示日元吗"), links)
        self.assertIn((guide, "重放德国和日本的活动日"), links)
        for name in ("regions.py", "relay-replay.json", "check_relay.cjs"):
            self.assertIn((lab / name, ""), links)

    def test_global_operations_round_trip(self):
        guide = self.root / "docs/工程专题/游戏出海与全球化运营.md"
        steps = self.destinations(guide)
        for path, anchor in steps:
            if path.parent.parent == self.root / "mds":
                self.assertTrue(anchor, path.name)
                self.assertIn((guide, ""), self.destinations(path))
        lab = self.root / "code/gamedevmind/6.运营能力/6.2.4.产品本地化/global_replay"
        for name in ("regions.py", "test_regions.py"):
            self.assertIn((lab / name, ""), steps)
        for page in ("cases/daily-claim.md", "cases/locale-placeholder.md", "cases/sdk-inventory.md",
                     "cases/payment-duplicate-delivery.md", "docs/工程专题/跨区活动运营与复盘.md", "mds/阅读说明.md"):
            self.assertIn((guide, "重放德国和日本的活动日"), self.destinations(self.root / page))
        for page in ("docs/工程专题/游戏发行与市场推广.md", "docs/工程专题/游戏安全与合规.md", "mds/阅读说明.md"):
            self.assertIn((guide, "从市场选择到跨区值守"), self.destinations(self.root / page))
        self.assertIn((guide, ""), self.destinations(self.root / "mds/6.运营能力/6.2.产品运营支持.md"))

    def test_campaign_bid_lab(self):
        lab = self.root / "code/gamedevmind/6.运营能力/6.2.2.数据统计分析/publishing_replay"
        article = self.root / "mds/6.运营能力/6.2.2.数据统计分析.md"
        guide = self.root / "docs/工程专题/游戏发行与市场推广.md"
        url = "https://gonglei007.github.io/GameDevMind/code/gamedevmind/6.运营能力/6.2.2.数据统计分析/publishing_replay/bid.html"
        for page in (article, guide, lab / "README.md", self.root / "mds/6.运营能力/6.2.7.LiveOps.md",
                     self.root / "mds/6.运营能力/6.2.5.开发配合.md", self.root / "mds/5.管理能力/5.3.6.项目管理综合.md",
                     self.root / "mds/4.生产能力/4.1.1.数字内容生产.md"):
            self.assertIn(url, page.read_text(encoding="utf-8"))
        for page, names in ((article, ("route",)), (guide, ("funnel", "cost", "lift"))):
            for name in names:
                self.assertIn(f"/bid-{name}.svg)", page.read_text(encoding="utf-8"))
            self.assertIn((lab / "README.md", ""), self.destinations(page))
        links = self.destinations(lab / "README.md")
        self.assertIn((article, "两条广告都认领同一次首开怎么办"), links)
        self.assertIn((guide, "重放两条素材的试投"), links)
        for name in ("publishing.py", "bid-replay.json", "check_bid.cjs"):
            self.assertIn((lab / name, ""), links)

    def test_publishing_marketing_round_trip(self):
        guide = self.root / "docs/工程专题/游戏发行与市场推广.md"
        steps = self.destinations(guide)
        for path, anchor in steps:
            if path.parent.parent == self.root / "mds":
                self.assertTrue(anchor, path.name)
                self.assertIn((guide, ""), self.destinations(path))
        lab = self.root / "code/gamedevmind/6.运营能力/6.2.2.数据统计分析/publishing_replay"
        for name in ("publishing.py", "test_publishing.py"):
            self.assertIn((lab / name, ""), steps)
        for page in ("cases/build-preserve.md", "cases/locale-placeholder.md", "cases/release-window.md",
                     "docs/工程专题/游戏数据分析与用户增长.md", "docs/工程专题/游戏商业化与变现.md",
                     "mds/阅读说明.md"):
            self.assertIn((guide, "重放两条素材的试投"), self.destinations(self.root / page))
        for page in ("docs/工程专题/游戏研发工具链与自动化交付.md", "mds/阅读说明.md"):
            self.assertIn((guide, "从市场调研到追加预算"), self.destinations(self.root / page))
        self.assertIn((guide, ""), self.destinations(self.root / "mds/6.运营能力/6.3.产品商业化.md"))

    def test_growth_cohort_lab(self):
        lab = self.root / "code/gamedevmind/6.运营能力/6.2.2.数据统计分析/growth_replay"
        article = self.root / "mds/6.运营能力/6.2.2.数据统计分析.md"
        guide = self.root / "docs/工程专题/游戏数据分析与用户增长.md"
        url = "https://gonglei007.github.io/GameDevMind/code/gamedevmind/6.运营能力/6.2.2.数据统计分析/growth_replay/cohort.html"
        for page in (article, guide, lab / "README.md", self.root / "mds/6.运营能力/6.2.7.LiveOps.md",
                     self.root / "mds/6.运营能力/6.2.5.开发配合.md", self.root / "mds/6.运营能力/6.3.2.帐号与支付.md",
                     self.root / "mds/3.研发能力/3.1.6.UI系统.md"):
            self.assertIn(url, page.read_text(encoding="utf-8"))
        for page, names in ((article, ("mix", "extra")), (guide, ("people", "time"))):
            for name in names:
                self.assertIn(f"/cohort-{name}.svg)", page.read_text(encoding="utf-8"))
            self.assertIn((lab / "README.md", ""), self.destinations(page))
        links = self.destinations(lab / "README.md")
        self.assertIn((article, "两类玩家各自变差总体怎么还会变好"), links)
        self.assertIn((guide, "重放两版新手引导"), links)
        for name in ("growth.py", "cohort-replay.json", "check_cohort.cjs"):
            self.assertIn((lab / name, ""), links)

    def test_analytics_growth_round_trip(self):
        guide = self.root / "docs/工程专题/游戏数据分析与用户增长.md"
        steps = self.destinations(guide)
        topics = [(path, anchor) for path, anchor in steps if path.parent.parent == self.root / "mds"]
        self.assertEqual(len(topics), 10)
        for path, anchor in topics:
            self.assertTrue(anchor, path.name)
            self.assertIn((guide, ""), self.destinations(path))
        lab = self.root / "code/gamedevmind/6.运营能力/6.2.2.数据统计分析/growth_replay"
        for name in ("growth.py", "test_growth.py"):
            self.assertIn((lab / name, ""), steps)
        for page in ("cases/late-retention.md", "cases/modal-tap.md", "cases/payment-duplicate-delivery.md",
                     "docs/工程专题/游戏商业化与变现.md", "mds/阅读说明.md",
                     "code/artile-sample-code/06-operations/03-analytics/README.md"):
            self.assertIn((guide, "重放两版新手引导"), self.destinations(self.root / page))
        for page in ("docs/工程专题/活动投放与效果分析.md", "mds/阅读说明.md"):
            self.assertIn((guide, "从埋点到扩量决策"), self.destinations(self.root / page))
        self.assertIn((guide, ""), self.destinations(self.root / "mds/6.运营能力/6.2.产品运营支持.md"))

    def test_incident_round_trip(self):
        guide = self.root / "docs/工程专题/游戏运维与故障应急.md"
        steps = self.destinations(guide)
        for path, anchor in steps:
            if path.parent.parent == self.root / "mds":
                self.assertTrue(anchor, path.name)
                self.assertIn((guide, ""), self.destinations(path))
        lab = self.root / "code/gamedevmind/6.运营能力/6.1.5.中间件运维/incident_replay"
        for name in ("incident.py", "test_incident.py"):
            self.assertIn((lab / name, ""), steps)
        for page in ("cases/consumer-backlog.md", "cases/log-growth.md", "cases/room-overload.md",
                     "docs/工程专题/管理决策与交付.md", "mds/阅读说明.md"):
            self.assertIn((guide, "重放八步故障"), self.destinations(self.root / page))
        for page in ("docs/工程专题/游戏服务器架构与故障恢复.md", "mds/阅读说明.md"):
            self.assertIn((guide, "从灰度部署到事故复盘"), self.destinations(self.root / page))
        self.assertIn((guide, ""), self.destinations(self.root / "mds/6.运营能力/6.1.运维技术.md"))

    def test_channel_delivery_round_trip(self):
        guide = self.root / "docs/工程专题/游戏研发工具链与自动化交付.md"
        steps = self.destinations(guide)
        for path, anchor in steps:
            if path.parent.parent == self.root / "mds":
                self.assertTrue(anchor, path.name)
        lab = self.root / "code/gamedevmind/4.生产能力/4.3.3.DevOps/channel_delivery"
        for name in ("deliver.py", "test_deliver.py"):
            self.assertIn((lab / name, ""), steps)
        for page in ("cases/asset-dependency.md", "cases/build-preserve.md", "cases/hot-release-fallback.md",
                     "docs/工程专题/可靠热更新.md", "mds/阅读说明.md"):
            self.assertIn((guide, "重放双渠道交付"), self.destinations(self.root / page))
        for page in ("docs/工程专题/技能资源生产与交付.md", "mds/阅读说明.md"):
            self.assertIn((guide, "从开发工具到发布部署"), self.destinations(self.root / page))
        self.assertIn((guide, ""), self.destinations(self.root / "mds/4.生产能力/4.3.技术中台.md"))

    def test_project_collaboration_round_trip(self):
        guide = self.root / "docs/工程专题/游戏项目管理与团队协作.md"
        steps = self.destinations(guide)
        for path, anchor in steps:
            if path.parent.parent == self.root / "mds":
                self.assertTrue(anchor, path.name)
        lab = self.root / "code/gamedevmind/5.管理能力/5.3.6.项目管理综合/project_plan"
        for name in ("coop_plan.py", "test_coop_plan.py"):
            self.assertIn((lab / name, ""), steps)
        for page in ("cases/release-window.md", "cases/release-ownership.md", "cases/sprint-capacity.md",
                     "docs/工程专题/游戏测试与质量保障.md", "mds/阅读说明.md"):
            self.assertIn((guide, "重排九天封测计划"), self.destinations(self.root / page))
        for page in ("docs/工程专题/管理决策与交付.md", "mds/阅读说明.md"):
            self.assertIn((guide, "从回队需求到封测评审"), self.destinations(self.root / page))
        self.assertIn((guide, ""), self.destinations(self.root / "mds/5.管理能力/5.3.项目管理.md"))

    def test_game_quality_round_trip(self):
        guide = self.root / "docs/工程专题/游戏测试与质量保障.md"
        steps = self.destinations(guide)
        for path, anchor in steps:
            if path.parent.parent == self.root / "mds":
                self.assertTrue(anchor, path.name)
        lab = self.root / "code/gamedevmind/5.管理能力/5.2.2.产品质量管理/quality_gate"
        for name in ("inventory_gate.py", "test_inventory_gate.py"):
            self.assertIn((lab / name, ""), steps)
        for page in ("cases/release-acceptance.md", "docs/工程专题/性能排查.md", "mds/阅读说明.md"):
            self.assertIn((guide, "重放三个候选版本"), self.destinations(self.root / page))
        for page in ("docs/工程专题/上线准备.md", "mds/阅读说明.md"):
            self.assertIn((guide, "从需求到发布验收"), self.destinations(self.root / page))
        self.assertIn((guide, ""), self.destinations(self.root / "mds/5.管理能力/5.2.质量保障.md"))

    def test_safety_round_trip(self):
        guide = self.root / "docs/工程专题/游戏安全与合规.md"
        steps = self.destinations(guide)
        for path, anchor in steps:
            if path.parent.parent == self.root / "mds":
                self.assertTrue(anchor, path.name)
        lab = self.root / "code/gamedevmind/6.运营能力/6.3.1.游戏安全/safety_review"
        for name in ("review.py", "test_review.py"):
            self.assertIn((lab / name, ""), steps)
        for page in ("cases/score-review.md", "cases/sdk-inventory.md", "mds/阅读说明.md"):
            self.assertIn((guide, "重放一次周末复核"), self.destinations(self.root / page))
        for page in ("docs/工程专题/登录与支付.md", "mds/阅读说明.md"):
            self.assertIn((guide, "从登录到放行"), self.destinations(self.root / page))
        self.assertIn((guide, ""), self.destinations(self.root / "mds/6.运营能力/6.4.产品安全与合规.md"))

    def test_monetization_round_trip(self):
        guide = self.root / "docs/工程专题/游戏商业化与变现.md"
        steps = self.destinations(guide)
        for path, anchor in steps:
            if path.parent.parent == self.root / "mds":
                self.assertTrue(anchor, path.name)
        lab = self.root / "code/gamedevmind/6.运营能力/6.3.2.帐号与支付/monetization"
        for name in ("revenue.py", "test_revenue.py"):
            self.assertIn((lab / name, ""), steps)
        for page in ("cases/payment-duplicate-delivery.md", "mds/阅读说明.md"):
            self.assertIn((guide, "重放三十天的交易"), self.destinations(self.root / page))
        for page in ("docs/工程专题/登录与支付.md", "docs/工程专题/游戏经济与成长.md", "mds/阅读说明.md"):
            self.assertIn((guide, "从商品到收入"), self.destinations(self.root / page))
        self.assertIn((guide, ""), self.destinations(self.root / "mds/6.运营能力/6.3.产品商业化.md"))

    def test_campaign_rollout_round_trip(self):
        guide = self.root / "docs/工程专题/活动投放与效果分析.md"
        steps = self.destinations(guide)
        for path, anchor in steps:
            if path.parent.parent == self.root / "mds":
                self.assertTrue(anchor, path.name)
        lab = self.root / "code/gamedevmind/6.运营能力/6.2.7.LiveOps/campaign_release"
        for name in ("rollout.py", "test_rollout.py"):
            self.assertIn((lab / name, ""), steps)
        for page in ("cases/event-stop.md", "cases/late-retention.md", "mds/阅读说明.md"):
            self.assertIn((guide, "重放首胜活动"), self.destinations(self.root / page))
        for page in ("docs/工程专题/活动热修与发布决策.md", "docs/工程专题/跨区活动运营与复盘.md", "mds/阅读说明.md"):
            self.assertIn((guide, "从配置到回滚"), self.destinations(self.root / page))

    def test_party_match_round_trip(self):
        guide = self.root / "docs/工程专题/游戏社交与多人协作.md"
        steps = self.destinations(guide)
        article, = (self.root / "mds").glob("*/3.3.3.*.md")
        for anchor in ("好友系统", "聊天系统", "组队与公会", "匹配系统", "排行系统"):
            self.assertIn((article, anchor), steps)
        for path, anchor in steps:
            if path.parent.parent == self.root / "mds":
                self.assertTrue(anchor, path.name)
        lab = self.root / "code/gamedevmind/3.研发能力/3.3.3.综合业务层功能/party_match"
        for name in ("social.py", "test_social.py"):
            self.assertIn((lab / name, ""), steps)
        for page in ("cases/cross-region-rewards.md", "cases/leaderboard-delivery.md", "mds/阅读说明.md"):
            self.assertIn((guide, "重放一次跨服公会战"), self.destinations(self.root / page))
        self.assertIn((guide, "从好友邀请到公会积分"), self.destinations(self.root / "mds/阅读说明.md"))

    def test_growth_round_trip(self):
        guide = self.root / "docs/工程专题/游戏经济与成长.md"
        steps = self.destinations(guide)
        for path, anchor in steps:
            if path.parent.parent == self.root / "mds":
                self.assertTrue(anchor, path.name)
        lab = self.root / "code/gamedevmind/3.研发能力/3.3.3.综合业务层功能/quest_growth"
        for name in ("growth.py", "test_growth.py"):
            self.assertIn((lab / name, ""), steps)
        for page in ("cases/quest-fallback.md", "mds/阅读说明.md"):
            self.assertIn((guide, "重放一次满包领奖"), self.destinations(self.root / page))
        for page in ("docs/工程专题/战斗交互与回放.md", "mds/阅读说明.md"):
            self.assertIn((guide, "从任务追到战力"), self.destinations(self.root / page))

    def test_skill_timeline_round_trip(self):
        guide = self.root / "docs/工程专题/战斗交互与回放.md"
        steps = self.destinations(guide)
        for number in ("1.2.1", "2.1.2", "2.1.5", "2.1.6", "3.1.4",
                       "3.2.2", "3.3.2", "3.3.3", "3.3.4"):
            with self.subTest(topic=number):
                topic, = (self.root / "mds").glob(f"*/{number}.*.md")
                self.assertTrue(any(path == topic and anchor for path, anchor in steps))
                self.assertIn((guide, "从按键追到扣血"), self.destinations(topic))
        lab = self.root / "code/gamedevmind/3.研发能力/3.3.3.综合业务层功能/skill_timeline"
        for name in ("timeline.py", "test_timeline.py"):
            self.assertIn((lab / name, ""), steps)
        reading = self.destinations(self.root / "mds/阅读说明.md")
        self.assertIn((guide, "从按键追到扣血"), reading)
        for links in (reading, self.destinations(self.root / "cases/cast-interrupt.md")):
            self.assertIn((guide, "重放两次施法"), links)

    def test_frame_review_round_trip(self):
        guide = self.root / "docs/工程专题/性能排查.md"
        steps = self.destinations(guide)
        for number in ("3.1.3", "2.3.2", "1.3.3", "2.1.1", "3.1.5",
                       "4.1.4", "3.1.2", "1.1.6", "5.2.2"):
            with self.subTest(topic=number):
                topic, = (self.root / "mds").glob(f"*/{number}.*.md")
                self.assertTrue(any(path == topic and anchor for path, anchor in steps))
                self.assertIn((guide, "从慢帧追到原因"), self.destinations(topic))
        lab = self.root / "code/gamedevmind/3.研发能力/3.1.3.客户端优化/frame_review"
        for name in ("review.py", "test_review.py"):
            self.assertIn((lab / name, ""), steps)
        reading = self.destinations(self.root / "mds/阅读说明.md")
        self.assertIn((guide, "从慢帧追到原因"), reading)
        for links in (reading, self.destinations(self.root / "cases/drawcall-optimization.md")):
            self.assertIn((guide, "复算一次看似成功的优化"), links)

    def test_checkout_round_trip(self):
        guide = self.root / "docs/工程专题/登录与支付.md"
        steps = self.destinations(guide)
        for number in ("3.3.5", "3.1.7", "3.1.4", "3.2.5", "6.3.3", "6.3.2", "2.2.2", "6.2.1"):
            with self.subTest(topic=number):
                topic, = (self.root / "mds").glob(f"*/{number}.*.md")
                self.assertTrue(any(path == topic and anchor for path, anchor in steps))
                self.assertIn((guide, "从登录追到到账"), self.destinations(topic))
        lab = self.root / "code/gamedevmind/6.运营能力/6.3.2.帐号与支付/checkout"
        for name in ("checkout.py", "test_checkout.py"):
            self.assertIn((lab / name, ""), steps)
        self.assertIn((guide, "从登录追到到账"), self.destinations(self.root / "mds/阅读说明.md"))
        for entry in ("mds/阅读说明.md", "cases/payment-duplicate-delivery.md"):
            self.assertIn((guide, "换号后补查一笔订单"), self.destinations(self.root / entry))

    def test_cross_region_restore_round_trip(self):
        guide = self.root / "docs/工程专题/游戏服务器架构与故障恢复.md"
        steps = self.destinations(guide)
        for number in ("2.2.2", "2.2.3", "3.2.1", "3.2.3", "3.2.4", "3.2.5", "6.1.2", "6.1.5"):
            with self.subTest(topic=number):
                topic, = (self.root / "mds").glob(f"*/{number}.*.md")
                self.assertTrue(any(path == topic and anchor for path, anchor in steps))
                self.assertIn((guide, "从应发查到实收"), self.destinations(topic))
        lab = self.root / "code/gamedevmind/3.研发能力/3.2.5.服务端业务架构/reconcile"
        for name in ("drill.py", "test_drill.py"):
            self.assertIn((lab / name, ""), steps)
        reading = self.destinations(self.root / "mds/阅读说明.md")
        self.assertIn((guide, "从应发查到实收"), reading)
        for links in (reading, self.destinations(self.root / "cases/cross-region-rewards.md")):
            self.assertIn((guide, "亲手恢复一份落后的角色库"), links)

    def test_asset_delivery_round_trip(self):
        guide = self.root / "docs/工程专题/可靠热更新.md"
        steps = self.destinations(guide)
        for number in ("4.1.1", "5.1.3", "4.2.2", "4.3.1", "4.1.4",
                       "1.1.6", "4.3.3", "5.3.2", "6.2.3"):
            with self.subTest(topic=number):
                topic, = (self.root / "mds").glob(f"*/{number}.*.md")
                self.assertTrue(any(path == topic and anchor for path, anchor in steps))
                self.assertIn(guide, {path for path, _ in self.destinations(topic)})
        lab = self.root / "code/gamedevmind/6.运营能力/6.2.3.产品热更新/hotupdate_client"
        for name in ("release_drill.py", "test_release.py"):
            self.assertIn((lab / name, ""), steps)
        entries = self.destinations(self.root / "mds/阅读说明.md")
        for section in ("从源文件追到旧窗口", "亲手切换一次商店版本"):
            self.assertIn((guide, section), entries)

    def test_client_scope_route_and_loader_case(self):
        guide = self.root / "docs/工程专题/Unity实现替换与作用域隔离实测.md"
        topic = self.root / "mds/4.生产能力/4.3.1.快速开发框架.md"
        record = (self.root / "docs/工程实践/GGFramework工程验证.md", "实现替换与作用域隔离")
        links = self.destinations(guide)
        self.assertIn(record, links)
        self.assertIn(record, self.destinations(topic))
        report = (self.root / "docs/内容成熟度.md").read_text(encoding="utf-8")
        self.assertIn("[CI 实现替换与作用域隔离](工程实践/GGFramework工程验证.md#实现替换与作用域隔离)", report)
        for page in (topic, guide.parent / "README.md", guide.parent / "技能资源生产与交付.md",
                     self.root / "cases/loader-contract.md"):
            with self.subTest(page=page.name):
                self.assertIn((guide, ""), self.destinations(page))
                self.assertIn(page, {p for p, _ in links})

    def test_boot_recovery_route(self):
        guide = self.root / "docs/工程专题/Unity客户端启动与退出恢复实测.md"
        topic = self.root / "mds/3.研发能力/3.1.1.客户端底层通用系统.md"
        record = (self.root / "docs/工程实践/GGFramework工程验证.md", "启动依赖与退出恢复")
        self.assertIn(record, self.destinations(guide))
        self.assertIn((record[0], "启动与退出"), self.destinations(topic))
        self.assertIn(record, self.destinations(topic))
        for page in (topic, guide.parent / "README.md", self.root / "cases/closed-page-load.md",
                     self.root / "tools/check/README.md", record[0]):
            self.assertIn((guide, ""), self.destinations(page))
        self.assertIn((topic, "为什么取消后仍有对象返回"), self.destinations(guide))
        report = (self.root / "docs/内容成熟度.md").read_text(encoding="utf-8-sig")
        self.assertIn("[作业与范围](工程实践/GGFramework工程验证.md#启动依赖与退出恢复)", report)

    def test_candidate_case_and_ai_index_point_to_observations(self):
        guide = self.root / "docs/工程专题/Unity候选资源复核与交付隔离实测.md"
        topic = self.root / "mds/4.生产能力/4.1.2.AI助力游戏生产.md"
        record = (self.root / "docs/工程实践/GGFramework工程验证.md", "候选资源复核与交付隔离")
        for page in (topic, guide):
            self.assertIn(record, self.destinations(page))
        for page in (topic, guide.parent / "README.md", guide.parent / "技能资源生产与交付.md",
                     self.root / "docs/AI/README.md", self.root / "cases/candidate-review.md"):
            with self.subTest(page=page.name):
                self.assertIn((guide, ""), self.destinations(page))
        report = (self.root / "docs/内容成熟度.md").read_text(encoding="utf-8-sig")
        self.assertIn("[作业与范围](工程实践/GGFramework工程验证.md#候选资源复核与交付隔离)", report)

    def test_editor_delivery_route_and_dependency_case(self):
        guide = self.root / "docs/工程专题/Unity资源依赖与交付验收实测.md"
        topic = self.root / "mds/4.生产能力/4.1.1.数字内容生产.md"
        record = (self.root / "docs/工程实践/GGFramework工程验证.md", "资源依赖与交付验收")
        links = self.destinations(guide)
        self.assertIn(record, links)
        self.assertIn(record, self.destinations(topic))
        report = (self.root / "docs/内容成熟度.md").read_text(encoding="utf-8")
        self.assertIn("[CI 资源依赖与交付验收](工程实践/GGFramework工程验证.md#资源依赖与交付验收)", report)
        for page in (topic, guide.parent / "README.md", guide.parent / "技能资源生产与交付.md",
                     self.root / "cases/asset-dependency.md"):
            with self.subTest(page=page.name):
                self.assertIn((guide, ""), self.destinations(page))
                self.assertIn(page, {p for p, _ in links})

    def test_editor_rename_route_and_collision_case(self):
        guide = self.root / "docs/工程专题/Unity批量改名与引用保持实测.md"
        topic = self.root / "mds/4.生产能力/4.2.1.编辑器开发.md"
        record = (self.root / "docs/工程实践/GGFramework工程验证.md", "批量改名与引用保持")
        links = self.destinations(guide)
        self.assertIn(record, links)
        self.assertIn(record, self.destinations(topic))
        report = (self.root / "docs/内容成熟度.md").read_text(encoding="utf-8")
        self.assertIn("[CI 批量改名与引用保持](工程实践/GGFramework工程验证.md#批量改名与引用保持)", report)
        for page in (topic, guide.parent / "README.md", guide.parent / "技能资源生产与交付.md",
                     self.root / "cases/rename-preview.md"):
            with self.subTest(page=page.name):
                self.assertIn((guide, ""), self.destinations(page))
                self.assertIn(page, {p for p, _ in links})

    def test_editor_import_route_and_delivery_case(self):
        guide = self.root / "docs/工程专题/Unity资源导入与错误恢复实测.md"
        topic = self.root / "mds/4.生产能力/4.2.2.工具开发与应用.md"
        record = (self.root / "docs/工程实践/GGFramework工程验证.md", "资源导入与错误恢复")
        links = self.destinations(guide)
        self.assertIn(record, links)
        self.assertIn(record, self.destinations(topic))
        report = (self.root / "docs/内容成熟度.md").read_text(encoding="utf-8")
        self.assertIn("[CI 资源导入与错误恢复](工程实践/GGFramework工程验证.md#资源导入与错误恢复)", report)
        for page in (topic, guide.parent / "README.md", guide.parent / "技能资源生产与交付.md",
                     self.root / "cases/build-preserve.md"):
            with self.subTest(page=page.name):
                self.assertIn((guide, ""), self.destinations(page))
                self.assertIn(page, {p for p, _ in links})

    def test_middleware_route_and_callback_case(self):
        guide = self.root / "docs/工程专题/Unity插件初始化与回调隔离实测.md"
        topic = self.root / "mds/3.研发能力/3.1.7.客户端中间件.md"
        record = (self.root / "docs/工程实践/GGFramework工程验证.md", "插件初始化与回调隔离")
        links = self.destinations(guide)
        self.assertIn(record, links)
        self.assertIn(record, self.destinations(topic))
        report = (self.root / "docs/内容成熟度.md").read_text(encoding="utf-8")
        self.assertIn("[CI 插件初始化与回调隔离](工程实践/GGFramework工程验证.md#插件初始化与回调隔离)", report)
        for page in (topic, guide.parent / "README.md", guide.parent / "战斗交互与回放.md",
                     self.root / "cases/plugin-restart.md"):
            with self.subTest(page=page.name):
                self.assertIn((guide, ""), self.destinations(page))
                self.assertIn(page, {p for p, _ in links})

    def test_lease_route_and_shared_icon_case(self):
        guide = self.root / "docs/工程专题/Unity共享资源与异步取消实测.md"
        topic = self.root / "mds/4.生产能力/4.1.4.引擎的其它系统.md"
        record = (self.root / "docs/工程实践/GGFramework工程验证.md", "共享资源与异步取消")
        links = self.destinations(guide)
        self.assertIn(record, links)
        self.assertIn(record, self.destinations(topic))
        report = (self.root / "docs/内容成熟度.md").read_text(encoding="utf-8")
        self.assertIn("[CI 共享资源与异步取消](工程实践/GGFramework工程验证.md#共享资源与异步取消)", report)
        for page in (topic, guide.parent / "README.md", guide.parent / "小地图点选与切场验收.md",
                     self.root / "cases/shared-icon.md"):
            with self.subTest(page=page.name):
                self.assertIn((guide, ""), self.destinations(page))
                self.assertIn(page, {p for p, _ in links})

    def test_lifecycle_route_and_event_case(self):
        guide = self.root / "docs/工程专题/Unity场景生命周期与状态恢复实测.md"
        topic = self.root / "mds/4.生产能力/4.1.3.引擎的基本功能系统.md"
        record = (self.root / "docs/工程实践/GGFramework工程验证.md", "场景生命周期与状态恢复")
        links = self.destinations(guide)
        self.assertIn(record, links)
        self.assertIn(record, self.destinations(topic))
        report = (self.root / "docs/内容成熟度.md").read_text(encoding="utf-8")
        self.assertIn("[CI 场景生命周期与状态恢复](工程实践/GGFramework工程验证.md#场景生命周期与状态恢复)", report)
        for page in (topic, guide.parent / "README.md", guide.parent / "小地图点选与切场验收.md",
                     self.root / "cases/event-after-exit.md"):
            with self.subTest(page=page.name):
                self.assertIn((guide, ""), self.destinations(page))
                self.assertIn(page, {p for p, _ in links})

    def test_audio_route_and_pcm_case(self):
        guide = self.root / "docs/工程专题/Unity声音并发与切场释放实测.md"
        topic = self.root / "mds/2.技术能力/2.1.4.声音.md"
        record = (self.root / "docs/工程实践/GGFramework工程验证.md", "声音并发与切场释放")
        links = self.destinations(guide)
        self.assertIn(record, links)
        self.assertIn(record, self.destinations(topic))
        report = (self.root / "docs/内容成熟度.md").read_text(encoding="utf-8")
        self.assertIn("[CI 声音并发与切场释放](工程实践/GGFramework工程验证.md#声音并发与切场释放)", report)
        for page in (topic, guide.parent / "README.md", guide.parent / "小地图点选与切场验收.md",
                     self.root / "cases/cue-clipping.md"):
            with self.subTest(page=page.name):
                self.assertIn((guide, ""), self.destinations(page))
                self.assertIn(page, {p for p, _ in links})

    def test_pursuit_route_and_case(self):
        guide = self.root / "docs/工程专题/Unity游戏AI寻路与目标恢复实测.md"
        links = self.destinations(guide)
        self.assertIn((self.root / "docs/工程实践/GGFramework工程验证.md", "寻路与目标恢复"), links)
        for page in ["docs/AI/README.md", "docs/工程专题/README.md", "docs/工程专题/战斗交互与回放.md",
                     "cases/target-thrashing.md", "mds/3.研发能力/3.3.4.游戏AI系统.md", "mds/3.研发能力/3.3.2.角色.md"]:
            self.assertIn((guide, ""), self.destinations(self.root / page))
            if not page.startswith("docs/"):
                self.assertIn(self.root / page, {p for p, _ in links})

    def test_motion_route_reaches_player_and_topics(self):
        guide = self.root / "docs/工程专题/Unity角色碰撞与镜头恢复实测.md"
        links = self.destinations(guide)
        self.assertIn((self.root / "docs/工程实践/GGFramework工程验证.md", "角色碰撞与镜头恢复"), links)
        self.assertIn((self.root / "cases/camera-corner.md", ""), links)
        for ident in ("2.1.2", "3.3.1", "3.3.2"):
            topic, = (self.root / "mds").glob(f"*/{ident}.*.md")
            self.assertIn(topic, {p for p, _ in links})
            self.assertIn((guide, "按现象排查"), self.destinations(topic))
        problem = self.root / "docs/按遇到的问题查找.md"
        self.assertIn((guide, "按现象排查"), self.destinations(problem))

    def test_settlement_route_links_both_ways(self):
        guide = self.root / "docs/工程专题/Unity客户端与服务端结算联调.md"
        problem = self.root / "docs/按遇到的问题查找.md"
        self.assertIn((guide, "按现象定位"), self.destinations(problem))
        links = self.destinations(guide)
        self.assertIn((problem, "服务器重启后重复发奖"), links)
        self.assertIn((self.root / "docs/工程实践/GGFramework工程验证.md", "结算断线联调"), links)
        for ident in ("2.2.1", "2.2.2", "3.1.4", "3.2.4", "3.2.5"):
            topic, = (self.root / "mds").glob(f"*/{ident}.*.md")
            self.assertIn(topic, {p for p, _ in links})
            self.assertIn((guide, "按现象定位"), self.destinations(topic))

    def test_each_demo_exercise_links_back_to_its_own_topic(self):
        guide = self.root / "docs" / "工程实践" / "GGFramework工程验证.md"
        targets = self.destinations(guide)
        text = guide.read_text(encoding="utf-8-sig")
        sections_by_heading = dict(re.findall(r"^### (.+?)\n(.*?)(?=^##+ |\Z)", text, re.M | re.S))
        topics = {p for p, anchor in targets if anchor == "延伸实践"}
        self.assertGreaterEqual(len(topics), 9)
        registry = json.loads((self.root / "tools/check/runtime_evidence.json").read_bytes())
        runs = [r for r in registry if self.root / r["source"] == guide]
        exercises = set()
        for topic in topics:
            with self.subTest(topic=topic.name):
                sections = {anchor for p, anchor in self.destinations(topic) if p == guide and anchor}
                ident = ".".join(topic.name.split(".", 3)[:3])
                expected = {t["scope"] for r in runs for key, t in r["topics"].items()
                            if key == ident}
                self.assertTrue(expected)
                self.assertEqual(sections, expected)
                self.assertTrue(exercises.isdisjoint(sections))
                for anchor in sections:
                    section = sections_by_heading[anchor]
                    backlinks = [local_target(guide, link.target, self.root) for link in links_in(section)]
                    self.assertIn((topic, "延伸实践"), backlinks)
                exercises.update(sections)


class PracticeNavigationTests(TestCase):
    def test_practice_references_have_a_way_back_from_articles(self):
        root = Path(__file__).resolve().parents[2]
        articles = set((root / "mds").glob("[1-6].*/[1-6].[0-9]*.[0-9]*.*.md"))
        self.assertTrue(articles)

        def destinations(page):
            for link in links_in(page.read_text(encoding="utf-8-sig")):
                target = local_target(page, link.target, root)
                if target:
                    yield target[0]

        returns = {}
        for pattern in ("cases/*.md", "ai-cases/*.md", "docs/工程实践/*实践.md",
                        "code/gamedevmind/*/*/*/README.md", "code/artile-sample-code/*/*/README.md"):
            for page in root.glob(pattern):
                if page.name == "README.md" and page.parent.parent == root:
                    continue
                for article in articles.intersection(destinations(page)):
                    if article not in returns:
                        returns[article] = set(destinations(article))
                    candidates = {page, page.parent} if page.name == "README.md" else {page}
                    with self.subTest(practice=page.name, article=article.name):
                        self.assertTrue(candidates & returns[article], f"Missing return link to {page}")


class LinkChecks(TestCase):
    def test_reserved_filenames_balanced_parentheses_html_and_references(self):
        with TemporaryDirectory() as folder:
            root = Path(folder).resolve()
            source = root / "README.md"
            (root / "C#语言.md").write_text("## 中文标题\n", encoding="utf-8")
            (root / "图(新版).png").write_bytes(b"image")
            (root / "data.js").write_text("", encoding="utf-8")
            source.write_text('[C#](C%23语言.md#中文标题)\n![图](图(新版).png)\n'
                              '<img src="图(新版).png">\n[参考][doc]\n[doc]: C%23语言.md#中文标题\n'
                              '<script src="data.js">const example = "[x](missing.md)";</script>', encoding="utf-8")
            errors, checked = check_links([source], root)
            self.assertEqual(errors, [])
            self.assertEqual(checked, 5)
            refs = collect_references([source], root)
            self.assertEqual(set(refs), {root / "图(新版).png"})

    def test_missing_file_and_anchor_fail_with_source_locations(self):
        with TemporaryDirectory() as folder:
            root = Path(folder).resolve()
            source = root / "README.md"
            source.write_text('## 正文\n[x](missing.md)\n[bad](#不存在)\n<img src="missing.png">', encoding="utf-8")
            errors, checked = check_links([source], root)
            self.assertEqual(checked, 3)
            self.assertEqual(len(errors), 3)
            self.assertIn("README.md:2", errors[0])
            self.assertIn("missing anchor", errors[1])

    def test_examples_comments_and_remote_urls_are_not_local_links(self):
        text = ('```markdown\n[x](missing.md)\n<script src="fake.js"></script>\n```\n'
                '> ```\n> [x](missing.md)\n> ```\n'
                '`[example](missing.md)`\n<!-- [x](missing.md) -->\n'
                '[remote](https://example.com/page)\n')
        targets = [link.target for link in links_in(text)]
        self.assertEqual(targets, ["https://example.com/page"])

    def test_github_chinese_duplicate_and_formatted_heading_anchors(self):
        anchors = anchors_in('## 📝 文档编写规范\n## **第三方接口 / SDK**\n## 同名\n## 同名\n')
        self.assertEqual(anchors, {"-文档编写规范", "第三方接口--sdk", "同名", "同名-1"})

    def test_repository_escape_is_rejected(self):
        with TemporaryDirectory() as folder:
            root = Path(folder).resolve()
            source = root / "README.md"
            source.write_text('[escape](../)\n', encoding="utf-8")
            errors, _ = check_links([source], root)
            self.assertEqual(len(errors), 1)

    def test_scan_includes_nested_code_docs_and_skips_build_outputs(self):
        with TemporaryDirectory() as folder:
            root = Path(folder).resolve()
            for name in ["README.md", "code/example/README.md", "code/example/build/generated.md"]:
                path = root / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text("", encoding="utf-8")
            self.assertEqual(len(content_files(root)), 2)


class CatalogChecks(TestCase):
    def fixture(self, root):
        sources = {
            "mds/1.基础能力/1.基础能力.md": "## 基础能力\n## 目录\n<!-- BEGIN GENERATED:module-index -->\n<!-- END GENERATED:module-index -->\n",
            "mds/1.基础能力/1.1.编程语言.md": "## 编程语言\n<!-- BEGIN GENERATED:section-index -->\n<!-- END GENERATED:section-index -->\n",
            "mds/1.基础能力/1.1.3.C#语言.md": "## C#语言\n**关键词:**<br/>\n*C#,语言*\n**标签:**\n*等级: 初级|中级, 角色: 客户端开发*\n",
            "mds/topics/推荐阅读路径.md": "<!-- BEGIN GENERATED:document-count -->\n<!-- END GENERATED:document-count -->\n## 路径 A：新人入门线\n[C#](../1.基础能力/1.1.3.C%23语言.md)\n## 路径 B：研发实战线\n[C#](../1.基础能力/1.1.3.C%23语言.md)\n## 路径 C：上线运营线\n[C#](../1.基础能力/1.1.3.C%23语言.md)\n",
            "README.md": ("Preserve my prose\n<!-- BEGIN GENERATED:content-stats -->\n<!-- END GENERATED:content-stats -->\n"
                          "<!-- BEGIN GENERATED:ai-stats -->\n<!-- END GENERATED:ai-stats -->\n"),
            "docs/按遇到的问题查找.md": ("## 问题索引\n<!-- BEGIN GENERATED:problem-index -->\n"
                                      "<!-- END GENERATED:problem-index -->\n## 掉帧\n<!-- 检索：性能 | 卡顿 -->\n> 慢帧\n**预计阅读**　5 分钟\n"),
            "ai-cases/example.md": "# Example\n",
        }
        for name, text in sources.items():
            path = root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8")

    def test_new_documents_flow_into_inventory_counts_and_generated_indexes(self):
        with TemporaryDirectory() as folder:
            root = Path(folder).resolve()
            self.fixture(root)
            first = build_catalog(root)
            self.assertEqual(first["stats"]["documents"], 4)
            self.assertEqual(first["paths"][0]["paths"], ["mds/1.基础能力/1.1.3.C#语言.md"])
            self.assertEqual(first["docs"][-1]["l"], 1)
            (root / "mds/1.基础能力/1.1.4.新增.md").write_text("## 新增\n", encoding="utf-8")
            generated = outputs(root)
            self.assertIn("新增", generated[root / "INDEX.md"])
            self.assertIn("[新增](1.1.4.新增.md)", generated[root / "mds/1.基础能力/1.1.编程语言.md"])
            self.assertIn("[5 篇文档](INDEX.md#统计口径)", generated[root / "README.md"])
            self.assertIn("[进入资料中心 →](docs/AI/README.md)** · 1 条 AI 协作记录", generated[root / "README.md"])
            self.assertIn("Preserve my prose", generated[root / "README.md"])
            self.assertIn("C%23语言.md", generated[root / "KEYWORDS.md"])
            self.assertEqual(generated, outputs(root))

    def test_article_navigation_preserves_prose_and_rejects_partial_blocks(self):
        text = "## Example\n<p>Existing intro</p>\n"
        updated = article_navigation(text, "Home")
        self.assertIn("<p>Existing intro</p>", updated)
        self.assertEqual(updated, article_navigation(updated, "Home"))
        self.assertIn("Index", article_navigation(updated, "Index"))
        for invalid in (updated + "<!-- END GENERATED:article-nav -->",
                        updated.replace("BEGIN GENERATED", "missing"), "No heading"):
            with self.assertRaises(ValueError):
                article_navigation(invalid, "Home")

    def test_mismatched_generated_markers_fail_instead_of_erasing_prose(self):
        with self.assertRaises(ValueError):
            replace_block("handwritten prose", "missing", "new data")

    def test_logical_parent_can_differ_from_historical_file_number(self):
        with TemporaryDirectory() as folder:
            root = Path(folder).resolve()
            self.fixture(root)
            for name, title, block in [("2.技术能力/2.技术能力.md", "技术能力", "module-index"),
                                       ("2.技术能力/2.1.客户端技术.md", "客户端技术", "section-index"),
                                       ("4.生产能力/4.生产能力.md", "生产能力", "module-index"),
                                       ("4.生产能力/4.1.游戏生产.md", "游戏生产", "section-index"),
                                       ("4.生产能力/4.1.3.引擎.md", "引擎", ""),
                                       ("4.生产能力/4.1.1.资产.md", "资产", "")]:
                p = root / "mds" / name
                p.parent.mkdir(parents=True, exist_ok=True)
                contents = f"## {title}\n"
                if block:
                    contents += f"<!-- BEGIN GENERATED:{block} -->\n<!-- END GENERATED:{block} -->\n"
                p.write_text(contents, encoding="utf-8")
            doc = next(d for d in build_catalog(root)["docs"] if d["t"] == "引擎")
            article = outputs(root)[root / doc["p"]]
            self.assertIn("[首页](../../README.md) › [技术能力](../2.技术能力/2.技术能力.md)", article)
            self.assertIn("[客户端技术](../2.技术能力/2.1.客户端技术.md)", article)
            self.assertNotIn("[游戏生产]", article)
            self.assertEqual(doc["c"], 2)
            self.assertEqual(doc["parent"], "mds/2.技术能力/2.1.客户端技术.md")
            generated = outputs(root)
            self.assertIn("[引擎](../4.生产能力/4.1.3.引擎.md)", generated[root / "mds/2.技术能力/2.1.客户端技术.md"])
            self.assertNotIn("引擎", generated[root / "mds/4.生产能力/4.1.游戏生产.md"])

    def test_leading_table_of_contents_is_not_used_as_document_title(self):
        with TemporaryDirectory() as folder:
            source = Path(folder) / "chapter.md"
            source.write_text("## 目录\n\n## 正文标题\n", encoding="utf-8")
            self.assertEqual(title_of(source), "正文标题")

    def test_check_mode_returns_nonzero_without_writing_stale_output(self):
        with TemporaryDirectory() as folder:
            root = Path(folder).resolve()
            stale = root / "content.js"
            stale.write_text("old", encoding="utf-8")
            with patch("generate_catalog.ROOT", root), patch("generate_catalog.outputs", return_value={stale: "new"}), patch("sys.argv", ["generate_catalog.py", "--check"]), redirect_stdout(StringIO()):
                self.assertEqual(generate_main(), 1)
            self.assertEqual(stale.read_text(), "old")

    def test_markdown_path_encoding_keeps_fragment_characters_in_filenames(self):
        self.assertEqual(md_link("C#", "C#语言.md"), "[C#](C%23语言.md)")


if __name__ == "__main__":
    main()
