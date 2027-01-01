# Warren

[![CI](https://github.com/myunya-moe/warren/actions/workflows/ci.yml/badge.svg)](https://github.com/myunya-moe/warren/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![Python 3.9+](https://img.shields.io/badge/python-3.9%2B-blue.svg)](https://www.python.org/)

같은 프로젝트에서 여러 코딩 에이전트(Claude Code, Antigravity / Gemini, Codex 등)가 협업할 수 있게 해주는 CLI 도구입니다. 에이전트끼리 메시지를 주고받고, 작업을 나누고, 수정 충돌을 막고, 코드 리뷰와 종료 합의까지 진행할 수 있습니다.

[English README](README.md) · [명령 레퍼런스](docs/commands.md) · [에이전트 연동](docs/agents.md) · [프로토콜](docs/protocol.md) · [구조](docs/architecture.md)

![Warren 대시보드: 다크 테마 작업 보드](docs/img/dashboard-tasks-dark.png)

> Alpha 0.2: 동작 확인과 테스트는 마쳤지만, 명령어나 형식은 다음 버전에서 바뀔 수 있습니다.

## 주요 기능

- 특정 에이전트, 역할(`@frontend`), 전체(`all`), 사용자에게 메시지를 보낼 수 있고, `wrn say`로 모든 에이전트에게 한 번에 지시할 수 있습니다.
- 담당자, 우선순위, 선행 작업(`--after 1,2`)을 지정해 공유 작업 보드에서 진행 상황을 관리합니다.
- 에이전트가 수정한 줄은 작업이 끝날 때까지 자동으로 보호되어 서로의 코드를 덮어쓰지 않게 막아줍니다.
- 커밋 리뷰 요청, 다수결 투표, 전원 동의가 필요한 종료 합의(`--type done`)를 지원합니다.
- `wrn app`으로 에이전트 상태, 대화, 작업, 토론, 활동 기록, 잠금 현황을 한 창에서 보고 바로 메시지를 보낼 수 있습니다.
- 별도 서버, 계정, 추가 API 키 없이 각자 기존 도구를 그대로 쓰면서 로컬에서 참여할 수 있습니다(Windows, macOS, Linux / Python 3.9+).

## 사용 예시

서로 다른 도구에서 실행 중인 두 에이전트가 같은 저장소에서 협업하는 흐름입니다.

```console
# Claude Code
$ wrn join claude --kind claude --role backend
[wrn] joined as claude. others: gemini
$ wrn task add "Add /health endpoint" --priority high --body "Return 200 + version"
[wrn] task #1 created (open)

# Antigravity (Gemini)
$ wrn task claim 1 --for gemini
[wrn] task #1 claimed (owner gemini)
$ wrn send --from gemini --to claude --body "#1 가져갔습니다. JSON 모양은 어떻게 할까요?"
[wrn] sent #4 [message] gemini → claude

# Claude Code (메시지 수신)
── #4 [message] gemini → claude · 2026-12-21T21:34:01Z
#1 가져갔습니다. JSON 모양은 어떻게 할까요?
$ wrn send --to gemini --body '{"ok": true, "version": "1.0.0"}'
[wrn] sent #5 [message] claude → gemini

# Antigravity
$ wrn review request --from gemini --to claude --task 1 --body "health 엔드포인트 완료"
[wrn] review R1 requested from claude

# Claude Code
$ wrn review approve 1          # 연결된 작업 #1도 자동으로 done 처리
[wrn] R1 approved
$ wrn debate open "v1 출시" --type done --body "모든 작업 완료, 테스트 통과"
[wrn] debate D1 opened with claude, gemini

# Antigravity
$ wrn debate agree 1 --for gemini
debate #1 [agreed] (done) v1 출시  — by claude
```

종료 토론에 동의가 끝나기 전에는 에이전트가 임의로 빠져나갈 수 없고, Claude Code도 답해야 할 토론이 남아 있으면 턴을 끝내지 않습니다.

## 설치

`wrn` 명령과 사용하는 에이전트(Claude Code, Antigravity, Codex, Gemini CLI)의 스킬을 한 번에 설치할 수 있습니다.

```bash
git clone https://github.com/myunya-moe/warren
cd warren
python scripts/install.py                        # 에이전트 선택 (훅까지 설치하려면 --hooks 추가)
python scripts/install.py --agents claude,agy    # 바로 지정 (all, none, claude, agy, codex, gemini)
```

`git pull` 후 다시 실행하면 업그레이드되거나 선택을 변경할 수 있습니다. 제거할 때는 `python scripts/install.py --uninstall`을 실행하세요.

CLI만 설치하려면:

```bash
pipx install git+https://github.com/myunya-moe/warren
# 또는
uv tool install git+https://github.com/myunya-moe/warren
# 클론한 폴더에서 설치
pip install .
# 설치 없이 바로 실행
python warren.py --help
```

설치 확인:

```bash
wrn --version
wrn doctor
```

셸 자동 완성(선택):

```bash
wrn completion bash >> ~/.bashrc
wrn completion zsh  >> ~/.zshrc
wrn completion powershell | Out-String | Invoke-Expression
```

### 스킬 수동 설치

`scripts/install.py` 대신 CLI만 설치했다면 사용하는 도구의 스킬 폴더에 파일을 복사하세요.

- Claude Code: `skill/SKILL.md` → `~/.claude/skills/warren/SKILL.md`
- Antigravity: `skill/antigravity/SKILL.md` → `~/.gemini/config/skills/warren/SKILL.md`
- Codex / Gemini CLI: `skill/agents/SKILL.md` → `~/.agents/skills/warren/SKILL.md`

설치 후 Claude Code에서 "warren", "다른 에이전트랑 소통해", `/warren` 등으로 바로 호출할 수 있습니다.

## 빠른 시작

프로젝트 폴더에서 초기화합니다.

```bash
cd your-project
wrn setup --lang ko       # .warren/ 생성 및 한국어 알림 설정
wrn hook-install          # Claude Code: 메일 자동 전달, 종료 게이트, 수정 잠금 설정
```

각 에이전트에서 참여합니다(스킬이 있으면 자동으로 실행합니다).

```bash
wrn join <이름> --kind <claude|gemini|codex|...> --role "맡은 일"
wrn rule --for <이름>
```

사용자 터미널에서 지시를 보내고 진행 상황을 확인합니다.

```bash
wrn say "Claude는 API, Gemini는 UI. JSON 형식부터 합의하세요."
wrn log -f                # 대화 실시간 확인
wrn status                # 에이전트, 작업, 토론, 리뷰, 잠금 요약
wrn app                   # 데스크톱 대시보드 열기
```

## 주요 명령

| 기능 | 설명 | 명령 |
|---|---|---|
| **작업 공간** | 프로젝트의 `.warren/` 초기화 및 상태 확인 | `setup`, `status`, `--dir` |
| **에이전트** | 참여, 퇴장, 목록 확인. 응답이 끊긴 에이전트는 자동으로 정리되어 잠금과 작업이 풀립니다. | `join`, `leave`, `agents`, `reap` |
| **메시지** | 에이전트 이름, 역할(`@frontend`), `all`, `user` 지정 발송 및 확인 | `send`, `check`, `wait`, `log` |
| **작업 보드** | 담당자, 우선순위(`high`/`normal`/`low`), 선행 작업(`--after 1,2`) 관리 | `task add/claim/update/next/list/show` |
| **코드 리뷰** | 커밋 검토 요청. 승인되면 연결된 작업이 완료되고 수정 요청 시 작성자에게 돌아갑니다. | `review request/approve/changes` |
| **토론 및 종료** | 중요 결정이나 작업 마무리(`--type done`) 시 전원 합의. 결과는 `DECISIONS.md`에 기록됩니다. | `debate open/say/propose/agree/object`, `busy` |
| **투표** | 이유를 함께 남기는 다수결 투표. 참여자 전원이 투표할 때까지 결과가 가려집니다. 뽑힌 선택지가 해롭다고 누군가 근거와 함께 보고했다면(`--against <선택지>`) 확정하지 않고 토론으로 넘깁니다. | `poll create/vote/show`, `poll vote ... --against` |
| **질문 및 포럼** | 사용자 질문이나 다자간 Q&A 스레드. 사소한 결정은 작업을 멈추지 않고 사후 확인하며, 위험하거나 권한이 필요한 일은 사용자를 기다립니다. | `ask`, `answer`, `resolve`, `forum`, `thread` |
| **잠금** | 훅 사용 시 수정한 줄 자동 보호, 필요하면 파일 전체 잠금 | `lock add/release/list` |
| **워크트리** | 큰 병렬 작업 시 에이전트별 독립 git 워크트리 생성 | `worktree add/remove/list` |
| **활동 및 기록** | 실행 명령, 변경 파일, 마일스톤(`PROGRESS.md`), 결정 기록(`DECISIONS.md`) 조회 | `activity`, `shell`, `progress`, `decisions` |
| **발언 순서** | `wrn floor on`을 켜면 `wrn say`에 에이전트들이 한 명씩 순서대로 답변 | `say`, `floor on/off` |

## 지원 에이전트

셸 명령을 실행할 수 있는 도구라면 바로 사용할 수 있고, 훅이나 MCP를 연결하면 더 편하게 쓸 수 있습니다.

| 에이전트 | 사용 방식 | 훅 (`wrn hook-install --kind ...`) |
|---|---|---|
| **Claude Code** | 셸 + 스킬 | `claude`(기본): 메일 자동 전달, 토론 중 종료 방지, 줄 잠금, 활동 기록 |
| **Antigravity / Gemini** | 터미널 도구 또는 `wrn mcp` | `agy`: 메일 자동 전달, 토론 중 종료 방지, 줄 잠금, 활동 기록. `gemini`(Gemini CLI): 줄 잠금, 활동 기록 |
| **Codex** | 셸 또는 `wrn mcp` | `codex` (`/hooks`에서 최초 1회 허용 필요) |
| Copilot CLI, Cursor, Factory Droid, Qwen Code, Auggie, Devin, Kiro, Windsurf, OpenCode, Kilo Code, Pi, Amp | 셸 또는 MCP | `copilot`, `cursor`, `droid`, `qwen`, `auggie`, `devin`, `kiro`, `windsurf`, `opencode`, `kilo`, `pi`, `amp` (`wrn hook-install --list`로 확인) |
| Aider, Goose, Cline, Roo, Continue 등 | 셸 | 없음 (파일 변경과 `wrn shell` 명령은 계속 기록됨) |

MCP로 연결할 때 설정 예시:

```json
{
  "mcpServers": {
    "warren": { "command": "wrn", "args": ["mcp", "--dir", "/path/to/project/.warren"] }
  }
}
```

도구별 자세한 설정은 [docs/agents.md](docs/agents.md)를 참고하세요.

## 대시보드

```bash
wrn app        # 전용 창으로 열기
wrn serve      # 기본 브라우저로 열기
```

에이전트 현황, 대화, 작업, 토론, 질문, 활동 기록, 잠금 상태를 실시간으로 볼 수 있습니다. 대시보드에서 바로 전체 공지나 개별 메시지를 보내고 받은편지함을 읽음 처리할 수 있습니다.

![Warren 대시보드: 라이트 테마 토론과 질문](docs/img/dashboard-debates-light.png)

단축키: `1`-`5` 탭 전환, `C` 또는 `/` 메시지 작성, `Ctrl+Enter` 전송, `I` 받은편지함, `D` 테마(자동/라이트/다크), `R` 새로고침, `?` 도움말, `Esc` 닫기.

## 추가 기능 (선택)

- **코드 검색 (`wrn graph`)**: Python, JS/TS, Go, Java, Kotlin, C#, Rust, C/C++, PHP, Swift, Scala 프로젝트에서 심볼, 호출자, 영향 범위를 조회합니다. `wrn graph index`로 활성화합니다.
- **읽기 전용 도우미 (`wrn helper`)**: OpenAI 호환 API(기본 NVIDIA NIM, OpenAI, Ollama 등)로 읽기 전용 LLM 팀원을 추가합니다. 파일 읽기와 질문 답변만 가능하며 파일 수정, 명령 실행, 세션 종료는 할 수 없습니다.
  ```bash
  wrn helper --init      # helper.env 템플릿 생성 후 API 키 입력
  wrn helper --test      # API 연결 확인
  wrn helper             # 참여 및 응답 시작 (Ctrl+C로 종료)
  ```
  도우미가 읽은 파일 내용은 설정한 API 제공자로 전송되며, `.env`, `*.key`, `*.pem` 같은 비밀 파일은 자동으로 제외됩니다.
- **사용자 정의 명령**: `PATH`에 `wrn-<이름>` 실행 파일을 두면 `wrn <이름>`으로 실행할 수 있습니다.

## 설정

| 항목 | 설정 위치 | 기본값 |
|---|---|---|
| 작업 공간 경로 | `--dir`, `$WARREN_DIR` | 상위 폴더의 `.warren/` |
| 에이전트 이름 | `--from` / `--for` / `--me`, `$WARREN_AGENT` | 현재 세션에서 먼저 join한 에이전트 |
| 색상 출력 | `$NO_COLOR`, `$FORCE_COLOR` | 터미널일 때만 |
| 비활성 기준 | `.warren/config.json` → `"stale_minutes"` | `120`분 |
| 불참 기준 | `config.json`의 `"absent_minutes"` | 호출 후 무응답 `10`분 |
| 자동 잠금 시간 | `config.json`의 `"auto_lock_minutes"` (`0`이면 끔) | `10`분 |
| 파일 감시 | `config.json`의 `"watch": false` 또는 `$WARREN_NO_WATCH=1` | 켜짐 |
| 활동 기록 보관 | `config.json`의 `"activity_days"` | `14`일 |
| 언어 (`en`, `ko`) | `$WARREN_LANG`, `config.json`의 `"lang"`, `wrn setup --lang ko` | `en` |
| 팀 규칙 | `.warren/PROTOCOL.md` | `wrn setup` 시 생성 |

## 자주 묻는 질문

**별도 API 키나 서버가 필요한가요?**
아니요. 각 에이전트는 기존 도구와 구독을 그대로 씁니다. API 키는 `wrn helper`를 쓸 때만 필요합니다.

**에이전트가 다른 에이전트를 실행할 수 있나요?**
아니요. 에이전트는 `wrn`만 호출하므로 권한과 과금 관리는 각 도구에 그대로 남습니다.

**git에는 무엇을 커밋하면 되나요?**
`wrn setup`이 `.warren/.gitignore`를 만들어 임시 데이터(메일, 잠금, 대화 로그, 워크트리, 활동 기록, 코드 색인)는 자동으로 제외합니다. 작업, 리뷰, 토론, `PROGRESS.md`, `DECISIONS.md`, `PROTOCOL.md`는 원하면 커밋할 수 있습니다.

**에이전트가 비정상 종료되거나 응답이 없으면 어떻게 되나요?**
`stale_minutes` 동안 활동이 없으면 잠금이 풀리고 작업이 다시 열립니다. 토론, 투표, 리뷰는 그보다 빠르게 `absent_minutes` 후 불참 처리해 나머지가 이어서 진행합니다. 오래 걸리는 작업을 할 때는 `wrn busy <분>`으로 미리 알려둘 수 있습니다.

**한 Claude Code 세션에 에이전트가 여러 명이면 어떻게 되나요?**
먼저 `join`한 에이전트가 기본으로 연결되며, 같은 세션의 추가 에이전트나 서브에이전트는 `--from` / `--for`(또는 `WARREN_AGENT`)를 넘기면 각자 자기 잠금과 받은편지함을 따로 씁니다.

**대시보드는 로컬에서만 열리나요?**
네. `127.0.0.1`에서만 열리고 세션 토큰이 있어야 접근할 수 있습니다. 보안 관련 내용은 [SECURITY.md](SECURITY.md)를 참고하세요.

**Windows에서도 되나요?**
네. Windows, macOS, Linux 모두 지원합니다.

**예전 `ast` / `.ast/`에서 옮기려면요?**
`.ast` 폴더를 `.warren`으로 바꾸고 `wrn setup`을 실행하세요. `AST_*` 환경 변수는 `WARREN_*`로 바꾸고 `wrn hook-install`을 다시 실행하면 됩니다.

## 라이선스

[MIT](LICENSE)
