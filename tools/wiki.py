"""Validate a linked Markdown wiki and trace dependencies to GitHub Issues."""
import argparse
import json
import re
import sys
from pathlib import Path

FOLDERS = {"S": "sources", "K": "knowledge", "D": "decisions"}
ID = r"[SKD]-[0-9]{3,}"
LINK = re.compile(rf"\[({ID})\]\(([^)]+)\)")
ROOT = Path(__file__).resolve().parents[1]


def section(text, heading):
    pattern = rf"^## {re.escape(heading)}[ \t]*\r?\n(.*?)(?=^## |\Z)"
    match = re.search(pattern, text, re.M | re.S)
    return match.group(1).strip() if match else ""


def paths(root):
    return sorted(path for folder in FOLDERS.values()
                  for path in (root / folder).rglob("*.md"))


def load(root):
    graph, files, errors = {}, {}, []
    for path in paths(root):
        key = path.stem
        if not re.fullmatch(ID, key) or FOLDERS[key[0]] != path.parent.name:
            errors.append(f"{path.name} 파일명이나 위치 확인")
            continue
        if path.is_symlink() or path.resolve().parent != root.resolve() / FOLDERS[key[0]]:
            errors.append(f"{key} 일반 파일만 허용")
            continue
        files[key] = path
        body = path.read_text(encoding="utf-8")
        if not re.search(r"^# \S", body, re.M):
            errors.append(f"{key} 제목 누락")
        required = {"S": ["원문"], "K": ["주장", "적용 조건", "근거"],
                    "D": ["결정", "이유", "근거"]}[key[0]]
        for heading in required:
            if not section(body, heading):
                errors.append(f"{key} 누락된 항목: {heading}")
        refs = LINK.findall(section(body, "근거"))
        graph[key] = {ref for ref, _ in refs}
        needed = {"K": "S", "D": "K"}.get(key[0])
        if needed and not any(ref.startswith(needed) for ref in graph[key]):
            errors.append(f"{key} 근거에 {needed} 문서 링크 필요")
        for ref, url in refs:
            expected = root / FOLDERS[ref[0]] / (ref + ".md")
            if (path.parent / url).resolve() != expected.resolve():
                errors.append(f"{key} 잘못된 링크: {ref}")
    for key, refs in graph.items():
        for ref in sorted(refs):
            if ref not in files:
                errors.append(f"{key} 존재하지 않는 근거: {ref}")
    if errors:
        raise ValueError("\n".join(errors))
    return graph


def impact(graph, changed):
    affected = set(changed)
    unknown = affected.difference(graph)
    if unknown:
        raise ValueError("알 수 없는 ID: " + ", ".join(sorted(unknown)))
    while True:
        more = {key for key, refs in graph.items() if refs & affected} - affected
        if not more:
            return affected
        affected.update(more)


def issue_refs(item):
    return set(re.findall(rf"(?<![A-Za-z0-9_-]){ID}(?![A-Za-z0-9_-])", section(item.get("body") or "", "근거")))


def report(graph, changed, issues):
    affected = impact(graph, changed)
    print("변경 대상:", ", ".join(sorted(changed)) or "없음")
    print("영향받는 기록:", ", ".join(sorted(affected - set(changed))) or "없음")
    if issues is None:
        print("업무 미조회 · Issue의 근거 항목에서 위 ID를 확인하세요.")
        return
    for item in issues:
        if item.get("state", "open").lower() != "open" or "pull_request" in item:
            continue
        number = int(item["number"])
        refs = issue_refs(item)
        if refs & affected:
            print(f"검토 후보 #{number} · 근거 {', '.join(sorted(refs & affected))}")
        if not refs or refs - set(graph):
            print(f"연결 확인 필요 #{number} · 근거 누락 또는 알 수 없는 ID")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["lint", "impact", "graph"])
    parser.add_argument("ids", nargs="*")
    parser.add_argument("--demo", action="store_true")
    parser.add_argument("--issues", type=Path, help="JSON array from GitHub issues")
    parser.add_argument("--changed-files", type=Path, help="NUL-separated Git paths")
    args = parser.parse_args()
    root = ROOT / "examples/booking" if args.demo else ROOT
    graph = load(root)
    if args.action == "lint":
        print(f"구조 검사 통과 · {len(graph)}개 문서")
    elif args.action == "graph":
        if not graph:
            print("등록된 실제 문서가 없습니다. 예시는 --demo로 확인하세요.")
            return
        print("```mermaid\nflowchart LR")
        for key, refs in sorted(graph.items()):
            print(f'    {key.replace("-", "_")}["{key}"]')
            for ref in sorted(refs):
                print(f'    {ref.replace("-", "_")} --> {key.replace("-", "_")}')
        print("```")
    else:
        changed = set(args.ids)
        if args.changed_files:
            for name in args.changed_files.read_bytes().decode().split("\0"):
                path = Path(name)
                if path.parent.as_posix() in FOLDERS.values() and path.suffix == ".md":
                    changed.add(path.stem)
            if not changed:
                print("변경된 지식 문서 없음")
                return
        elif not changed:
            parser.error("impact에는 변경된 문서 ID가 필요합니다.")
        source = args.issues or (root / "issues.json" if args.demo else None)
        issues = json.loads(source.read_text(encoding="utf-8")) if source else None
        report(graph, changed, issues)


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, KeyError) as error:
        sys.exit(str(error))
