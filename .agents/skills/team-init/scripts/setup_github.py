"""Inspect GitHub first. Mutations require a specific feature flag plus --apply."""
import argparse
import json
import re
import subprocess
import sys

LINKS = """
query($owner:String!, $name:String!) {
  repository(owner:$owner, name:$name) {
    projectsV2(first:100) {
      nodes { number title url id owner { ... on User {login} ... on Organization {login} } }
      pageInfo { hasNextPage }
    }
  }
}"""
STATUS = """
mutation($field:ID!, $options:[ProjectV2SingleSelectFieldOptionInput!]!) {
  updateProjectV2Field(input:{fieldId:$field, singleSelectOptions:$options}) {
    projectV2Field { ... on ProjectV2SingleSelectField { options {name} } }
  }
}"""
STATES = {"Backlog": "GRAY", "Ready": "YELLOW", "In Progress": "BLUE",
          "Blocked": "RED", "Done": "GREEN"}


def gh(*args, payload=None):
    return subprocess.check_output(["gh", *args], text=True,
                                   input=json.dumps(payload) if payload else None).strip()


def api(endpoint, *args):
    result = gh("api", endpoint, *args)
    return json.loads(result) if result else {}


def boards(repo):
    owner, name = repo.split("/")
    result = api("graphql", "-f", "query=" + LINKS, "-f", "owner=" + owner, "-f", "name=" + name)
    projects = result["data"]["repository"]["projectsV2"]
    if projects["pageInfo"]["hasNextPage"]:
        raise ValueError("연결 보드 100개 초과 · 전체 목록 수동 확인 필요")
    return projects["nodes"]


def new_board(repo):
    owner, name = repo.split("/")
    title = f"{name} · Team Wiki"
    listing = json.loads(gh("project", "list", "--owner", owner, "--closed", "--limit", "100", "--format", "json"))
    if listing["totalCount"] > len(listing["projects"]) or any(
            p["title"] == title for p in listing["projects"]):
        raise ValueError("기존 보드 확인 필요 · 자동 중복 생성을 중단합니다")
    created = json.loads(gh("project", "create", "--owner", owner, "--title", title, "--format", "json"))
    number = str(created["number"])
    print("신규 보드", created["url"], flush=True)
    fields = json.loads(gh("project", "field-list", number, "--owner", owner, "--format", "json"))
    status = next(f for f in fields["fields"] if f["name"] == "Status")
    options = [{"name": name, "color": color, "description": ""} for name, color in STATES.items()]
    result = json.loads(gh("api", "graphql", "--input", "-", payload={
        "query": STATUS, "variables": {"field": status["id"], "options": options}}))
    saved = result["data"]["updateProjectV2Field"]["projectV2Field"]["options"]
    if [o["name"] for o in saved] != list(STATES):
        raise ValueError("신규 보드 상태 확인 필요")
    gh("project", "link", number, "--owner", owner, "--repo", repo)
    if not any(b["id"] == created["id"] for b in boards(repo)):
        raise ValueError("보드 연결 확인 필요")


def setup(repo, apply=False, collaboration=False, pages=False):
    path = f"repos/{repo}"
    metadata = api(path)
    if metadata["full_name"].lower() != repo.lower():
        raise ValueError("GitHub 저장소 불일치")
    branch = metadata["default_branch"]
    print("저장소", repo, branch, metadata["visibility"])
    if collaboration:
        linked = boards(repo)
        print("연결 보드", [p["url"] for p in linked] or "없음 · 새 보드 생성 대상")
        print("Discussions", metadata["has_discussions"], "Issues", metadata["has_issues"])
        if apply:
            if not linked:
                new_board(repo)
            if not metadata["has_discussions"] or not metadata["has_issues"]:
                changed = api(path, "-X", "PATCH", "-F", "has_discussions=true", "-F", "has_issues=true")
                if not (changed["has_discussions"] and changed["has_issues"]):
                    raise ValueError("Discussions 또는 Issues 활성화 확인 필요")
    if pages:
        site = path + "/pages"
        if metadata["has_pages"]:
            current = api(site)
            print("기존 Pages 유지", current["html_url"], current.get("cname"), current["build_type"])
            return
        print("게시 대상 · 기본 브랜치의 지식과 출처 본문 전체")
        if apply:
            if metadata["private"]:
                raise ValueError("비공개 저장소의 공개 배포는 별도 권한·공개 범위 확인 필요")
            workflow = path + "/actions/workflows/team-wiki.yml"
            active = api(workflow)
            if active["state"] != "active":
                raise ValueError("기본 브랜치의 팀 위키 워크플로 확인 필요")
            api(site, "-X", "POST", "-f", "build_type=workflow")
            current = api(site)
            print("Pages 설정", current["html_url"])
            if current["build_type"] != "workflow":
                raise ValueError("Pages 게시 방식 확인 필요")
            gh("variable", "set", "TEAM_WIKI_PAGES", "--repo", repo, "--body", "true")
            api(workflow + "/dispatches", "-X", "POST", "-f", "ref=" + branch)
            print("배포 요청 완료 · 실행 결과와 게시 URL을 별도 검증하세요")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("repo")
    parser.add_argument("--collaboration", action="store_true")
    parser.add_argument("--pages", action="store_true")
    parser.add_argument("--apply", action="store_true")
    args = parser.parse_args()
    if not re.fullmatch(r"[a-zA-Z0-9_-]+/[a-zA-Z0-9_.-]+", args.repo) or args.repo.endswith(("/.", "/..")):
        parser.error("OWNER/REPO 형식을 확인하세요")
    try:
        setup(args.repo, args.apply, args.collaboration, args.pages)
    except (OSError, ValueError, KeyError, TypeError, StopIteration, subprocess.CalledProcessError) as exc:
        sys.exit(f"설정 중단 · 이미 생성된 항목부터 확인하세요. {exc}")
