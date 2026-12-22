"""Preview or install the team wiki from this checkout without staging or publishing."""
import argparse
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
SKILLS = ("team-knowledge", "team-lint", "team-pull", "team-task")
FILES = (
    "engine/__init__.py", "engine/github_links.py", "engine/personal.py",
    "engine/wiki_home.py", "engine/relations.py", "engine/wiki.py", "viewer/build.py", "viewer/graph.js",
    "viewer/index.html", "viewer/style.css", ".github/agents/wiki-reviewer.agent.md",
    ".agents/skills/team-pull/scripts/pull.sh",
    *(f".agents/skills/team-knowledge/templates/{name}.md" for name in
      ("Overview", "Resources", "Requirements", "Domain", "Design", "Research", "Guide")),
)
TEMPLATES = (".github/DISCUSSION_TEMPLATE/ideas.yml", ".github/ISSUE_TEMPLATE/task.md",
             ".github/pull_request_template.md")
GUIDE = "TEAM-WIKI.md"


def read(path):
    return (ROOT / path).read_text(encoding="utf-8")


def workflow(branch):
    # Keep the maintained Actions pins and PR permissions in one place.
    source = read(".github/workflows/wiki.yml")
    substitutions = {
        "name: Wiki checks": "name: Team wiki checks",
        "branches: [main]": f"branches: ['{branch}']",
        "github.ref == 'refs/heads/main'": (
            f"vars.TEAM_WIKI_PAGES == 'true' && github.ref == 'refs/heads/{branch}'"),
        "          python3 -B -m unittest discover -s tests -v\n": "",
        '--project projects/team-wiki --examples': '--project .',
    }
    for old, new in substitutions.items():
        if old not in source:
            raise ValueError("원본 워크플로 변경 확인 필요 " + old)
        source = source.replace(old, new)
    return source


def resources(repo, branch, name):
    files = {path: read(path) for path in (*FILES, *TEMPLATES)}
    for skill in SKILLS:
        for suffix in ("SKILL.md", "agents/openai.yaml"):
            key = f".agents/skills/{skill}/{suffix}"
            files[key] = read(key)
    for key in ("knowledge/.gitkeep", "sources/.gitkeep", "ontology.json"):
        files[key] = read("templates/project/" + key)
    files["team-wiki-name.txt"] = name + "\n"
    files[".github/workflows/team-wiki.yml"] = workflow(branch)
    files["engine/github_links.py"] = files["engine/github_links.py"].replace(
        'DEFAULT_BRANCH = "main"', f'DEFAULT_BRANCH = "{branch}"')
    rules = read("AGENTS.md")
    rules = rules[rules.index("## 언제 어떤 절차"):]
    rules = rules.replace("README의 구조 검사와 회귀 테스트", "아래 구조 검사와 프로젝트의 회귀 테스트")
    rules = rules.replace("기능 변경 시 PROGRESS.md를 갱신한다. ", "")
    files[GUIDE] = rules + "\n" + read(".agents/skills/team-init/references/project.md")
    files["AGENTS.md"] = "팀 업무 시작 시 [팀 위키 규칙](TEAM-WIKI.md)을 읽고 해당 절차를 적용한다.\n"
    for key, body in files.items():
        if key.endswith((".md", ".sh")):
            body = re.sub(r"\bmain\b", lambda _: branch, body, flags=re.ASCII)
            files[key] = (body.replace("cryscham123/my_llm_wiki", repo)
                          .replace("4 --owner cryscham123", '"$NUMBER" --owner "$OWNER"')
                          .replace("Projects는 이 팀의 #4를 사용한다. 다른 팀은 연결된 보드를 확인한다.",
                                   "연결된 프로젝트 목록에서 이 팀의 보드 소유자 OWNER와 번호 NUMBER를 확인한다.")
                          .replace("기본 프로젝트는 `projects/team-wiki/`다.", "기본 프로젝트는 저장소 루트다.")
                          .replace("README.md#개인-메모에서-공용-제안까지", GUIDE + "#개인-기록")
                          .replace("Wiki checks의", "Team wiki checks의")
                          .replace("README의 `--issues`", GUIDE + "의 `--issues`")
                          .replace("python3 -B -m unittest discover -s tests -q",
                                   "node --check viewer/graph.js"))
    files[GUIDE] = (f"# {repo} 팀 위키\n\n저장소는 `{repo}`, 기본 브랜치는 `{branch}`다. "
                    "도메인 기록은 저장소 루트의 ontology.json, knowledge/, sources/에 둔다.\n\n"
                    + files[GUIDE])
    return files


def plan(target, files):
    pending = {}
    conflicts = []
    for key, body in files.items():
        path = target / key
        parents = [target / p for p in Path(key).parents]
        if (any(p.is_symlink() or (p.exists() and not p.is_dir()) for p in parents)
                or path.is_symlink() or (path.exists() and not path.is_file())):
            conflicts.append(key)
            continue
        if path.exists():
            if key in TEMPLATES or key.endswith("/.gitkeep"):
                print("기존 파일 유지", key)
                continue
            if key == "ontology.json" and (target / GUIDE).is_file():
                continue
            if key == "AGENTS.md":
                if body.strip().encode() not in path.read_bytes().splitlines():
                    pending[key] = ("ab", b"\n\n" + body.encode())
                continue
            if path.read_bytes() != body.encode():
                conflicts.append(key)
            continue
        pending[key] = ("xb", body.encode())
    if conflicts:
        raise ValueError("쓰기 전 중단 · 경로 또는 내용 충돌 " + ", ".join(conflicts))
    return pending


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("target", type=Path)
    cli.add_argument("--repo", required=True, help="OWNER/REPO")
    cli.add_argument("--branch", default="main", help="team default branch")
    cli.add_argument("--name", help="viewer display name")
    cli.add_argument("--apply", action="store_true")
    args = cli.parse_args()
    if (not re.fullmatch(r"[A-Za-z0-9][\w-]*/[A-Za-z0-9_.-]+", args.repo, re.ASCII)
            or ".." in args.repo or args.repo.endswith("/.")):
        cli.error("GitHub 저장소 소유자와 이름을 확인하세요")
    if not re.fullmatch(r"[A-Za-z0-9_][A-Za-z0-9_./-]*", args.branch):
        cli.error("기본 브랜치 형식을 확인하세요")
    subprocess.run(["git", "check-ref-format", "--branch", args.branch],
                   check=True, stdout=subprocess.DEVNULL)
    name = (args.name or args.repo.split("/")[1]).strip()
    if not name or not name.isprintable():
        cli.error("한 줄짜리 프로젝트 이름을 입력하세요")
    dest = args.target.expanduser().absolute()
    if dest.is_symlink() or dest.resolve() == ROOT or (dest / ".git").is_symlink():
        cli.error("대상은 별도 프로젝트 루트여야 합니다")
    dest = dest.resolve()
    existing = (dest / ".git").exists()
    parent = next(p for p in (dest, *dest.parents) if p.exists())
    top = subprocess.run(["git", "rev-parse", "--show-toplevel"], cwd=parent,
                         capture_output=True, text=True)
    if (top.returncode == 0 and Path(top.stdout.strip()).resolve() != dest) or (existing and top.returncode):
        cli.error("기존 저장소 내부 경로입니다. 프로젝트 루트를 지정하세요")
    if existing:
        origin = subprocess.run(["git", "remote", "get-url", "origin"], cwd=dest,
                                text=True, capture_output=True).stdout.strip()
        match = re.fullmatch(r"(?:git@github.com:|https://github.com/)([^/]+/[^/]+?)(?:\.git)?/?", origin)
        if match and match[1].lower() != args.repo.lower():
            cli.error("현재 origin과 --repo가 다릅니다. 팀 원본과 대상 저장소를 확인하세요")
    files = resources(args.repo, args.branch, name)
    if not existing and not (dest / ".gitignore").exists():
        files[".gitignore"] = read(".gitignore")
    changes = plan(dest, files)
    print("적용" if args.apply else "미리보기", dest, args.repo, args.branch)
    for key, (mode, _) in changes.items():
        print("추가" if mode == "ab" else "생성", key)
    if not args.apply:
        return
    if not existing:
        subprocess.run(["git", "init", "-q", "-b", args.branch, str(dest)], check=True)
    for key, (mode, content) in changes.items():
        path = dest / key
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open(mode) as stream:
            stream.write(content)
    print("적용한 파일", len(changes))


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, subprocess.CalledProcessError) as exc:
        sys.exit(str(exc))
