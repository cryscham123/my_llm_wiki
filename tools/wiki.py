"""Validate a linked Markdown wiki and trace dependencies to GitHub Issues."""
import argparse
import json
import re
import subprocess
import sys
from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING or __package__:
    from . import relations as model
else:
    import relations as model

FOLDERS, ID, section = model.FOLDERS, model.ID, model.section
ROOT = Path(__file__).resolve().parents[1]


def paths(root):
    return sorted(path for folder in FOLDERS.values()
                  for path in (root / folder).rglob("*.md"))


def records(root, candidate=None):
    files, edges, errors = set(), set(), []
    docs = paths(root)
    if candidate:
        docs.append(candidate[0])
    for path in docs:
        key = path.stem
        if not re.fullmatch(ID, key) or path.parent != root / FOLDERS[key[0]]:
            errors.append(f"{path.name} 파일명이나 위치 확인")
            continue
        if path.is_symlink() or path.parent.is_symlink() or key in files:
            errors.append(f"{key} 중복 ID 또는 링크 파일 확인")
            continue
        files.add(key)
        body = candidate[1] if candidate and candidate[0] == path else path.read_text(encoding="utf-8")
        if not re.search(r"^# \S", body, re.M):
            errors.append(f"{key} 제목 누락")
        required = {"S": ["원문", "출처 평가"], "K": ["주장", "적용 조건", "근거", "확신 근거"],
                    "D": ["결정", "이유", "근거"]}[key[0]]
        for heading in required:
            if not section(body, heading):
                errors.append(f"{key} 누락된 항목: {heading}")
        for heading in required + ["관계"]:
            if len(re.findall(rf"^## {heading}[ \t]*\r?$", body, re.M)) > 1:
                errors.append(f"{key} 중복 항목: {heading}")
        for ref, url, edge in model.relations(key, body, errors):
            folder = FOLDERS[ref[0]]
            expected = f"{ref}.md" if ref[0] == key[0] else f"../{folder}/{ref}.md"
            if url != expected:
                errors.append(f"{key} 잘못된 링크: {ref}")
            if edge in edges:
                errors.append(f"{key} 중복 관계: {ref}")
            edges.add(edge)
        needed = {"K": "S", "D": "K"}.get(key[0])
        evidence = section(body, "근거")
        if re.search(r"\[[A-Z]-[0-9]+\]", model.LINK.sub("", evidence)):
            errors.append(f"{key} 근거 링크 형식 확인")
        if needed and not any(ref.startswith(needed) for ref, _ in model.LINK.findall(evidence)):
            errors.append(f"{key} 근거에 {needed} 문서 링크 필요")
    for edge in sorted(edges):
        for key in (edge.source, edge.target):
            if key not in files:
                errors.append(f"존재하지 않는 근거: {key}")
    if errors:
        raise ValueError("\n".join(errors))
    model.check_cycles(files, edges)
    return files, edges


def load(root, candidate=None):
    return model.dependencies(*records(root, candidate))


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
    tasks = {int(item["number"]): item for item in issues
             if item.get("state", "open").lower() == "open" and "pull_request" not in item}
    candidates = set()
    deps = {}
    for number, item in tasks.items():
        refs = issue_refs(item)
        if refs & affected:
            candidates.add(number)
            print(f"검토 후보 #{number} · 근거 {', '.join(sorted(refs & affected))}")
        if not refs or refs - set(graph):
            print(f"연결 확인 필요 #{number} · 근거 누락 또는 알 수 없는 ID")
        prerequisites = section(item.get("body") or "", "선행 업무")
        deps[number] = {int(n) for n in re.findall(r"^- #([1-9][0-9]*)[ \t]*\r?$", prerequisites, re.M)}
    downstream = impact(deps, candidates) - candidates
    for number in sorted(downstream):
        linked = sorted(deps[number] & (candidates | downstream))
        print(f"검토 후보 #{number} · 선행 업무", *(f"#{n}" for n in linked))


def include_previous(graph, changed, base, root):
    """A removed challenge or replacement can still affect its old target."""
    if not re.fullmatch("[0-9a-f]{40}", base):
        raise ValueError("비교 기준 커밋 SHA 확인 필요")
    old_edges: set[model.Edge] = set()
    errors: list[str] = []
    for key in changed:
        if key not in graph:
            raise ValueError(f"알 수 없는 ID: {key}")
        path = f"{FOLDERS[key[0]]}/{key}.md"
        if not subprocess.check_output(["git", "ls-tree", base, "--", path], cwd=root):
            continue
        old = subprocess.check_output(["git", "show", f"{base}:{path}"], cwd=root, text=True)
        for ref, _, edge in model.relations(key, old, errors):
            if ref in graph:
                old_edges.add(edge)
    if errors:
        raise ValueError("\n".join(errors))
    for key, refs in model.dependencies(graph, old_edges).items():
        graph[key].update(refs)


def usage(keys, edges, ids, issues):
    if not ids:
        raise ValueError("활용도를 확인할 ID가 필요합니다")
    graph = model.dependencies(keys, edges, citations_only=True)
    for key in ids:
        reached = impact(graph, [key])
        decisions = sorted(k for k in reached - {key} if k.startswith("D-"))
        print(f"{key} 인용 결정 {len(decisions)}건", *decisions)
        if issues is None:
            print("업무 미조회")
            continue
        tasks = sorted({int(item["number"]) for item in issues
                        if "pull_request" not in item and issue_refs(item) & reached})
        print(f"인용 업무 {len(tasks)}건", *(f"#{n}" for n in tasks))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["lint", "impact", "graph", "usage"])
    parser.add_argument("ids", nargs="*")
    parser.add_argument("--demo", action="store_true")
    parser.add_argument("--issues", type=Path, help="JSON array from GitHub issues")
    parser.add_argument("--base", help="Compare old relations from a base commit SHA")
    parser.add_argument("--changed-files", type=Path, help="NUL-separated Git paths")
    args = parser.parse_intermixed_args()
    root = ROOT / "examples/booking" if args.demo else ROOT
    keys, edges = records(root)
    graph = model.dependencies(keys, edges)
    source = args.issues or (root / "issues.json" if args.demo else None)
    issues = None
    if source and args.action in ("usage", "impact"):
        issues = json.loads(source.read_text(encoding="utf-8"))
    if args.action == "lint":
        print(f"구조 검사 통과 · {len(graph)}개 문서 · {len(edges)}개 관계")
        for edge in sorted(edges):
            if edge.kind not in model.CITATIONS:
                print("적용 범위 검토", *edge)
    elif args.action == "usage":
        usage(keys, edges, args.ids, issues)
    elif args.action == "graph":
        if not graph:
            print("등록된 실제 문서가 없습니다. 예시는 --demo로 확인하세요.")
            return
        print("```mermaid\nflowchart LR")
        for key in sorted(keys):
            print(f'    {key.replace("-", "_")}["{key}"]')
        for start, kind, end in sorted(edges):
            print(f'    {start.replace("-", "_")} -->|{model.LABELS[kind]}| {end.replace("-", "_")}')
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
        if args.base:
            include_previous(graph, changed, args.base, root)
        report(graph, changed, issues)


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, KeyError, subprocess.CalledProcessError) as error:
        sys.exit(str(error))
