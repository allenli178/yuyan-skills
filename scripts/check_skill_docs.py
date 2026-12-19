#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""技能文档一致性校验脚本（零第三方依赖，Python >= 3.8）。

## 用法

    # 在仓库根目录运行，校验全部技能
    python3 scripts/check_skill_docs.py

    # 只校验某个技能目录
    python3 scripts/check_skill_docs.py --skill mindspore

    # 指定仓库根目录（默认取脚本所在目录的上一级）
    python3 scripts/check_skill_docs.py --root /path/to/yuyan-skills

    # 同时列出所有被检查的文件
    python3 scripts/check_skill_docs.py -v

退出码：0 = 全部通过；1 = 存在失败项。输出每条失败都带 `文件:行号`，可直接定位。

## 检查项

1. frontmatter：每个 `SKILL.md` 必须以 `---` 开头，含 `name`、`description`；
   `version` 若存在必须形如 `x.y.z`；出现未知字段只提示不失败。
2. 代码围栏：``` 必须成对（按文件统计，奇数为失败）。
3. 表格：同一张表的每行列数必须一致（比较前会剔除行内 `code` 片段）。
4. 相对链接：`[text](./x.md)`、`[text](../y.md#anchor)` 指向的文件必须存在
   （http/https/mailto/纯锚点不检查）。
5. 待核实双向一致性（按技能）：
   - 正文中写了 `⚠️ 待核实` 的文件，必须出现在 `references/doc-sources.md`
     第 3 节某条目的“出现位置”列；
   - 第 3 节“出现位置”列里列出的文件必须真实存在，且确实含 `⚠️ 待核实`；
   - 第 3 节的编号必须是不重复的 1..N。

   说明：只有“实质性”标注参与判断——行内以 `⚠️ 待核实：`（冒号）引导的具体条目，
   或表格单元格中的标注；“输出模板占位符”“自检清单”“标注规范”等说明性文字不计入。

约定：`references/*.md` 这类纯参考文档不需要 frontmatter，只有 `SKILL.md` 需要。
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path
from urllib.parse import unquote

SKIP_DIRS = {".git", "node_modules", "__pycache__", ".venv", "venv", "dist", "build"}
FM_REQUIRED = ("name", "description")
FM_OPTIONAL = ("version", "author", "license")
VERSION_RE = re.compile(r"^\d+\.\d+\.\d+$")
PENDING_MARK = "⚠️ 待核实"
LINK_RE = re.compile(r"!?\[[^\]]*\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)")
INLINE_CODE_RE = re.compile(r"`[^`]*`")
DOC_SOURCES_REL = Path("references") / "doc-sources.md"


class Report:
    def __init__(self, verbose: bool = False) -> None:
        self.verbose = verbose
        self.failures: list[str] = []
        self.checked = 0

    def fail(self, where: str, message: str) -> None:
        self.failures.append(f"{where}: {message}")

    def section(self, name: str, ok: bool, detail: str = "") -> None:
        status = "PASS" if ok else "FAIL"
        print(f"[{status}] {name}{('  ' + detail) if detail else ''}")


def iter_md(root: Path) -> list[Path]:
    files: list[Path] = []
    for path in sorted(root.rglob("*.md")):
        if any(part in SKIP_DIRS for part in path.parts):
            continue
        files.append(path)
    return files


def find_skill_roots(root: Path) -> list[Path]:
    return sorted(p.parent for p in iter_md(root) if p.name == "SKILL.md")


def split_frontmatter(lines: list[str]) -> tuple[dict[str, str], int, str | None]:
    """返回 (字段字典, frontmatter 结束行号(0-based), 错误描述)。"""
    if not lines or lines[0].strip() != "---":
        return {}, 0, "文件未以 `---` 开头"
    try:
        end = next(i for i in range(1, len(lines)) if lines[i].strip() == "---")
    except StopIteration:
        return {}, 0, "frontmatter 未闭合（缺少结尾 `---`）"
    fields: dict[str, str] = {}
    for raw in lines[1:end]:
        m = re.match(r"^([A-Za-z_][\w-]*):\s*(.*)$", raw)
        if m:
            fields[m.group(1)] = m.group(2).strip()
    return fields, end, None


def check_frontmatter(skill_files: list[Path], report: Report) -> None:
    problems = 0
    for path in skill_files:
        lines = path.read_text(encoding="utf-8").splitlines()
        fields, _, err = split_frontmatter(lines)
        if err:
            report.fail(str(path), err)
            problems += 1
            continue
        for key in FM_REQUIRED:
            if not fields.get(key):
                report.fail(str(path), f"frontmatter 缺少 `{key}`")
                problems += 1
        if "version" in fields and not VERSION_RE.match(fields["version"]):
            report.fail(str(path), f"version 格式应为 x.y.z，实际为 `{fields['version']}`")
            problems += 1
        for key in fields:
            if key not in FM_REQUIRED + FM_OPTIONAL:
                print(f"  [INFO] {path}: 未约定字段 `{key}`（不判失败）")
        if report.verbose:
            print(f"  [OK] {path}  name={fields.get('name')} version={fields.get('version')}")
    report.section("frontmatter（SKILL.md 必填字段与 version 格式）", problems == 0,
                   f"{len(skill_files)} 个文件，{problems} 处问题")


def check_fences(md_files: list[Path], report: Report) -> None:
    problems = 0
    for path in md_files:
        open_line = None
        for lineno, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            if line.strip().startswith("```"):
                if open_line is None:
                    open_line = lineno
                else:
                    open_line = None
        if open_line is not None:
            report.fail(f"{path}:{open_line}", "代码围栏未闭合（``` 数量为奇数）")
            problems += 1
    report.section("代码围栏成对", problems == 0, f"{len(md_files)} 个文件，{problems} 处问题")


def check_tables(md_files: list[Path], report: Report) -> None:
    problems = 0
    for path in md_files:
        in_code = False
        block: list[tuple[int, int]] = []  # (行号, 竖线数)
        for lineno, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            if line.strip().startswith("```"):
                in_code = not in_code
                continue
            if in_code:
                continue
            if line.lstrip().startswith("|"):
                stripped = INLINE_CODE_RE.sub("", line).replace("\\|", "")
                block.append((lineno, stripped.count("|")))
            else:
                problems += flush_table(path, block, report)
                block = []
        problems += flush_table(path, block, report)
    report.section("表格列数一致", problems == 0, f"{len(md_files)} 个文件，{problems} 处问题")


def flush_table(path: Path, block: list[tuple[int, int]], report: Report) -> int:
    if len(block) < 2:
        return 0
    counts = {c for _, c in block}
    if len(counts) == 1:
        return 0
    detail = ", ".join(f"L{ln}:{c}" for ln, c in block)
    report.fail(str(path), f"表格列数不一致（{detail}）")
    return 1


def check_links(md_files: list[Path], report: Report) -> None:
    problems = 0
    total = 0
    for path in md_files:
        in_code = False
        for lineno, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            if line.strip().startswith("```"):
                in_code = not in_code
                continue
            if in_code:
                continue
            for target in LINK_RE.findall(line):
                if target.startswith(("http://", "https://", "mailto:", "tel:", "#")):
                    continue
                total += 1
                rel = unquote(target.split("#", 1)[0].split("?", 1)[0]).strip()
                if not rel:
                    continue
                if not (path.parent / rel).resolve().exists():
                    report.fail(f"{path}:{lineno}", f"相对链接不存在 `{target}`")
                    problems += 1
    report.section("相对链接存在性", problems == 0, f"检查 {total} 条，{problems} 处失效")


def has_substantive_mark(text: str) -> bool:
    """判断文件里是否有“实质性”的待核实标注。

    只把 `⚠️ 待核实：`（冒号引导的具体条目）与表格单元格里的标注算作实质条目；
    “输出模板占位符”“自检清单”“标注规范”这类说明性文字不计入，
    否则每个技能都会被判为“未登记”。
    """
    for line in text.splitlines():
        if PENDING_MARK not in line:
            continue
        if re.search(r"⚠️ 待核实\s*[:：]", line):
            return True
        if line.lstrip().startswith("|"):
            return True
    return False


def parse_pending_rows(doc_path: Path) -> tuple[list[tuple[int, list[str]]], str | None]:
    """解析 doc-sources 第 3 节，返回 [(编号, [出现位置路径...]), ...] 与错误信息。"""
    if not doc_path.exists():
        return [], f"未找到 {doc_path}"
    lines = doc_path.read_text(encoding="utf-8").splitlines()
    start = next((i for i, l in enumerate(lines) if re.match(r"^##\s*3\.", l)), None)
    if start is None:
        return [], "未找到 `## 3.` 待核实清单"
    end = next((i for i in range(start + 1, len(lines)) if re.match(r"^##\s*4\.", lines[i])), len(lines))
    rows: list[tuple[int, list[str]]] = []
    for line in lines[start:end]:
        if not line.lstrip().startswith("|"):
            continue
        cells = line.split("|")
        if len(cells) < 5:
            continue
        num_cell = cells[1].strip()
        if not num_cell.isdigit():
            continue
        paths = re.findall(r"`([^`]+\.md)`", cells[3])
        rows.append((int(num_cell), paths))
    return rows, None


def check_pending(skill_roots: list[Path], report: Report) -> None:
    problems = 0
    for skill in skill_roots:
        doc = skill / DOC_SOURCES_REL
        if not doc.exists():
            print(f"  [INFO] {skill}: 无 references/doc-sources.md，跳过待核实一致性检查")
            continue
        rows, err = parse_pending_rows(doc)
        if err:
            report.fail(str(doc), err)
            problems += 1
            continue

        nums = [n for n, _ in rows]
        if sorted(nums) != list(range(1, len(nums) + 1)):
            report.fail(str(doc), f"第 3 节编号应为不重复的 1..{len(nums)}，实际为 {sorted(nums)}")
            problems += 1

        registered: set[Path] = set()
        for num, rel_paths in rows:
            if not rel_paths:
                report.fail(str(doc), f"第 3 节 #{num} 的“出现位置”未给出 `.md` 路径")
                problems += 1
            for rel in rel_paths:
                target = (skill / rel).resolve()
                registered.add(target)
                if not target.exists():
                    report.fail(str(doc), f"第 3 节 #{num} 指向的文件不存在：`{rel}`")
                    problems += 1

        marked: set[Path] = set()
        for path in iter_md(skill):
            if path.resolve() == doc.resolve():
                continue
            if has_substantive_mark(path.read_text(encoding="utf-8")):
                marked.add(path.resolve())

        for path in sorted(marked - registered):
            report.fail(str(path), f"正文含 `{PENDING_MARK}`，但未在 doc-sources 第 3 节登记")
            problems += 1
        for path in sorted(registered - marked):
            rel = path.relative_to(skill.resolve()) if path.is_relative_to(skill.resolve()) else path
            report.fail(str(doc), f"第 3 节登记了 `{rel}`，但该文件正文没有 `{PENDING_MARK}` 标记")
            problems += 1

        print(f"  [INFO] {skill.name}: 待核实 {len(rows)} 条，含标记文件 {len(marked)} 个")
    report.section("⚠️ 待核实 与 doc-sources 第 3 节双向一致", problems == 0, f"{problems} 处问题")


def main() -> int:
    parser = argparse.ArgumentParser(
        description="校验技能仓库的 Markdown 一致性（frontmatter / 围栏 / 表格 / 链接 / 待核实登记）。")
    parser.add_argument("--root", default=str(Path(__file__).resolve().parent.parent),
                        help="仓库根目录，默认脚本上一级目录")
    parser.add_argument("--skill", default=None, help="只校验指定技能目录名，如 mindspore")
    parser.add_argument("-v", "--verbose", action="store_true", help="输出通过项与详细信息")
    args = parser.parse_args()

    root = Path(args.root).resolve()
    if not root.is_dir():
        print(f"错误：根目录不存在 {root}", file=sys.stderr)
        return 1

    md_files = iter_md(root)
    if args.skill:
        base = root / args.skill
        md_files = [p for p in md_files if base.resolve() in p.resolve().parents or p.resolve().parent == base.resolve()]
        md_files = [p for p in md_files if p.exists()]
    if not md_files:
        print("错误：未找到任何 Markdown 文件", file=sys.stderr)
        return 1

    skill_files = [p for p in md_files if p.name == "SKILL.md"]
    skill_roots = sorted({p.parent for p in skill_files})

    print(f"仓库根目录：{root}")
    print(f"扫描 {len(md_files)} 个 Markdown，{len(skill_files)} 个 SKILL.md，{len(skill_roots)} 个技能\n")

    report = Report(verbose=args.verbose)
    check_frontmatter(skill_files, report)
    check_fences(md_files, report)
    check_tables(md_files, report)
    check_links(md_files, report)
    check_pending(skill_roots, report)

    print()
    if report.failures:
        print(f"共 {len(report.failures)} 处失败：")
        for item in report.failures:
            print(f"  - {item}")
        return 1
    print("全部检查通过。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
