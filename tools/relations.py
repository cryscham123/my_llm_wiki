"""Typed relations for the Markdown records, without a second graph database."""
import re
from typing import NamedTuple

FOLDERS = {"S": "sources", "K": "knowledge", "D": "decisions"}
ID = r"[SKD]-[0-9]{3,}"
LINK = re.compile(rf"\[({ID})\]\(([^)]+)\)")
RULES = {
    "contradicts": {"SK", "KK"},
    "supersedes": {"SS", "KK", "DD"},
    "invalidates": {"SK", "KK", "KD", "DD"},
    "derived_from": {"KK"},
}
LABELS = {"supports": "뒷받침", "justifies": "판단 근거",
          "contradicts": "반박", "supersedes": "대체", "invalidates": "무효화",
          "derived_from": "도출 근거"}
CITATIONS = {"supports", "justifies", "derived_from"}


class Edge(NamedTuple):
    source: str
    kind: str
    target: str


def section(text, heading):
    pattern = rf"^## {re.escape(heading)}[ \t]*\r?\n(.*?)(?=^## |\Z)"
    match = re.search(pattern, text, re.M | re.S)
    return match.group(1).strip() if match else ""


def relations(key, body, errors):
    for ref, url in LINK.findall(section(body, "근거")):
        kind = {"SK": "supports", "KD": "justifies"}.get(ref[0] + key[0])
        if not kind:
            errors.append(f"{key} 근거 유형 확인: {ref}")
            continue
        yield ref, url, Edge(ref, kind, key)
    for line in section(body, "관계").splitlines():
        if not line.strip():
            continue
        parsed = re.fullmatch(rf"- (\w+) {LINK.pattern}(?:\s+.*)?", line)
        if not parsed or len(LINK.findall(line)) != 1:
            errors.append(f"{key} 관계 형식 확인")
            continue
        kind, ref, url = parsed.groups()
        if ref == key or key[0] + ref[0] not in RULES.get(kind, set()):
            errors.append(f"{key} 허용되지 않는 관계: {kind} {ref}")
            continue
        yield ref, url, Edge(key, kind, ref)


def dependencies(keys, edges, *, citations_only=False):
    graph: dict[str, set[str]] = {key: set() for key in keys}
    for source, kind, target in edges:
        if citations_only and kind not in CITATIONS:
            continue
        if kind == "derived_from":
            graph[source].add(target)
        else:
            graph[target].add(source)
        if kind == "contradicts" and source.startswith("K"):
            graph[source].add(target)
    return graph


def check_cycles(keys, edges):
    for kind in ("supersedes", "derived_from"):
        links: dict[str, set[str]] = {key: set() for key in keys}
        for source, label, target in edges:
            if label == kind:
                links[source].add(target)
        while links:
            leaves = {key for key, refs in links.items() if not refs}
            if not leaves:
                raise ValueError(f"{kind} 순환 관계 확인: {', '.join(sorted(links))}")
            links = {key: refs - leaves for key, refs in links.items() if key not in leaves}
