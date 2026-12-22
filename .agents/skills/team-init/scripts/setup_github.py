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
CREATE = """
mutation($owner:ID!, $repo:ID!, $title:String!) {
  createProjectV2(input:{ownerId:$owner,repositoryId:$repo,title:$title}) {
    projectV2 { id number title url }
  }
}"""
DETAIL = """
query($id:ID!) {
  node(id:$id) { ... on ProjectV2 {
    closed
    items(first:1) { totalCount }
    field(name:"Status") { ... on ProjectV2SingleSelectField {
      id options { id name color description }
    } }
    views(first:100) {
      pageInfo { hasNextPage }
      nodes { number layout verticalGroupByFields(first:5) {
        nodes { ... on ProjectV2SingleSelectField { id } }
      } }
    }
  } }
}"""
BOARD = """
mutation($id:ID!) {
  createProjectV2View(input:{projectId:$id, name:"업무 상태", layout:BOARD_LAYOUT}) {
    projectV2View { number }
  }
}"""
STATES = {
    "AI Suggest": ("PURPLE", "팀이 검토할 AI 업무 초안"),
    "Backlog": ("GRAY", "채택한 업무"),
    "Ready": ("BLUE", "바로 착수할 수 있는 업무"),
    "In Progress": ("YELLOW", "진행 중"),
    "Blocked": ("RED", "변경안 또는 선행 조건 확인 필요"),
    "Done": ("GREEN", "증거 확인 완료"),
}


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


def graphql(query, **variables):
    result = json.loads(gh("api", "graphql", "--input", "-",
                           payload={"query": query, "variables": variables}))
    if result.get("errors"):
        raise ValueError("Projects 요청 실패 · 권한 및 보드 상태 확인 필요")
    return result["data"]


def status_options(current, *, fresh=False):
    # Include the original option IDs so existing assignments remain intact.
    previous = {item["name"]: item for item in current}
    if not fresh and set(previous) not in (set(STATES), set(STATES) - {"AI Suggest"}):
        raise ValueError("사용자 지정 Status 유지 · 자동 변경 중단")
    if not fresh:
        color, description = STATES["AI Suggest"]
        if "AI Suggest" in previous:
            return current
        return [dict(name="AI Suggest", color=color, description=description), *current]
    return [previous.get(name, dict(name=name, color=color, description=description))
            for name, (color, description) in STATES.items()]


def kanban_number(detail):
    if detail["views"]["pageInfo"]["hasNextPage"]:
        raise ValueError("보드 뷰 전체 목록 확인 필요")
    for view in detail["views"]["nodes"]:
        if view["layout"] == "BOARD_LAYOUT" and any(
                field.get("id") == detail["field"]["id"]
                for field in view["verticalGroupByFields"]["nodes"]):
            return view["number"]
    return None


def configure_board(project, *, fresh=False):
    detail = graphql(DETAIL, id=project["id"])["node"]
    if detail["closed"] or (fresh and detail["items"]["totalCount"]):
        raise ValueError("닫혀 있거나 초기화 중 업무가 추가된 보드 확인 필요")
    status = detail["field"]
    options = status_options(status["options"], fresh=fresh)
    number = kanban_number(detail)
    if options != status["options"]:
        graphql(STATUS, field=status["id"], options=options)
    if number is None:
        graphql(BOARD, id=project["id"])
    saved = graphql(DETAIL, id=project["id"])["node"]
    actual = saved["field"]["options"]
    if ([o["name"] for o in actual] != [o["name"] for o in options]
            or any(o.get("id") and o["id"] != a["id"] for o, a in zip(options, actual))):
        raise ValueError("Status 이름과 기존 열 ID 확인 필요")
    number = kanban_number(saved)
    if not number:
        raise ValueError("Status 칸반의 그룹 기준 확인 필요")
    print("업무 칸반", project["url"] + f"/views/{number}", flush=True)


def new_board(repo, metadata):
    owner, name = repo.split("/")
    title = f"{name} · Team Wiki"
    listing = json.loads(gh("project", "list", "--owner", owner, "--closed", "--limit", "100", "--format", "json"))
    if listing["totalCount"] > len(listing["projects"]) or any(
            p["title"] == title for p in listing["projects"]):
        raise ValueError("기존 보드 확인 필요 · 자동 중복 생성을 중단합니다")
    try:
        created = graphql(CREATE, owner=metadata["owner"]["node_id"], repo=metadata["node_id"],
                          title=title)["createProjectV2"]["projectV2"]
    except subprocess.CalledProcessError as exc:
        raise ValueError("Projects 생성 실패 · gh auth status로 project 쓰기 권한을 확인하세요") from exc
    print("신규 보드", created["url"], flush=True)
    if not any(b["id"] == created["id"] for b in boards(repo)):
        raise ValueError("보드 연결 확인 필요")
    configure_board(created, fresh=True)


def setup(repo, apply=False, collaboration=False, pages=False, no_publish=False):
    path = f"repos/{repo}"
    metadata = api(path)
    if metadata["full_name"].lower() != repo.lower():
        raise ValueError("GitHub 저장소 불일치")
    branch = metadata["default_branch"]
    print("저장소", repo, branch, metadata["visibility"])
    publish = not no_publish and metadata["visibility"] == "public" and not metadata["private"]
    if pages and not publish and apply:
        raise ValueError("비공개 저장소의 자동 게시를 지원하지 않습니다")
    if publish and (pages or collaboration):
        publish_views(repo, metadata, branch, apply, collaboration)
    if collaboration:
        linked = boards(repo)
        print("연결 보드", [p["url"] for p in linked] or "없음 · 새 보드 생성 대상")
        print("Discussions", metadata["has_discussions"], "Issues", metadata["has_issues"])
        if apply:
            if not linked:
                new_board(repo, metadata)
            elif (len(linked) == 1 and linked[0].get("title") == repo.split("/")[1] + " · Team Wiki"
                  and linked[0]["owner"]["login"].lower() == repo.split("/")[0].lower()):
                configure_board(linked[0])
            if not metadata["has_discussions"] or not metadata["has_issues"]:
                changed = api(path, "-X", "PATCH", "-F", "has_discussions=true", "-F", "has_issues=true")
                if not (changed["has_discussions"] and changed["has_issues"]):
                    raise ValueError("Discussions 또는 Issues 활성화 확인 필요")


def publish_views(repo, metadata, branch, apply, sync):
    path = f"repos/{repo}"
    site = path + "/pages"
    workflow = path + "/actions/workflows/team-wiki.yml"
    existing = metadata["has_pages"]
    if existing:
        current = api(site)
        print("기존 Pages 유지", current["html_url"], current.get("cname"), current["build_type"])
    else:
        print("Pages 공개 대상 · 기본 브랜치의 지식과 출처 본문 전체")
    if sync:
        print("GitHub Wiki Home 자동 영역 갱신", f"https://github.com/{repo}/wiki")
    if not apply or (existing and not sync):
        return
    if api(workflow)["state"] != "active":
        raise ValueError("기본 브랜치의 팀 위키 워크플로 확인 필요")
    if not existing:
        api(site, "-X", "POST", "-f", "build_type=workflow")
        current = api(site)
        print("Pages 설정", current["html_url"])
        if current["build_type"] != "workflow":
            raise ValueError("Pages 게시 방식 확인 필요")
        gh("variable", "set", "TEAM_WIKI_PAGES", "--repo", repo, "--body", "true")
    if sync:
        if not metadata["has_wiki"]:
            api(path, "-X", "PATCH", "-F", "has_wiki=true")
        gh("variable", "set", "TEAM_WIKI_SYNC", "--repo", repo, "--body", "true")
        print(f"첫 문서가 없으면 https://github.com/{repo}/wiki/_new 에서 Home을 저장하세요.")
    api(workflow + "/dispatches", "-X", "POST", "-f", "ref=" + branch)
    print("배포 요청 완료 · 실행 결과와 게시 URL을 별도 검증하세요")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("repo")
    parser.add_argument("--collaboration", action="store_true")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--pages", action="store_true")
    mode.add_argument("--no-publish", action="store_true")
    parser.add_argument("--apply", action="store_true")
    args = parser.parse_args()
    if not re.fullmatch(r"[a-zA-Z0-9_-]+/[a-zA-Z0-9_.-]+", args.repo) or args.repo.endswith(("/.", "/..")):
        parser.error("OWNER/REPO 형식을 확인하세요")
    try:
        setup(args.repo, args.apply, args.collaboration, args.pages, args.no_publish)
    except (OSError, ValueError, KeyError, TypeError, StopIteration, subprocess.CalledProcessError) as exc:
        sys.exit(f"설정 중단 · 이미 생성된 항목부터 확인하세요. {exc}")
