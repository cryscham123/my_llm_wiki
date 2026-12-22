"""Install a team wiki locally, or explicitly prepare its GitHub repository."""

import argparse
import re
import subprocess
import sys
import tempfile
from pathlib import Path


ROOT = Path(__file__).resolve().parent
INIT = ROOT / ".agents/skills/team-init/scripts/init.py"
SETUP = ROOT / ".agents/skills/team-init/scripts/setup_github.py"
REPO_PATTERN = re.compile(r"[A-Za-z0-9][\w-]*/[A-Za-z0-9_.-]+", re.ASCII)


def command(argv, *, cwd=None, capture=False):
    return subprocess.run(
        [str(part) for part in argv], cwd=cwd, check=True, text=True,
        capture_output=capture,
    )


def init_command(args, target):
    argv = [sys.executable, "-B", INIT, target, "--repo", args.repo,
            "--branch", args.branch]
    if args.name is not None:
        argv += ["--name", args.name]
    if args.apply:
        argv.append("--apply")
    command(argv)


def validate(target):
    with tempfile.TemporaryDirectory(prefix="team-wiki-build-") as temporary:
        output = Path(temporary) / "index.html"
        command([sys.executable, "-B", "engine/wiki.py", "lint"], cwd=target)
        command(["node", "--check", "viewer/graph.js"], cwd=target)
        command([sys.executable, "-B", "viewer/build.py", "--output", output],
                cwd=target)


def git_output(target, *args):
    return command(["git", *args], cwd=target, capture=True).stdout


def matching_origin(target, repo):
    try:
        origin = git_output(target, "remote", "get-url", "origin").strip()
    except subprocess.CalledProcessError:
        return False
    match = re.fullmatch(
        r"(?:git@github\.com:|https://github\.com/)([^/]+/[^/]+?)(?:\.git)?/?",
        origin,
    )
    return bool(match and match.group(1).lower() == repo.lower())


def setup_command(args, *, apply):
    argv = [sys.executable, "-B", SETUP, args.repo, "--collaboration"]
    if apply:
        argv.append("--apply")
    if args.no_publish:
        argv.append("--no-publish")
    command(argv)


def require_new_target(target):
    if target.is_symlink() or (target.exists() and not target.is_dir()):
        raise ValueError("--create 대상은 새 디렉터리여야 합니다")
    if target.exists() and next(target.iterdir(), None) is not None:
        raise ValueError("--create는 파일과 Git 이력이 없는 빈 대상에서만 사용할 수 있습니다")


def verify_owner(repo):
    owner = repo.split("/", 1)[0]
    response = command(["gh", "api", "-i", "user", "--jq", ".login"], capture=True).stdout
    login = response.strip().splitlines()[-1]
    # Classic tokens expose scopes. Fine-grained tokens rely on the actual API check.
    for line in response.splitlines():
        if line.lower().startswith("x-oauth-scopes:"):
            scopes = {v.strip() for v in line.partition(":")[2].split(",")}
            if "project" not in scopes:
                raise ValueError("새 보드 생성에 project 쓰기 권한이 필요합니다. gh auth refresh -h github.com -s project")
    if login.lower() != owner.lower():
        raise ValueError(f"로그인 계정 {login!r}과 저장소 소유자 {owner!r}가 다릅니다")


def create_repository(args, target):
    verify_owner(args.repo)
    init_command(args, target)
    validate(target)
    created = git_output(target, "ls-files", "--others", "--exclude-standard", "-z")
    paths = [path for path in created.split("\0") if path]
    if ".github/workflows/team-wiki.yml" not in paths or "engine/wiki_home.py" not in paths:
        raise ValueError("초기 파일의 Git 제외 설정을 확인하세요")
    command(["git", "add", "--", *paths], cwd=target)
    command(["git", "commit", "-m", "Initialize team wiki"], cwd=target)
    visibility = "--" + args.create
    command(["gh", "repo", "create", args.repo, visibility, "--source", target,
             "--remote", "origin", "--push"])
    remote_workflow_ready(args)
    setup_command(args, apply=True)


def remote_workflow_ready(args):
    branch = command(
        ["gh", "repo", "view", args.repo, "--json", "defaultBranchRef",
         "--jq", ".defaultBranchRef.name"], capture=True,
    ).stdout.strip()
    if branch != args.branch:
        raise ValueError(
            f"원격 기본 브랜치는 {branch!r}입니다. --branch 값을 일치시키세요")
    command(["gh", "api",
             f"repos/{args.repo}/contents/.github/workflows/team-wiki.yml?ref={branch}",
             "--silent"])


def existing_github(args, target):
    if not (target / ".git").exists() or not matching_origin(target, args.repo):
        raise ValueError("--github 대상은 --repo와 origin이 일치하는 기존 Git 저장소여야 합니다")
    staged = git_output(target, "diff", "--cached", "--binary")
    init_command(args, target)
    if git_output(target, "diff", "--cached", "--binary") != staged:
        raise ValueError("기존 스테이징 영역이 변경되어 GitHub 설정을 중단합니다")
    if args.apply:
        validate(target)
        remote_workflow_ready(args)
    setup_command(args, apply=args.apply)


def parser():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("target", type=Path)
    cli.add_argument("--repo", required=True, help="OWNER/REPO")
    cli.add_argument("--branch", default="main")
    cli.add_argument("--name")
    cli.add_argument("--apply", action="store_true")
    mode = cli.add_mutually_exclusive_group()
    mode.add_argument("--create", choices=("public", "private"))
    mode.add_argument("--github", action="store_true")
    cli.add_argument("--no-publish", action="store_true")
    return cli


def main(argv=None):
    cli = parser()
    args = cli.parse_args(argv)
    if (not REPO_PATTERN.fullmatch(args.repo) or ".." in args.repo
            or args.repo.endswith("/.")):
        cli.error("GitHub 저장소 소유자와 이름을 확인하세요")
    if args.no_publish and not (args.create or args.github):
        cli.error("--no-publish는 --create 또는 --github와 함께 사용하세요")
    target = args.target.expanduser().absolute()
    name_file = target / "team-wiki-name.txt"
    if not args.name and not target.is_symlink() and not name_file.is_symlink() and name_file.is_file():
        args.name = name_file.read_text(encoding="utf-8").strip()
    if args.create:
        require_new_target(target)
        if args.apply:
            create_repository(args, target)
        else:
            init_command(args, target)
            print(f"GitHub 생성 미리보기 {args.repo} {args.create}")
        return
    if args.github:
        existing_github(args, target)
        return
    init_command(args, target)
    if args.apply:
        validate(target)


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, subprocess.CalledProcessError) as exc:
        sys.exit(f"초기화 중단 · {exc}")
