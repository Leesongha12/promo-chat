# 작품 홍보 챗봇 개발 보고서

**[평가용 챗봇 열기](https://promo-chat-production.up.railway.app/)** · [GitHub 저장소](https://github.com/Leesongha12/promo-chat)

## 어떤 작업인가

웹소설·웹툰 작가는 같은 작품을 홍보할 때도 채널마다 다른 원고가 필요하다. 쇼츠에는 첫 몇 초에 관심을 끌 문장과 장면 순서가 필요하고, 인스타그램에는 사진이나 그림에 붙일 캡션이 필요하다. X에는 작품의 매력을 짧게 전달하는 문장이 필요하다. 이 프로젝트는 매번 빈 화면에서 시작하는 시간을 줄이기 위해, 한 편의 작품 소개를 채널별 **홍보 초안**으로 바꾸는 웹 챗봇을 구현한 것이다.

| 채널 | 받아볼 수 있는 초안 |
|---|---|
| 쇼츠 | 첫 3초에 관심을 끄는 문장과 30초 영상의 화면·자막·내레이션 구성 |
| 인스타그램 | 첫 줄로 관심을 끄는 캡션, 독자에게 다음 행동을 제안하는 문장, 관련 해시태그 |
| X | 작품의 핵심을 짧게 소개하는 게시물 한 편 |

### 작가가 사용하는 예시

1. **작품을 소개한다.** 로그인한 뒤 쇼츠를 선택하고 “달빛 도서관을 지키는 사서 이야기야. 결말 없이 30초 홍보 대본을 써줘.”라고 입력한다.
2. **결과를 확인한다.** 같은 화면에 정해진 시간대별로 장면, 자막, 내레이션이 담긴 대본이 나타난다. 예를 들어 첫 장면에 “달빛이 사라지면, 이 도서관도 위험해진다”라는 자막을 제안할 수 있다. [공개 사이트 실제 생성 화면](docs/evidence/public-generation.png)
3. **초안을 다듬는다.** “방금 대본의 첫 3초만 질문형으로 바꿔줘”라고 요청하면 챗봇은 같은 계정의 최근 대화를 참고한다. 채널을 바꾸고 같은 작품의 캡션을 요청하는 것도 가능하다.
4. **나중에 다시 확인한다.** 질문과 답변은 계정별 대화 기록에 남는다. 다시 로그인해 기존 초안을 찾아 수정하거나, 문구를 복사해 게시 전에 직접 검토할 수 있다. 실제 게시 작업은 작가가 각 채널에서 진행한다.

이 프로젝트에서 구현한 범위는 웹 화면, 계정과 로그인, AI 요청 처리, 대화 저장과 조회, 외부 접속이 가능한 배포다. [평가용 챗봇](https://promo-chat-production.up.railway.app/)에서는 개발 도구를 설치하지 않고 이 흐름을 체험할 수 있다.

### 새 기능 · 작품 등록과 홍보 리포트

1. **작품 등록** — 로그인한 뒤 **내 작품 · 작품 등록**에서 제목과 시놉시스를 저장한다. 등록한 작품은 같은 계정으로 다시 로그인하면 목록에서 볼 수 있다.
2. **시놉시스 준비** — 등록한 작품의 시놉시스를 리포트 입력칸에 넣거나, 직접 입력하거나, 파일에서 불러온다. 분석 전에 입력칸에서 내용을 확인하고 수정할 수 있다.
3. **리포트 생성** — **리포트 만들기**를 누르면 홍보 플랫폼 추천과 추천 근거, 캐릭터의 매력, 홍보에 쓸 장면과 끊을 지점, 스포일러 경계가 **내 대화 기록**에 저장된다.

지원 파일은 한글 HWP 5.0·HWPX, 워드 DOCX, UTF-8 TXT·MD다. 파일은 최대 25MB이며 본문 앞부분을 최대 12,000자까지 불러온다. 암호가 걸린 문서와 구형 워드 DOC는 지원하지 않는다. 실제 분석에는 로컬 서버의 `AI_MODE=openai` 설정이 필요하다. 데모 모드에서는 리포트 형식 예시를 표시한다.

작품 등록은 로그인한 계정의 `GET /api/me/works`와 `POST /api/me/works`에서 조회하고 저장한다. 등록 단계에서는 AI를 호출하지 않는다. [작품 등록 코드](promo/routes/works.py) · [로컬 실제 리포트 생성 화면](docs/evidence/work-report-live.jpg)

리포트는 로그인 상태에서 `POST /api/chat`의 `channel=report`로 요청한다. 한글·워드 파일은 인증된 `POST /api/synopsis/extract?format=hwp|hwpx|docx`로 보내 서버 메모리에서 본문을 추출한다. 이 단계에서는 파일을 보관하거나 AI를 호출하지 않는다. 리포트 생성 버튼을 누르면 확인한 텍스트만 AI에 전송하고 질문·결과를 계정별 대화 기록에 저장한다. [문서 추출 코드](promo/documents.py) 리포트는 해당 요청의 시놉시스만 분석하고, 일반 초안 요청에서는 최근 홍보 대화만 문맥으로 사용한다. [입력 검사](promo/schemas.py) · [리포트 지침](promo/ai.py)

## 1. 서비스 구현과 동작 검증

### FastAPI 중심 서비스 아키텍처

```mermaid
flowchart LR
    subgraph CLIENT["브라우저"]
        UI["작가 홍보 작업실<br/>HTML · CSS · JavaScript"]
    end

    subgraph RAILWAY["Railway · production"]
        subgraph APP["웹 서비스 · Uvicorn + FastAPI"]
            API["API 라우터<br/>인증 · 작품 · 채팅 · 문서 추출"]
            DOC["문서 파서<br/>HWP · HWPX · DOCX"]
        end
        subgraph VOL["영속 볼륨 · /app/data"]
            DB[("SQLite · promo.sqlite3<br/>사용자 · 세션 · 작품 · 대화")]
            FILE["파일 로그<br/>logs/runtime.log"]
        end
        PLATFORM["Railway 배포 로그"]
    end

    subgraph EXTERNAL["외부 AI 서비스"]
        AI["OpenAI API<br/>Chat Completions"]
    end

    UI -->|"HTTPS · 세션 쿠키, 질문 또는 파일"| API
    API -->|"결과 JSON 또는 오류 응답"| UI
    API -->|"파일 바이트"| DOC
    DOC -->|"추출 본문"| API
    API <-->|"계정별 조회 · 저장"| DB
    API -.->|"서버 인증 · 프롬프트와 텍스트"| AI
    AI -.->|"생성 결과"| API
    API -->|"운영 이벤트"| FILE
    API -->|"콘솔 출력"| PLATFORM

    classDef client fill:#eaf2ff,stroke:#3564aa,color:#14294b
    classDef application fill:#e7f6f4,stroke:#237666,color:#143b34
    classDef storage fill:#fff3dc,stroke:#a96718,color:#4c300d
    classDef external fill:#f2eaff,stroke:#7555a3,color:#38215c
    class UI client
    class API,DOC application
    class DB,FILE,PLATFORM storage
    class AI external
```

실선은 서비스의 데이터 흐름과 로그 기록, 점선은 FastAPI와 OpenAI 사이의 생성 요청·응답을 나타낸다. 문서 추출은 입력칸에 본문을 채우는 단계이며, 생성 버튼을 누르면 확인한 텍스트를 OpenAI에 전달한다.

| 구성 요소 | 이 서비스에서 하는 일 |
|---|---|
| 웹 화면 | 채널과 작품 소개를 입력받고 생성된 대본과 지난 대화를 보여준다. |
| FastAPI 서버 | 로그인한 사람인지 확인하고, 기록을 읽고, AI에 초안을 요청할지 결정한다. FastAPI는 이 서버의 요청과 응답을 처리하는 Python 도구다. |
| OpenAI API | 서버가 보낸 작품 소개와 이전 대화를 바탕으로 문안을 생성한다. API는 두 프로그램이 정해진 형식으로 요청과 답변을 주고받는 통로다. |
| 영속 볼륨 | SQLite는 계정, 세션, 작품, 대화를 저장한다. 별도 로그 파일에는 요청·AI 호출·저장 결과를 기록한다. 두 파일은 같은 볼륨에서 관리한다. |
| Railway 배포 로그 | 앱의 콘솔 출력을 수집한다. 서버가 멈춰 SSH 접속이 어려울 때 배포 상태와 오류를 확인한다. |

**초안 만들기**를 누르면 웹 화면이 서버에 요청을 보낸다. 서버는 로그인 상태를 확인하고 그 사용자의 최근 기록을 읽은 뒤 OpenAI에 초안을 요청한다. 답변이 돌아오면 질문·답변·생성 시각을 SQLite에 저장하고, 웹 화면에 결과를 표시한다. API 키는 서버가 OpenAI에 요청할 때만 사용한다. [서버 진입점](app.py#L23) · [컨테이너 구성](Dockerfile)

### 코드 계층과 파일 구조

```text
app.py                         서버 시작, DB 초기화, HTTP 클라이언트 준비, 라우터 등록
static/
├── index.html                 작업실 메뉴, 로그인·작품·채팅 폼
├── app.js                     페이지 표시, 폼 제출, API 호출, 결과 렌더링
└── style.css                  화면 스타일
promo/
├── routes/
│   ├── pages.py               홈·작품·채팅·기록 화면의 URL
│   ├── auth.py                가입·로그인·로그아웃·계정 확인
│   ├── chat.py                AI 생성 요청과 대화 기록 조회
│   ├── works.py               작품 등록과 목록 조회
│   └── synopsis.py            시놉시스 문서 업로드와 본문 추출 요청
├── schemas.py                 Pydantic 입력 검증
├── authentication.py          세션 확인, CurrentUser 의존성, 해시 계산
├── ai.py                      프롬프트 구성과 OpenAI API 호출
├── documents.py               HWP·HWPX·DOCX 파일에서 본문 추출
├── database.py                SQLite 연결, 테이블 초기화, 조회·저장 SQL
├── operational_logging.py      운영 이벤트의 회전 파일 로그 설정
└── config.py                  프로젝트 루트와 환경 변수 로딩
tests/test_chat.py             인증·생성·조회·오류 복구 통합 테스트
scripts/check_logs.sql         저장된 사용자별 대화 확인 SQL
```

브라우저 이벤트는 `static/app.js`에서 API를 호출한다. `promo/routes/`가 HTTP 요청을 받아 처리 순서를 정하고, 입력 검증과 인증은 `schemas.py`와 `authentication.py`에 맡긴다. OpenAI 호출, 문서 파싱, SQLite 작업은 각각 `ai.py`, `documents.py`, `database.py`에서 처리한다. 서버 시작과 운영 로그 설정은 `app.py`와 `operational_logging.py`에서 추적할 수 있다.

### 기능별 함수 추적표

| 화면 또는 API | 호출 순서와 코드 위치 |
|---|---|
| 서버 시작 | [`app.lifespan()`](app.py#L16) → [`operational_logging.persistent_logging()`](promo/operational_logging.py#L10) → [`database.initialize()`](promo/database.py#L18) → HTTP 클라이언트를 `app.state.ai`에 보관 |
| 작업실 페이지 열기 | [`pages.workspace_page()`](promo/routes/pages.py#L13) → [`static/index.html`](static/index.html) → [`showPage()`](static/app.js#L19)로 URL에 맞는 영역 표시 → [`refresh()`](static/app.js#L169)로 로그인 상태와 목록 확인 |
| 회원가입과 로그인 | [인증 폼 제출](static/app.js#L229) → [`auth.register()`](promo/routes/auth.py#L23) / [`auth.login()`](promo/routes/auth.py#L34) → [`password_hash()`](promo/authentication.py#L11) → [`database.create_user()`](promo/database.py#L63) 또는 [`database.create_session()`](promo/database.py#L80) |
| 보호된 API의 공통 인증 | [`CurrentUser = Annotated[Row, Depends(user_for)]`](promo/authentication.py#L31) → [`user_for()`](promo/authentication.py#L21)가 쿠키 토큰을 해시 → [`database.find_session_user()`](promo/database.py#L90)가 세션 소유자와 만료 시각 확인 |
| 작품 등록과 조회 | [작품 폼 제출](static/app.js#L242) → [`works.register_work()`](promo/routes/works.py#L16) → [`database.create_work()`](promo/database.py#L54). 조회는 [`works.works()`](promo/routes/works.py#L11) → [`database.list_works()`](promo/database.py#L45) → [`showWorks()`](static/app.js#L32) |
| 문서에서 시놉시스 추출 | [`loadSynopsis()`](static/app.js#L83) → [`readSynopsis()`](static/app.js#L55). TXT·MD는 브라우저에서 처리하며, HWP·HWPX·DOCX는 [`synopsis.synopsis_text()`](promo/routes/synopsis.py#L13) → [`documents.extract_text()`](promo/documents.py#L135) → 입력칸에 본문 표시 |
| 리포트·홍보 초안 생성 | [채팅 폼 제출](static/app.js#L294) → [`ChatInput`](promo/schemas.py#L12) 및 `CurrentUser` → [`chat.chat()`](promo/routes/chat.py#L45) → [`generate_with_logging()`](promo/routes/chat.py#L19) → [`ai.generate()`](promo/ai.py#L50)·[`build_messages()`](promo/ai.py#L30) → [`database.save_chat()`](promo/database.py#L119) → [`showTurn()`](static/app.js#L148) |
| 대화 기록 다시 열기 | [`refresh()`](static/app.js#L169) → `GET /api/me/chats` → [`chat.chats()`](promo/routes/chat.py#L73) → [`database.history()`](promo/database.py#L107) → [`showTurn()`](static/app.js#L148) |

브라우저 개발자도구에서 추적할 때는 **Network에 표시된 요청 경로 → `routes/`의 데코레이터 → 핸들러 → 호출 함수** 순서로 찾는다. 예를 들어 `POST /api/chat`은 `promo/routes/chat.py`의 `@router.post("/api/chat")`에서 시작한다. 운영 로그에서는 같은 `request_id`로 요청 수신, AI 호출, DB 저장 이벤트를 연결할 수 있다.

### 기능별 구현 과정과 설계 이유

| 평가 항목 | 구현 과정과 주요 코드 | 이유 및 확인 방법 |
|---|---|---|
| 회원가입 | 입력을 검사하고 비밀번호를 계정별 salt와 scrypt로 해시한다. 중복 아이디는 409를 반환한다. [`Credentials`](promo/schemas.py#L6) · [`register()`](promo/routes/auth.py#L22) | 비밀번호 원문을 DB에 남기지 않는다. 평가 화면에서 새 테스트 계정을 가입하면 확인할 수 있다. |
| 로그인과 접근 제어 | 로그인 성공 시 세션 쿠키를 발급하고 DB에는 토큰의 해시를 저장한다. `user_for()`가 유효 기간을 검사한다. [`login()`](promo/routes/auth.py#L33) · [`user_for()`](promo/authentication.py#L19) | 계정별 초안과 기록을 보호한다. 비로그인 상태의 채팅·기록 조회는 401을 반환하고, 로그아웃 시 세션을 삭제한다. |
| 웹 UI와 응답 출력 | 채널과 질문을 입력받아 `POST /api/chat`을 호출하고 같은 화면의 대화 기록에 결과를 표시한다. [입력 화면](static/index.html) · [`showTurn()`](static/app.js#L22) · [제출 처리](static/app.js#L76) | 생성과 후속 수정을 한 화면에서 이어갈 수 있다. 평가 화면에서 쇼츠를 선택하고 질문을 보내 확인한다. |
| 서버 AI 호출과 문맥 유지 | 최근 질문·답변 최대 3쌍과 이번 요청을 묶어 서버에서 OpenAI Chat Completions를 호출한다. [`generate()`](promo/ai.py#L26) | 작품 설명을 다시 쓰지 않고 수정할 수 있다. 첫 답변 후 “방금 대본의 첫 3초만 질문형으로 바꿔줘”를 요청한다. |
| 대화 저장 및 사용자별 조회 | 성공한 질문과 응답을 사용자 ID, UTC 생성 시각, 채널과 함께 저장한다. `history()`는 인증된 사용자의 행만 조회한다. [저장 처리](promo/routes/chat.py#L52) · [`history()`](promo/database.py#L84) | 초안을 다시 열어 수정하고, 요청별 결과를 추적할 수 있다. 새로고침한 뒤 기록을 확인하고 다른 계정에서 원래 기록이 보이지 않는지 비교한다. |
| 실패·지연 처리 | HTTP 타임아웃을 설정한다. 시간 초과는 504 `AI_TIMEOUT`, 기타 AI 호출 실패는 502 `AI_ERROR`, DB 저장 실패는 503 `DB_ERROR`로 안내한다. [HTTP 클라이언트](app.py#L17) · [오류 처리](promo/routes/chat.py#L20) | 개별 요청의 실패가 서버 전체 종료로 이어지지 않게 한다. 모의 테스트에서 실패 뒤 다음 요청의 성공을 검사한다. |
| 입력 검증 | `ChatInput`이 채널을 제한하고, 질문의 앞뒤 공백을 제거한 뒤 1~3,000자 범위인지 검사한다. [`ChatInput`](promo/schemas.py#L12) | 빈 입력과 과도한 입력이 AI 호출로 이어지지 않는다. 공백만 보내면 422를 반환한다. |

### API 명세

Swagger UI(`/docs`)는 API를 **인증**, **작품**, **채팅**, **문서 추출**로 묶는다. 대화 생성과 기록 조회는 모두 채팅 그룹에 있다. 화면은 홈(`/`), 내 작품(`/works`), 리포트·초안(`/chat`), 대화 기록(`/history`)으로 직접 열 수 있다.

요청 본문과 응답은 JSON을 사용한다. 인증이 필요한 경로는 로그인 과정에서 발급된 `session` 쿠키를 사용한다.

| 메서드와 경로 | 요청 예시 | 성공 응답 예시 |
|---|---|---|
| `POST /api/register` | `{"username":"writer01","password":"local-example"}` | 201 `{"ok":true}` |
| `POST /api/login` | `{"username":"writer01","password":"local-example"}` | 200 `{"ok":true}` 및 세션 쿠키 |
| `POST /api/logout` | 세션 쿠키 | 200 `{"ok":true}` 및 세션 쿠키 만료 |
| `GET /api/me` | 세션 쿠키 | 200 `{"username":"writer01","mode":"openai"}` |
| `POST /api/chat` | 세션 쿠키, `{"channel":"shorts","question":"결말 없이 소개해 주세요."}` | 200 `{"id":1,"created_at":"2026-12-08T00:00:00Z","channel":"shorts","question":"결말 없이 소개해 주세요.","answer":"홍보 초안"}` |
| `GET /api/me/chats` | 세션 쿠키 | 200 대화 객체 배열. 기록이 없으면 `[]` |
| `POST /api/me/works` | 세션 쿠키, `{"title":"달빛 도서관","synopsis":"사서가 사라진 책을 찾는다."}` | 201 `{"id":1,"title":"달빛 도서관","synopsis":"사서가 사라진 책을 찾는다."}` |
| `GET /api/me/works` | 세션 쿠키 | 200 등록 작품 배열. 등록한 작품이 없으면 `[]` |

### DB 구조와 확인 방법

| 테이블 | 주요 필드 | 역할 |
|---|---|---|
| `users` | `id`, `username`, `salt`, `password_hash` | 계정 식별과 비밀번호 검증 |
| `sessions` | `token_hash`, `user_id`, `expires_at` | 세션 소유자와 만료 시각 관리 |
| `chats` | `id`, `user_id`, `created_at`, `channel`, `question`, `answer` | 사용자별 생성 시각, 요청과 답변 추적 |
| `works` | `id`, `user_id`, `title`, `synopsis` | 계정별 작품과 시놉시스 보관 |

`sessions.user_id`, `chats.user_id`, `works.user_id`는 `users.id`를 참조한다. 대화와 작품 목록은 각 테이블의 `(user_id, id)` 인덱스를 사용한다. [SQLite 초기화](promo/database.py#L18)

1. **공개 서비스 확인** — 로그인한 브라우저에서 [내 대화 기록 API](https://promo-chat-production.up.railway.app/api/me/chats)를 열고 `created_at`, `question`, `answer`를 확인한다. 현재 계정의 최근 50건만 반환한다.
2. **로컬 DB 확인** — 기본 경로는 `data/promo.sqlite3`이다. [조회 SQL](scripts/check_logs.sql)의 `writer01`을 테스트 계정으로 바꾸고, SQLite CLI에서 `sqlite3 data/promo.sqlite3 ".read scripts/check_logs.sql"`을 실행한다.
3. **배포 DB 위치** — Railway의 `/app/data` 영구 볼륨에 `promo.sqlite3`를 저장한다.

## 2. 코드 구조와 형상관리

| 평가 항목 | 구현 구조와 코드 | 설계 이유 |
|---|---|---|
| 프로젝트 역할 구분 | 위 파일별 역할 표처럼 서버 시작, 라우팅, 스키마, 인증, AI 호출, SQLite 접근을 모듈로 구분했다. | 화면에서 요청을 받는 코드와 데이터 처리 코드의 위치를 빠르게 찾을 수 있다. |
| 라우트 구분 | API를 인증, 작품, 채팅, 문서 추출로 묶었다. [인증 라우트](promo/routes/auth.py) · [채팅 생성과 기록 조회](promo/routes/chat.py) | 각 그룹별로 Swagger에서 요청을 찾아 검증할 수 있다. |
| 요청·응답 형식 | 입력은 `Credentials`와 `ChatInput`으로 검사한다. 생성 응답과 기록 조회의 각 항목은 같은 대화 필드를 사용한다. [입력 스키마](promo/schemas.py#L6) · [생성 응답](promo/routes/chat.py#L59) | 클라이언트가 신규 답변과 불러온 기록을 같은 방식으로 표시한다. 응답은 별도의 Pydantic 모델 없이 일관된 JSON 필드로 관리한다. |
| 인증 로직 재사용 | 계정 확인, 채팅 생성·조회, 작품 등록·조회는 `CurrentUser`를 통해 FastAPI의 `Depends(user_for)`로 인증된 사용자를 받는다. 문서 추출은 같은 의존성을 실행해 접근을 확인한다. [인증 검사](promo/authentication.py) | 보호 경로마다 동일한 세션 검사를 적용한다. |
| DB 접근 구분 | [`promo/database.py`](promo/database.py)에 SQLite 연결, 초기화와 계정·세션·대화의 조회 및 저장을 모았다. | 라우터는 SQL을 직접 실행하는 대신 DB 함수를 호출한다. 테이블과 쿼리를 한 위치에서 확인할 수 있다. |
| 민감정보 관리 | 키는 서버 환경 변수로 읽는다. [`.env.example`](.env.example)에는 빈 키를 제공하고 [`.gitignore`](.gitignore)로 실제 `.env`와 DB 디렉터리를 제외한다. | 브라우저에는 생성 결과만 전달하고 키는 서버에 보관한다. 배포 시 Railway 변수로 주입한다. |
| 브랜치와 PR | `main`을 기본 브랜치로 두고 설정, 구현, 배포 검증, 제출 문서 작업을 각 브랜치에서 진행했다. [설정 #1](https://github.com/Leesongha12/promo-chat/pull/1) · [구현 #2](https://github.com/Leesongha12/promo-chat/pull/2) · [배포 #3](https://github.com/Leesongha12/promo-chat/pull/3) · [문서 #4](https://github.com/Leesongha12/promo-chat/pull/4) | 변경 단위와 검증 결과를 PR에서 확인할 수 있다. 설정과 초기 기능 PR에 병합 커밋을 제외한 변경 커밋 10개가 기록되어 있다. |

## 3. 설계 근거와 운영 추적

| 평가 항목 | 구현 선택과 의미 | 근거 |
|---|---|---|
| REST 관점의 경로와 메서드 | 가입·로그인·로그아웃·생성에는 상태를 바꾸는 `POST`를 사용하고, 계정·기록 읽기에는 `GET`을 사용한다. | 위 API 명세 · [라우트 구현](app.py#L26) |
| 인증·인가가 필요한 이유 | 초안과 기록은 계정에 속한다. 생성 전에 세션을 검사하고, 기록 조회에는 인증된 사용자 ID를 사용한다. | [접근 제어 검증](tests/test_chat.py#L26) · [계정 격리 검증](tests/test_chat.py#L35) |
| 서버 호출과 키 보호 | 브라우저는 FastAPI에 요청하고 FastAPI만 OpenAI에 키를 보낸다. | [웹 요청](static/app.js#L76) · [AI 호출](promo/ai.py#L26) |
| 실패 정책 | 타임아웃과 HTTP 오류를 구분해 응답하고 실패한 초안은 저장하지 않는다. 운영 로그에는 오류 유형이나 외부 상태 코드가 남는다. | [오류 정책 검증](tests/test_chat.py#L48) · [오류 처리](promo/routes/chat.py#L20) |
| 대화 기록의 활용 | 이전 초안의 후속 수정과 사용자별 결과 확인에 기록을 사용한다. 개발 중에는 저장 시각과 대화 ID로 요청 결과를 대조했다. | [기록 조회 API](promo/routes/chat.py) · [조회 SQL](scripts/check_logs.sql) |
| 운영 로그 | 같은 `request_id`에 `request_received`, `ai_call_start`, `ai_call_success` 또는 `ai_call_failure`, `db_save_success` 또는 `db_save_failure`를 연결한다. 질문·응답 본문과 키는 운영 로그에 기록하지 않는다. | [구조화된 추적 로그](promo/routes/chat.py#L42) · [성공 로그 증빙](docs/evidence/server-log.png) |
| 역할과 Git 이력 | 1인 프로젝트로 주제와 요구사항을 정했고, API 키를 발급·설정했다. 실제 생성, 문맥 유지, 기록 조회, 로그아웃을 로컬에서 검증하고 캡처했다. Codex의 구현 정리, 테스트, 배포 설정, README와 PR 작업 지원을 활용했다. | [구현 PR #2](https://github.com/Leesongha12/promo-chat/pull/2) · [배포 검증 PR #3](https://github.com/Leesongha12/promo-chat/pull/3) · 아래 증빙 |

## 실행 및 배포

저장소를 복제하고 Python 3.12 환경에서 실행한다. 기본 모드에서는 키 없이 화면과 대화 저장을 확인할 수 있다.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
.\.venv\Scripts\python.exe -m uvicorn app:app --reload
```

로컬 주소는 [http://127.0.0.1:8000](http://127.0.0.1:8000)이다. 실제 생성은 `.env`에 `AI_MODE=openai`와 OpenAI 키를 설정한 뒤 서버를 재시작한다.

| 환경 변수 | 용도 |
|---|---|
| `AI_MODE` | `demo` 또는 `openai` |
| `AI_API_KEY` | 서버에서 사용할 비밀 키 |
| `AI_MODEL` | 모델 ID. 기본값 `gpt-5.4-mini` |
| `AI_CHAT_URL` | Chat Completions 전체 주소 |
| `AI_TIMEOUT` | HTTP 타임아웃 초. 기본값 25 |
| `DB_PATH` | SQLite 경로 |
| `COOKIE_SECURE` | 로컬 HTTP는 `false`, 공개 HTTPS는 `true` |

배포는 [Dockerfile](Dockerfile)을 사용하며 서버는 `0.0.0.0`과 플랫폼의 `PORT`에 바인딩한다. Railway에서 `DB_PATH=/app/data/promo.sqlite3`, `COOKIE_SECURE=true`, `AI_MODE=openai`를 설정하고 API 키를 서비스 변수에 넣었다. 공개 HTTPS에서 가입, 로그인, OpenAI 생성, 기록 조회, 로그아웃을 검증했다.

### Railway CLI 연결과 SSH 접속

Windows PowerShell에서 공식 Railway CLI를 설치하고 로그인했다. 기존 Railway 프로젝트 `distinguished-hope`의 `production` 환경에 있는 `promo-chat` 서비스를 이 저장소에 연결한 뒤, `railway.cmd status`로 서비스가 `Online`이고 `promo-chat-volume`이 `/app/data`에 마운트되어 있는지 확인했다. [Railway CLI 안내](https://docs.railway.com/cli) · [프로젝트 연결 문서](https://docs.railway.com/cli/link)

```powershell
npm.cmd install -g @railway/cli
railway.cmd login
railway.cmd link --project distinguished-hope --environment production --service promo-chat
railway.cmd status
```

브라우저에서 CLI 로그인 요청을 승인한다. SSH 키를 처음 준비하는 경우 PowerShell에서 아래 첫 세 줄을 실행한다. 이 프로젝트의 운영 점검에서는 Windows에 만든 전용 공개키를 Railway 계정에 등록했고, 개인키는 로컬 `.ssh` 폴더에 보관했다. 새 키를 만들기 전에 같은 경로에 기존 키가 있는지 확인한다. 이미 등록한 키는 경로를 지정해 그대로 접속에 사용한다. [Railway SSH 안내](https://docs.railway.com/cli/ssh)

```powershell
$railwayKey = Join-Path $env:USERPROFILE '.ssh/id_ed25519_railway'
ssh-keygen.exe -t ed25519 -f $railwayKey
railway.cmd ssh keys add --key ($railwayKey + '.pub') --name 'promo-chat Windows'
railway.cmd ssh -i $railwayKey
```

SSH 첫 연결에서 OpenSSH가 서버 호스트 키의 신뢰 여부를 물을 수 있다. 컨테이너에 접속하면 아래의 Linux 명령을 실행할 수 있고, `exit`로 PowerShell에 돌아온다. CLI 로그인과 서비스 연결만으로도 PowerShell에서 `railway.cmd logs`로 배포 로그를 볼 수 있다. [Railway 로그 CLI 안내](https://docs.railway.com/cli/logs)

### 운영 로그와 DB 영속성

Railway의 영속 볼륨 `promo-chat-volume`을 `/app/data`에 마운트했다. 기존 SQLite 위치를 유지하고, 운영 로그 파일은 같은 볼륨의 `logs` 하위 폴더에 기록한다. DB가 잠기거나 저장에 실패해도 볼륨에 쓰기가 가능하면 운영 로그에 해당 실패를 남길 수 있다. 두 경로는 볼륨 용량과 마운트 상태를 공유하므로, 볼륨 장애가 나면 Railway에서 수집한 콘솔 로그를 먼저 확인한다. [볼륨 사용 안내](https://docs.railway.com/volumes) · [파일 로그 설정](promo/operational_logging.py)

```text
/app/data/
├── promo.sqlite3          # 사용자, 작품, 대화 등 서비스 데이터
└── logs/
    ├── runtime.log        # 현재 운영 로그
    └── runtime.log.1      # 회전된 로그 파일 예시
```

서버는 DB를 초기화하기 전에 로그 폴더를 만들고 콘솔과 파일 양쪽에 운영 이벤트를 기록한다. 로컬의 기본 로그 경로는 `data/logs/runtime.log`다. 로그 시각은 UTC이며, 2 MiB 단위로 회전해 이전 파일을 최대 3개 유지한다. DB 저장 성공·실패 이벤트는 `request_id`로 해당 요청의 AI 호출과 연결하고, 저장 성공 시 `chat_id`를 SQLite 대화 ID와 대조할 수 있다. [서버 시작 코드](app.py) · [채팅 이벤트 코드](promo/routes/chat.py)

서버 수명 주기에는 `service_starting`, `service_ready`, 정상 종료의 `service_stopped`, 수명 주기 실패의 `service_lifespan_failure`를 기록한다. 강제 종료 시 종료 이벤트가 없을 수 있으므로 마지막 이벤트와 다음 시작 이벤트를 대조한다. 컨테이너가 내려가 SSH가 불가능하면 Railway의 배포 로그를 먼저 확인하고, 서비스가 다시 기동한 후 같은 볼륨의 파일을 확인한다.

SSH로 접속한 Railway 컨테이너에서 볼륨 마운트와 최근 운영 로그를 확인하려면 아래 명령을 실행한다.

```sh
df -P /app/data/promo.sqlite3
tail -n 100 /app/data/logs/runtime.log
```

SQLite 파일은 읽기 전용으로 열어 무결성과 저장 건수를 확인할 수 있다.

```sh
python -c 'import sqlite3; db = sqlite3.connect("file:/app/data/promo.sqlite3?mode=ro", uri=True); print(db.execute("PRAGMA quick_check").fetchone()[0]); print("chats", db.execute("SELECT COUNT(*) FROM chats").fetchone()[0])'
```

#### 영속성 검증 결과

| 범위 | 검증 방법 | 확인 결과 |
|---|---|---|
| 로컬 프로세스 강제 종료 | 임시 SQLite에 대화 1건을 저장하고 첫 프로세스를 강제 종료한 뒤, 같은 경로로 두 번째 프로세스를 실행했다. | 저장된 대화 1건을 다시 조회했다. 로그 파일에 첫 프로세스의 요청·AI·DB 이벤트와 두 번째 프로세스의 시작 이벤트가 남았다. |
| Railway 재배포 | 2026-12-09 운영 로그 변경을 `main`에 병합해 배포한 후 CLI로 컨테이너에 다시 접속했다. | 기존 `/app/data/promo.sqlite3`에서 대화 4건이 유지됐고 `PRAGMA quick_check`가 `ok`를 반환했다. 새 로그 파일에는 `service_starting`과 `service_ready`가 기록됐고, 공개 작업실은 HTTP 200을 반환했다. |

운영 DB 검증은 읽기 전용 연결에서 수행했으며, 결과는 무결성 상태와 저장 건수로 확인했다. [영속 로그 배포 PR #14](https://github.com/Leesongha12/promo-chat/pull/14) · [공개 작업실](https://promo-chat-production.up.railway.app/)

### SQLite 선택과 운영상 한계

이 서비스는 FastAPI 인스턴스 하나가 같은 환경의 SQLite 파일을 읽고 쓴다. 회원·세션·작품·대화 데이터를 SQL과 트랜잭션으로 관리할 수 있고, 별도의 DB 서버 운영 없이 영속 볼륨에 저장할 수 있어 초기 배포와 재현이 간단하다. 현재 채팅은 OpenAI 호출을 마친 뒤 결과를 짧은 DB 트랜잭션으로 저장한다. [SQLite 사용 사례](https://www.sqlite.org/whentouse.html) · [채팅 저장 코드](promo/routes/chat.py)

SQLite는 DB 파일 하나에 동시에 한 쓰기 작업만 허용한다. 가입, 로그인 세션 갱신, 작품 등록, 채팅 저장이 몰리면 쓰기 대기와 잠금 오류가 생길 수 있다. 또한 DB와 파일 로그가 볼륨의 용량과 장애 범위를 공유한다. Railway의 볼륨 연결 서비스는 복제본을 사용할 수 없으므로, 여러 앱 인스턴스가 필요하거나 쓰기 잠금이 반복되면 PostgreSQL 같은 별도 DB 서비스로 이전을 검토한다. [SQLite 동시성 제약](https://www.sqlite.org/whentouse.html#high_concurrency) · [Railway 볼륨 제약](https://docs.railway.com/volumes/reference#caveats)

### 서버 부하 관측과 대응

먼저 Railway에서 CPU·메모리·디스크 지표를 보고, 같은 시간대의 요청량과 오류 로그를 대조한다. `request_id`로 요청 수신부터 AI 호출과 DB 저장까지 연결한다. `ai_call_success`의 `latency_ms`는 AI 호출 구간의 측정값이며 전체 HTTP 응답 시간과는 범위가 다르다. [Railway 리소스 지표](https://docs.railway.com/observability/metrics) · [운영 이벤트 코드](promo/routes/chat.py)

| 관측 상황 | 현재 적용된 처리 | 운영 대응 방안 |
|---|---|---|
| AI 응답 지연, `AI_TIMEOUT` 증가 | HTTP 클라이언트 타임아웃 기본값은 25초이며, 시간 초과 시 504를 반환한다. 실패한 생성은 저장하지 않는다. | AI 호출 시간과 외부 응답 상태를 확인한다. 요청이 몰려 생기는 문제라면 계정별 요청 제한과 동시 생성 제한을 검토한다. |
| DB 쓰기 경합, `db_read_error`·`db_save_failure` 증가 | SQLite 잠금 대기 기본값은 5초다. 채팅 처리 중 DB 읽기·저장 오류는 503으로 응답한다. 대화 조회는 사용자별 인덱스를 사용하고 화면에는 최근 50건을 반환한다. | 디스크 여유와 잠금 오류를 구분하고, 쿼리 실행 계획과 트랜잭션 길이를 확인한다. 짧은 트랜잭션과 인덱스로도 쓰기 경합이 반복되면 별도 DB를 검토한다. |
| CPU·메모리 상승, 파일 처리 지연 | 업로드는 최대 25 MB로 제한하고, 문서 본문 추출은 스레드풀에서 처리한다. | 문서 업로드 시점과 CPU·메모리 변화를 대조한다. 문서 추출이 병목이면 동시 업로드 제한이나 별도 처리 작업을 검토한다. |
| 볼륨 사용량 증가, 파일 로그 쓰기 장애 | 파일 로그는 2 MiB 기준으로 회전하고 이전 파일을 최대 3개 유지한다. 운영 이벤트는 콘솔에도 출력한다. | 볼륨 사용량과 증가 추세를 확인한다. DB는 백업하고, 보관 기준에 따라 오래된 운영 로그를 정리한다. 장기 보관이 필요하면 별도 로그 저장소를 검토한다. |

요청 제한, 별도 처리 작업, PostgreSQL 이전은 운영 대응 방안이다. 적정 동시 요청 수나 처리량 목표는 임시 환경에서 부하 테스트를 수행한 뒤 정한다.

## 평가자 재현 절차

공개 서비스는 별도 설치 없이 브라우저에서 확인할 수 있다. 아래 예시는 검증용 가상 작품을 사용한다.

| 순서 | 평가자 동작 | 확인할 결과 |
|---|---|---|
| 1. 비로그인 접근 | [평가용 서비스](https://promo-chat-production.up.railway.app/)를 시크릿 창에서 연다. [기록 API](https://promo-chat-production.up.railway.app/api/me/chats)도 같은 창에서 연다. | 서비스에는 가입·로그인 화면이 표시된다. 기록 API는 401과 로그인 안내를 반환한다. |
| 2. 가입과 로그인 | 영문·숫자 등으로 된 3~40자 테스트 아이디와 8~128자 테스트 비밀번호로 가입한 뒤 같은 계정으로 로그인한다. | 가입 API는 201, 로그인 API는 200을 반환한다. 채널 선택과 초안 입력이 표시된다. |
| 3. 실제 AI 응답 | 쇼츠 채널에서 “달빛 도서관을 지키는 사서 이야기야. 결말 없이 30초 홍보 초안을 만들어줘.”라고 보낸다. | 같은 화면에 대본이 표시된다. 채널별 결과는 동일한 작품으로 인스타그램과 X를 선택해도 확인할 수 있다. |
| 4. 문맥 유지 | 작품 설명을 다시 적지 않고 “방금 대본의 첫 3초만 질문형으로 바꿔줘.”라고 요청한다. | 앞선 작품과 대본을 반영한 수정 결과가 표시된다. 표현은 호출마다 달라질 수 있다. |
| 5. 저장과 조회 | 화면을 새로고침하고, 로그인 상태에서 [기록 API](https://promo-chat-production.up.railway.app/api/me/chats)를 연다. | 최초 요청과 후속 요청이 남아 있다. 각 항목의 `id`, `created_at`, `channel`, `question`, `answer`를 확인할 수 있다. |
| 6. 사용자별 격리 | 로그아웃 후 다른 테스트 계정으로 가입하고 로그인한다. 기록 API를 다시 연다. | 새 계정에는 이전 계정의 기록이 표시되지 않는다. 생성 이력이 없는 계정은 빈 배열을 받는다. |

외부 HTTPS에서 가입, 로그인, 실제 OpenAI 생성, 기록 조회, 로그아웃을 검증했다. 후속 요청의 문맥 유지 캡처는 아래 로컬 증빙에서 확인할 수 있다.

### 인증과 요청 처리 순서

가입 시 비밀번호 원문 대신 scrypt 해시를 저장한다. 로그인 시 24시간 세션 쿠키를 발급하고, 서버에는 세션 토큰의 해시와 만료 시각을 저장한다. 배포에서는 `HttpOnly`, `SameSite=Strict`, `Secure`를 적용한다. 로그아웃은 서버의 세션을 삭제하고 브라우저 쿠키를 만료시킨다. [가입·로그인·로그아웃](promo/routes/auth.py#L22)

채팅 요청은 **입력 검사 → 로그인 확인 → 해당 사용자 최근 대화 조회 → 모델 호출 → SQLite 저장 → 브라우저 응답** 순서로 처리한다. 성공 답변의 DB 트랜잭션이 끝나면 생성 시각과 대화 ID를 포함해 응답한다. 최근 문맥은 최신 3건을 골라 오래된 대화부터 모델에 전달한다. AI 호출에 실패하면 해당 요청의 초안은 대화 기록에 추가되지 않는다. [최근 대화 조회](promo/database.py#L84) · [생성 핸들러](promo/routes/chat.py#L41)

### 오류 응답과 재현 범위

| 상황 | 클라이언트에서 확인할 결과 | 검증 방법 |
|---|---|---|
| 비로그인 요청 | 401, `{"detail":"로그인해 주세요."}` | 공개 기록 API 또는 [접근 제어 테스트](tests/test_chat.py#L26) |
| 공백만 있는 질문 | 422, FastAPI 검증 오류의 `detail` 배열 | [입력 검증 테스트](tests/test_chat.py#L35) |
| AI 키 인증 실패 | 502와 `AI_AUTH_ERROR` 안내 | 자동 테스트에서 외부 API의 401을 재현하고 실패 기록이 저장되지 않는지 확인 |
| 기타 AI HTTP 오류 | 502와 `AI_ERROR` 안내 | [오류 처리](promo/routes/chat.py) |
| 외부 AI의 요청 한도 응답 | 429와 `AI_RATE_LIMIT` 안내 | 임시 DB에서 AI의 429를 모의 재현했다. 공개 환경에서 실제 서비스의 요청 한도 소진은 재현하지 않았다. |
| AI 타임아웃 | 504, `{"detail":"응답이 지연되고 있습니다. 다시 시도해 주세요. (AI_TIMEOUT)"}` | 자동 테스트에서 HTTP 읽기 타임아웃을 모의 처리하고 이후 요청이 200으로 복구되는지 확인 |
| DB 저장 실패 | 503, `{"detail":"대화를 저장하지 못했습니다. 다시 시도해 주세요. (DB_ERROR)"}` | [저장 예외 처리 코드](promo/routes/chat.py#L52)에서 확인. 공개 서비스의 DB를 고의로 중단하는 검증은 수행하지 않았다. |

로컬 의존성을 설치한 뒤 `python -m unittest discover -s tests -v`를 실행한다. 실패·타임아웃 테스트는 별도 임시 DB와 모의 예외를 사용하므로 실제 API 키나 공개 서비스 중단이 필요 없다. [오류 테스트](tests/test_chat.py#L48)

### 요청 로그와 DB 기록을 연결하는 방법

아래는 [서버 로그 증빙](docs/evidence/server-log.png)에 나온 첫 번째 실제 생성 요청의 기록이다.

```text
request_received request_id=289e08db869cbd74 user_id=1
ai_call_start request_id=289e08db869cbd74 mode=openai
ai_call_success request_id=289e08db869cbd74 latency_ms=3530
db_save_success request_id=289e08db869cbd74 chat_id=2
```

같은 `request_id`로 요청이 AI 응답과 DB 저장까지 이어졌는지 확인한다. 마지막 `chat_id=2`를 로그인 상태의 [기록 조회 증빙](docs/evidence/history.png)에서 `id=2`와 대조하면 저장된 생성 시각·질문·답변을 찾을 수 있다. 실패 요청은 `ai_call_failure`에서 원인 유형이나 외부 HTTP 상태를, 저장 실패는 `db_save_failure`에서 확인한다. 접근 로그와 운영 이벤트 로그에는 API 키나 질문·답변 내용을 출력하지 않는다.

## 과제 방어 질문과 코드 점검

첨부 과제 가이드 B7-1의 질문을 주제별로 묶었다. 공개 서비스 점검과 이번 코드 점검에서 추가한 **로컬 검증 결과**를 구분한다.

### 1. 무엇을 만들었고, 요청은 어떻게 흐르는가? (가이드 §1–6)

웹소설·웹툰 작가가 작품을 소개하면 채널별 홍보 초안과 작품 리포트를 만드는 서비스다. 이전 결과를 다시 활용하려고 질문과 답변을 계정에 연결해 저장한다. 운영 로그는 요청의 성공·실패를 추적하는 데 쓰고, README의 API 명세와 Git 이력은 다른 개발자가 같은 흐름을 검증하는 데 쓴다.

```mermaid
sequenceDiagram
    actor U as 작가
    participant W as 브라우저
    participant A as FastAPI
    participant D as SQLite
    participant O as OpenAI
    U->>W: 질문 입력 후 생성
    W->>A: POST /api/chat · session 쿠키, channel, question
    A->>D: 세션 해시와 만료 확인
    alt 인증과 입력 검증 통과
        opt 홍보 초안
            A->>D: 같은 사용자의 최근 초안 최대 3쌍 조회
            D-->>A: 이전 질문과 답변
        end
        A->>O: 서버의 API 키와 messages
        alt AI 성공 후 DB 저장 성공
            O-->>A: 답변
            A->>D: user_id, created_at, channel, question, answer 저장
            D-->>A: chat_id
            A-->>W: 200 · id, created_at, channel, question, answer
            W-->>U: 같은 화면에 결과 표시
        else AI 오류 또는 DB 저장 실패
            A-->>W: 429, 502, 503 또는 504 · 안내
            W-->>U: 오류 안내와 입력 유지
        end
    else 인증 또는 입력 검증 실패
        A-->>W: 401 또는 422
    end
```

| 예상 질문 | 답변 |
|---|---|
| FastAPI는 무엇이고 프런트엔드는 누가 그리는가? | FastAPI는 라우팅, 검증, 의존성 실행과 응답 수명 주기를 관리하는 웹 프레임워크다. 이 서비스는 서버가 공통 HTML을 전달하고, 브라우저 JS가 API 결과로 화면을 갱신하는 CSR 방식이다. 단순한 정적 화면 구성과 부분 갱신이 장점이고, JS나 후속 요청이 실패하면 데이터 영역을 그릴 수 없다. SSR은 서버가 데이터가 포함된 HTML을 만들 수 있지만 이 구조에서는 세션 확인과 화면 렌더링을 서버 쪽에 함께 구현해야 한다. |
| 명세 없이 바로 구현하면 무엇이 깨지는가? | 브라우저가 `message`를 보내고 서버가 `question`을 요구하면 본문 검증에서 422가 난다. 먼저 경로·메서드·필드·실패 응답을 합의하면 이 차이를 일찍 잡을 수 있다. |
| 400과 422, 404와 405의 차이는? | 400은 요청 자체를 처리할 수 없다는 넓은 오류다. 우리 채팅 API의 필드 누락·빈 입력·길이 초과는 FastAPI/Pydantic의 422로 처리한다. 존재하지 않는 경로는 404, 존재하는 경로에 허용하지 않은 메서드를 쓰면 405다. 인증과 검증이 둘 다 실패하는 요청의 상태 코드 순서를 전제로 삼지 않는다. |
| 어느 파일을 열면 되는가? | 입력 이벤트는 `static/app.js`, API 조율은 `promo/routes/chat.py`, 검증과 인증은 `schemas.py`와 `authentication.py`, 외부 호출은 `ai.py`, SQL은 `database.py`에 있다. 채팅 라우터에 조율·오류 변환이 들어 있고, 별도의 서비스 클래스나 저장소 인터페이스는 두지 않았다. 같은 Chat Completions 규격이라면 설정부터 확인하고, 요청·응답 형식이 다른 제공자라면 `ai.py`의 변환과 오류 매핑 테스트를 수정한다. |
| Swagger에서 전부 확인 가능한가? | `/docs`에서 그룹·경로·요청 모델을 확인한다. 현재 생성된 명세에는 세션 쿠키 스키마와 일부 수동 오류 상태가 누락돼 있어, 실제 응답은 Network 또는 테스트로 검증한다. 시퀀스에 없는 Git은 개발·배포 이력을, 파일 로그는 서버의 내부 관측을 담당한다. |

[코드 계층과 함수 추적표](#코드-계층과-파일-구조) · [Swagger UI](https://promo-chat-production.up.railway.app/docs)

### 2. 누가 요청할 수 있고, 어떤 기록을 볼 수 있는가? (가이드 §7·12·18)

| 예상 질문 | 답변 |
|---|---|
| 인증과 인가는 어떻게 다른가? | 인증은 `user_for()`가 쿠키 토큰의 해시와 만료 시각으로 사용자를 확인하는 단계다. 인가는 확인된 `user_id`로 SQL의 `WHERE user_id = ?` 범위를 제한하는 단계다. 비로그인은 401을 받고, 로그인한 B는 B의 목록만 200으로 받는다. 현재 대화 ID 하나를 조회하는 API가 없어, A의 ID로 조회하면 403이 나온다고 설명할 수 없다. 정의되지 않은 상세 경로라면 404다. |
| 토큰을 바꾸거나 여러 기기에서 로그인하면? | 서버는 쿠키 원문에서 계산한 SHA-256 해시로 세션을 찾는다. 임의로 바뀐 토큰은 보통 저장된 해시와 일치하지 않아 401이다. 유효 토큰이 탈취되면 만료·삭제까지 재사용될 수 있어 배포에서는 HTTPS와 `Secure`를 사용하고, `HttpOnly`와 `SameSite=Strict`를 적용한다. 기기마다 별도 세션이 생기고 로그아웃은 현재 토큰의 세션만 삭제한다. |
| 비밀번호는 어떻게 보관하는가? | 계정별 salt와 scrypt 해시를 저장한다. 비밀번호는 계산 비용을 높인 scrypt, 고엔트로피 랜덤 세션 토큰은 조회용 SHA-256을 사용한다. 서버 세션을 선택한 이유는 단일 앱에서 토큰을 즉시 만료시키고 계정별 접근을 공통 처리하기 쉽기 때문이다. |
| 화면이 보내는 요청 수는? | 작업실 초기화의 API 요청은 `GET /api/me` 1건과, 성공 후 병렬로 조회하는 대화·작품 목록 2건이다. 로그인 버튼을 누를 때는 `POST /api/login`이 먼저 추가된다. 현재 세부 화면에서도 두 목록을 조회하므로 화면별 지연 로딩으로 줄일 여지가 있다. 정적 파일 HTTP 요청은 이 집계에서 제외했다. |

[인증·인가 코드](promo/authentication.py) · [세션 SQL](promo/database.py) · [브라우저 초기화](static/app.js)

### 3. AI·문맥·동시성은 어떻게 제어하는가? (가이드 §8–10·19–20·26)

| 예상 질문 | 답변 |
|---|---|
| 왜 서버에서 AI를 호출하며, 타임아웃·재시도·폴백은? | 브라우저에 키를 전달하지 않기 위해 서버가 HTTPX로 호출한다. HTTPX 타임아웃의 기본 설정은 25초이며, 이는 연결·읽기 등의 단계별 설정이다. 모든 단계를 합한 요청 전체의 25초 마감은 구현하지 않았다. 자동 재시도, 자동 폴백은 없고 데모는 환경 설정으로 선택한다. 25초는 사용자가 같은 화면에서 기다리는 흐름에 둔 초기 설정값이며 부하 측정으로 최적화한 값은 아니다. |
| 외부 AI가 429를 돌려주면? | 점검 전 코드에서는 502로 처리했다. 보완한 코드에서는 429 `AI_RATE_LIMIT`로 구분한다. 요청 속도 초과와 사용량 한도 소진은 별도로 분류하지 않으며, 이 429는 앱이 자체 사용자별 제한을 걸었다는 뜻이 아니다. 실제 한도 소진이면 재시도보다 제공자 계정 상태를 확인한다. |
| 이전 대화를 얼마나 보내고, 왜 3쌍인가? | 일반 초안은 같은 계정의 최근 초안 질문·답변 최대 3쌍을 오래된 순서로 보낸다. 짧은 후속 수정에 문맥을 남기면서 토큰·지연을 제한하기 위한 초기값이다. 6쌍은 오래된 지시를 기억하는 데 도움이 될 수 있고 전송량·비용·관련 없는 문맥도 늘어난다. 작품 리포트는 이번 시놉시스만 사용한다. 실제 모드에서 AI 제공자에게 현재 입력 및 사용한 문맥이 전송된다는 점은 사용자에게 알려야 한다. |
| `await`가 왜 중요하고, 다른 사용자의 로그인은 어떻게 처리되나? | 이벤트 루프는 I/O 대기 동안 다른 작업을 진행한다. 채팅의 `await httpx.AsyncClient.post()`는 AI를 기다리는 동안 루프에 제어권을 돌려준다. 동기 핸들러인 로그인과 인증 의존성은 스레드풀에서 실행된다. 점검에서 채팅 핸들러에 직접 있던 동기 SQLite 조회·저장을 찾아 이번 로컬 변경에서 `run_in_threadpool()`로 옮겼다. 스레드풀 포화와 SQLite 쓰기 경합은 여전히 가능하다. |
| 가이드 마지막 퀴즈의 답은? | `async def` 안의 동기 `requests.post()`를 비동기 클라이언트 호출과 `await`로 바꾸는 것이 우선이다. 동기 핸들러로 옮기는 방법도 있지만 장시간 대기가 스레드풀을 차지한다. 증상이 AI 대기 구간에서 발생했다면 타임아웃 증가, 워커 증설, DB 교체만으로 원인이 사라지지 않는다. |
| 답변 품질과 프롬프트 인젝션은 어떻게 다루나? | 채널별 출력 지침과 리포트의 네 항목을 정의했으며, 시놉시스는 자료로 해석하고 그 안의 지시를 따르지 않도록 안내했다. 모델 응답은 JS에서 `textContent`로 표시한다. 프롬프트는 위험 완화책이며 모델이 항상 지킨다는 보장은 없다. 실제 리포트 생성과 문맥 분리를 확인했지만 품질 향상률은 측정하지 않았다. 향후 고정 질문 세트로 형식 충족률·근거 없는 사실·문맥 반영을 비교하고, 작가 입장에서 관련성·표현·스포일러 노출을 평가한다. |
| 사용자가 100배 증가하면? | 현재 처리량을 측정하지 않아 첫 병목을 단정할 수 없다. AI 한도와 지연, CPU·메모리·스레드풀, SQLite 쓰기 대기를 순서대로 계측한다. 먼저 요청량과 동시성을 제어하고, 인스턴스 증설이 필요하면 DB와 세션을 공유 저장소로 옮긴 후 앱을 확장하고 로그를 중앙에서 수집한다. 각각의 로컬 SQLite 파일로 서버를 두 대 띄우면 계정·세션·대화가 분리된다. |

[AI 요청 구성](promo/ai.py) · [채팅과 오류 처리](promo/routes/chat.py) · [서버 부하 대응](#서버-부하-관측과-대응)

### 4. 무엇을 저장하고, 장애를 어떻게 찾고 복구하는가? (가이드 §11·13–17·23–25)

```mermaid
erDiagram
    USERS ||--o{ SESSIONS : owns
    USERS ||--o{ CHATS : owns
    USERS ||--o{ WORKS : owns
    USERS {
        int id PK
        string username UK
        string salt
        string password_hash
    }
    SESSIONS {
        string token_hash PK
        int user_id FK
        int expires_at
    }
    CHATS {
        int id PK
        int user_id FK
        string created_at
        string channel
        string question
        string answer
    }
    WORKS {
        int id PK
        int user_id FK
        string title
        string synopsis
    }
```

| 예상 질문 | 답변 |
|---|---|
| 왜 질문과 답변을 한 행으로 저장하나? | 현재 UI는 질문·답변 한 쌍을 한 카드로 보여주고 최근 초안의 쌍을 문맥으로 재사용한다. 한 트랜잭션에서 두 값을 저장하면 위 요구에 충분하다. 대화방, 스트리밍 단계별 기록, 다수 역할이 필요하면 대화방·메시지 테이블 분리를 검토한다. `created_at`은 UTC ISO 8601로 저장하고 조회 API에 반환한다. 현재 카드에 시간은 표시하지 않는다. |
| AI 성공 후 DB 저장 실패면? 시간 제한과 입력 검증은? | DB 저장 실패는 503 `DB_ERROR`이며 브라우저에 생성 답변 대신 오류 안내가 표시된다. 로그에는 같은 `request_id`의 AI 성공과 `db_save_failure`가 남는다. 채팅 401, 입력 422, 외부 AI 429·502·504, DB 503을 구분한다. 공백 제거, 허용 채널, 입력 길이, 업로드 크기를 서버에서도 검증한다. |
| 오류 응답과 로그에서 무엇을 볼 수 있나? | 응답에는 한국어 안내와 FastAPI의 `detail`이 들어간다. 기계용 코드가 독립 필드인 공통 오류 스키마는 아직 없다. 이번 로컬 변경은 채팅의 처리된 응답에 `X-Request-ID`를 붙인다. AI 호출과 DB 이벤트의 ID는 같고, 라우터 진입 전 거절된 401·422는 채팅 처리 이벤트가 남지 않는다. 사용자 안내에는 키, SQL, 스택을 넣지 않는다. 운영 이벤트는 질문·답변 원문을 저장하지 않는다. |
| 로그 수준과 서버 장애 시 확인 순서는? | INFO는 요청 수신·AI 성공·저장 성공·서버 시작, WARNING은 AI 호출 실패, ERROR는 DB 읽기·쓰기 및 수명 주기 실패를 구분한다. 먼저 서비스 URL, Railway 배포와 시작 로그를 본다. 다음으로 Network의 HTTP 코드·응답·요청 ID를 보고, 같은 요청의 마지막 운영 이벤트를 찾는다. DB가 의심되면 볼륨과 `PRAGMA quick_check`를 읽기 전용으로 확인한다. 컨테이너에 접속할 수 없다면 Railway 배포 로그를 먼저 본다. |
| 대기, 네트워크 단절, 중복 제출 처리는? | 폼은 처리 중 안내를 보여주고 버튼을 잠근다. 오류 뒤 버튼은 다시 활성화되고 질문은 성공 응답을 받아야 비운다. 요청 중 화면은 유지되며 스트리밍은 사용하지 않는다. 서버가 저장한 뒤 응답만 유실될 수 있어, 다시 보내기 전에 기록을 조회한다. 서버 idempotency 키는 없어 여러 탭이나 네트워크 재시도의 중복 저장까지 보장하지 않는다. |
| UI와 UX, 접근성, 캐시는? | 채널·작품 메뉴와 결과 카드는 UI이고, 대기 안내와 실패 시 입력 보존은 UX다. HTML 라벨과 버튼, 상태 영역을 사용하지만 키보드 전용 전체 시연과 화면낭독 검증은 별도 확인이 필요하다. 이전 배포 화면이 남아 있던 브라우저 탭은 새로고침으로 최신 HTML을 확인했다. 이번 로컬 변경은 `/api/` 응답에 `Cache-Control: no-store`를 부여한다. 정적 파일 해시, CDN 무효화 정책과 AI 답변 캐시는 아직 적용하지 않았다. |
| 왜 Railway이고 Docker와 VM의 차이는? | Railway는 공개 HTTPS, GitHub 배포, 로그, 영속 볼륨을 한곳에서 구성할 수 있어 선택했다. Docker 컨테이너는 앱과 의존성을 이미지로 묶고 호스트 커널을 공유하며, VM은 별도 게스트 OS를 실행한다. 로컬은 loopback 주소와 로컬 DB, 배포는 `0.0.0.0` 및 플랫폼 포트와 `/app/data` 볼륨을 쓴다. 컨테이너 재배포 후 DB와 파일 로그를 검증했다. 비용·용량·크레딧은 평가 직전에 대시보드에서 확인한다. |

[DB 구조와 확인 방법](#db-구조와-확인-방법) · [로그와 DB 영속성](#운영-로그와-db-영속성) · [오류 재현 범위](#오류-응답과-재현-범위)

### 5. 개선 과정과 검증 기록 (가이드 §3–4·15·18·21–25)

| 문제 또는 지적 | 개선과 확인 방법 |
|---|---|
| 로그인 후 입력칸만 비워짐 | 세션 확인과 목록 조회를 분리했고, 세션이 유효하면 작업실을 먼저 보여준다. 목록이 실패하면 안내를 남긴다. 최초 제보 시점에 실패한 정확한 요청은 Network 기록이 없어 확정할 수 없다. [수정 PR #11](https://github.com/Leesongha12/promo-chat/pull/11) · [장애 분석](https://github.com/Leesongha12/promo-chat/blob/codex/login-incident-report/docs/login-workspace-incident.md) |
| API 분류가 `default`에 몰리고 화면별 URL이 없었음 | Swagger 태그를 추가하고 대화 기록을 채팅 라우터에 합쳤다. `/works`, `/chat`, `/history`를 브라우저에서 직접 열도록 구성했다. 인증을 받는 라우터에 공통 `CurrentUser` 의존성을 적용했다. [라우터 PR #12](https://github.com/Leesongha12/promo-chat/pull/12) · [Depends PR #13](https://github.com/Leesongha12/promo-chat/pull/13) |
| 로컬에서 데모 문구만 보였음 | 참조 폴더와 현재 실행 폴더의 AI 설정 차이를 확인했다. 데모 안내와 AI 키 인증 실패 메시지를 표시하고, 올바른 설정으로 로컬 실제 리포트가 생성되는 것을 확인했다. |
| 재배포 후 장애 분석에 파일 로그가 필요했음 | 영속 볼륨의 `logs/runtime.log`에 회전 로그를 추가했다. 기존 SQLite 경로를 유지하고 재배포 후 대화 기록과 로그 파일을 읽기 전용으로 확인했다. [파일 로그 PR #14](https://github.com/Leesongha12/promo-chat/pull/14) |
| 운영과 코드 탐색 설명이 분산됐음 | SSH, DB·로그 영속성, SQLite 장단점과 부하 대응, 파일 계층과 함수 호출 위치를 README에 정리했다. [운영 문서 PR #15](https://github.com/Leesongha12/promo-chat/pull/15) · [함수 추적 PR #16](https://github.com/Leesongha12/promo-chat/pull/16) |
| 이번 코드 점검에서 확인한 공백 | 채팅의 동기 SQLite 호출을 스레드풀로 옮겼다. `/health`, AI의 429 구분, 채팅 응답 요청 ID, API `no-store`를 추가했다. 변경 전 공개 사이트에서 `/`, `/docs`, 세 작업실 페이지는 200, 비로그인 기록 조회는 401, `/health`는 404였다. 보완한 응답과 동시 요청 동작을 로컬 테스트에서 검증했다. |

**재현 순서.** 공개 사이트에서 로그인과 정상 생성 → 후속 수정 → 대화 기록의 `id`와 서버 로그의 `chat_id` 대조 → 로그아웃 후 401 → 두 번째 계정의 독립 목록을 보여준다. 장애 검증은 로컬에서 `python -m unittest discover -s tests -v`를 실행한다. 임시 SQLite에서 AI 키 인증 실패(502), 한도 초과(429), 타임아웃(504), DB 저장 실패(503)를 모의로 만들고, 기록 미저장과 다음 요청의 200 복구를 검사했다. 각 실패 응답의 `X-Request-ID`를 로그에서 대조한다. 새 `GET /health`는 앱 응답 여부를 확인하며, DB 연결과 AI API 상태는 별도 점검한다.

**동시 요청 확인.** 별도 로컬 검증에서 AI 응답을 테스트 이벤트로 대기시킨 뒤, 채팅이 완료되기 전에 다른 클라이언트의 로그인과 `/health`가 각각 200을 반환하는 것을 확인했다. 이 실험은 AI 대기 중 다른 요청이 진행되는지 검증하며, 운영 서버가 감당할 최대 동시 요청 수는 측정하지 않았다.

**역할과 형상관리.** Git 작성자 기준으로 한 사람이 기획·구현·검증·배포를 수행하고 Codex를 사용해 구현, 테스트, 문서 작업을 보조했다. 소규모 작업에서 기능 브랜치를 바로 `main` 대상으로 PR로 열고 테스트 후 병합했다. 인원이 늘면 기능별 작성자·리뷰어를 정하고 CI 필수 검사를 검토한다. 개인 프로젝트를 팀 협업으로 설명할 수는 없으므로 팀 구성·전원 참석 조건은 평가 담당자에게 확인한다. 평가 전에는 공개 URL, 최신 배포, AI 잔여 한도, 별도 시연 계정 두 개, DB 조회 권한과 로그 위치를 확인한다. AI가 만든 변경도 실제 실행, 실패 경로, 비밀정보 노출 여부, 재사용되지 않는 추상화를 검토한 뒤 병합한다. [Git 커밋 이력](https://github.com/Leesongha12/promo-chat/commits/main/) · [PR 목록](https://github.com/Leesongha12/promo-chat/pulls?q=is%3Apr+is%3Amerged)

## 검증 결과와 증빙

### 디자인 변경 전후

기준 커밋 [`4d5a88f`](https://github.com/Leesongha12/promo-chat/commit/4d5a88f)과 현재 로컬 작업본을 별도 서버에서 실행해 같은 크기의 브라우저 화면으로 비교했다. 기준 화면은 제목과 로그인 양식을 한 열에 배치한다. 변경 후 화면은 왼쪽에 작업실 브랜드와 일러스트, 오른쪽에 로그인 카드와 작업 영역을 배치한다. 변경 후 이미지는 이 저장소의 현재 작업본을 촬영했다.

| 변경 전 · 기준 커밋 | 변경 후 · 현재 로컬 작업본 |
|---|---|
| ![기준 커밋의 작품 홍보 챗봇 로그인 화면](docs/evidence/design-before-4d5a88f.jpg) | ![일러스트와 로그인 카드를 배치한 작가 홍보 작업실](docs/evidence/design-after-workspace.jpg) |

### 과제 필수 요건별 검증

| 확인 항목 | 검증 내용과 증빙 |
|---|---|
| 웹 UI와 로그인 | 공개 HTTPS 화면에서 로그인 후 질문을 보내고 같은 화면에서 실제 쇼츠 결과를 확인했다. 가입·로그인과 비로그인 채팅 차단은 통합 테스트에서도 검증한다. [실제 쇼츠 생성](docs/evidence/public-generation.png) · [접근 제어 테스트](tests/test_chat.py) |
| 서버 측 AI 호출과 문맥 | 서버가 같은 계정의 최근 초안 대화 최대 3건을 모델 요청에 포함한다. [최초 생성과 후속 수정 화면](docs/evidence/context.png) · [AI 요청 구성](promo/ai.py) |
| 대화 저장·조회 및 운영 추적 | 사용자 ID와 생성 시각, 질문, 응답을 SQLite에 저장한다. API나 SQL로 조회하고, 서버 로그의 요청 ID와 대화 ID를 대조할 수 있다. [사용자별 기록 조회](docs/evidence/history.png) · [운영 로그](docs/evidence/server-log.png) · [조회 SQL](scripts/check_logs.sql) |
| 입력 검증과 장애 복구 | 공백 입력과 길이 제한을 확인한다. 테스트에서 AI 인증 실패와 타임아웃을 재현하고, 실패한 요청이 저장되지 않으며 다음 요청이 성공하는지 확인했다. [통합 테스트](tests/test_chat.py) |
| 공개 배포 | 2026-12-09 외부 HTTPS에서 작업실 페이지가 200을, 비로그인 기록 API가 401을 반환하는 것을 확인했다. [공개 서비스](https://promo-chat-production.up.railway.app/) · [내 대화 기록 API](https://promo-chat-production.up.railway.app/api/me/chats) |
| 브랜치·PR·커밋 | 개인 프로젝트로 진행했다. 확인한 `origin/main` 이력에는 Leesongha12의 비병합 커밋 18개와 PR 병합 9건이 있다. PR #9는 `codex/backend-structure`에서 `main`으로 백엔드 구조 정리 커밋을 병합했다. [PR 병합 화면](docs/evidence/pr-9-merge.jpg) · [PR #9](https://github.com/Leesongha12/promo-chat/pull/9) · [커밋 이력](https://github.com/Leesongha12/promo-chat/commits/main/) |
| 실행 설정과 민감정보 | 저장소에는 변수 이름과 기본값을 담은 예시 파일을 두고, 실제 `.env`는 Git 추적에서 제외했다. [환경 변수 예시](.env.example) · [Git 제외 규칙](.gitignore) · [실행 및 배포](#실행-및-배포) |

### 새 기능의 저장과 접근 제어

가상 작품 **달빛 도서관**을 등록하고 새로고침한 뒤 목록에서 다시 불러왔다. 로그아웃 후 작품 조회 API가 401과 로그인 안내를 반환했다. 두 계정 간 작품 격리는 자동 테스트로 확인했다. [등록 작품과 입력 화면](docs/evidence/work-registration-persistence.jpg) · [비로그인 작품 조회 화면](docs/evidence/works-auth-required.jpg) · [테스트 코드](tests/test_chat.py)

### 로컬 작품 홍보 리포트 실제 생성

시놉시스를 불러와 OpenAI 모드에서 리포트를 생성했다. 화면은 **내 대화 기록**에 저장된 결과 중 홍보 플랫폼 추천 부분을 보여준다.

![내 대화 기록에 표시된 실제 작품 홍보 리포트의 플랫폼 추천](docs/evidence/work-report-live.jpg)

`python -m unittest discover -s tests -v`로 접근 제어, 입력 검증, 문맥 유지와 계정별 기록 격리, AI 타임아웃·HTTP 오류 이후의 복구를 검증한다. 자동 오류 테스트는 외부 API 대신 모의 응답을 사용한다.

### 공개 HTTPS에서 실제 쇼츠 생성

Railway 평가용 주소에서 로그인한 뒤, 달빛 도서관을 지키는 사서 이야기를 입력해 30초 홍보 대본을 생성했다. 주소 표시줄에는 공개 도메인이 보이며, 대화 기록에는 보낸 질문과 실제 생성 결과가 함께 표시된다.

![공개 HTTPS 주소와 실제 쇼츠 대본 생성 결과](docs/evidence/public-generation.png)

### 실제 쇼츠 생성과 후속 요청

![최초 생성 및 후속 요청 결과](docs/evidence/context.png)

### 사용자별 대화 기록

![사용자별 대화 기록 API 응답](docs/evidence/history.png)

### AI 호출과 DB 저장

![AI 호출과 DB 저장 로그](docs/evidence/server-log.png)

### 비로그인 화면

![로그아웃 후 인증 화면](docs/evidence/access.png)
