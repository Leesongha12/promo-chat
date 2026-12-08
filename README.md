# 작품 홍보 챗봇

웹소설·웹툰 작가가 같은 작품의 홍보 문안을 채널마다 새로 쓰는 시간을 줄입니다. 작품 설정과 공개 가능한 장면을 넣고 쇼츠 대본, 인스타그램 캡션, X 게시물 초안을 생성하거나 후속 요청으로 수정합니다.

## 평가용 서비스

**[작품 홍보 챗봇 열기](https://promo-chat-production.up.railway.app/)**

평가용 사이트에서 테스트 계정으로 가입하고 로그인한 뒤, 채널을 골라 작품 소개를 입력합니다. 같은 화면에서 후속 수정을 요청하고 대화 기록을 확인할 수 있습니다.

## 1단계 · 로컬 실행과 AI 응답

Python 3.11 이상을 설치한 뒤 이 저장소를 복제한 폴더에서 PowerShell을 엽니다.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
.\.venv\Scripts\python.exe -m uvicorn app:app --reload
```

브라우저에서 http://127.0.0.1:8000 을 열고 테스트 계정으로 가입한 뒤 로그인합니다. 쇼츠를 선택하고 아래 문장을 입력합니다.

> 다섯 살 시한부 공녀를 살리기 위해 아빠가 백 번 넘게 회귀한 육아 로판입니다. 결말 공개 없이 30초 쇼츠 훅과 자막을 만들어 주세요.

데모는 입력과 채널별 작성 형식을 표시합니다. 실제 초안을 받으려면 서버를 종료하고 `.env`의 `AI_MODE=openai`와 `AI_API_KEY`를 설정한 뒤 같은 실행 명령을 다시 사용합니다. 실제 호출에는 API 계정의 사용 가능 모델과 결제 설정이 필요합니다. 테스트할 때는 공개 가능한 작품 설정을 사용합니다.

## 2~4단계 · 과제 시연

1. 로그아웃하고 새로고침해 로그인 화면이 표시되는지 확인합니다. 로그인 없이 `POST /api/chat`을 호출하면 401을 반환합니다.
2. 로그인 후 첫 질문에 작품을 소개하고 인스타그램으로 바꾼 다음 “같은 작품으로 캡션도 써 주세요”라고 요청합니다. 이전 질문·답변 최대 세 쌍이 현재 질문과 함께 전달됩니다. 서버를 재시작해도 같은 계정으로 기록을 볼 수 있습니다.
3. 두 번째 테스트 계정을 만들어 첫 번째 계정의 기록이 보이지 않는지 확인합니다. 로그인된 브라우저에서 http://127.0.0.1:8000/api/me/chats 를 열면 DB에 저장된 최근 50건을 JSON으로 확인할 수 있습니다.
4. 공백만 입력하면 422를 반환합니다. 로컬에서 `AI_MODE=openai`로 두고 키를 비운 뒤 재시작하면 502 안내와 `ai_call_failure` 로그를 확인할 수 있습니다. 정상 요청의 서버 로그에는 `request_received`, `ai_call_start`, `ai_call_success`, `db_save_success`가 같은 요청 ID로 남습니다.

## 5단계 · 배포와 제출

Linux 호스트에서 `python -m pip install -r requirements.txt`를 실행합니다. 외부 HTTPS 주소를 제공하는 호스팅 환경에서 아래 명령을 시작 명령으로 사용합니다. 앞단에서 HTTPS를 처리하고, `DB_PATH`를 재배포 후에도 유지되는 볼륨의 절대 경로로 지정합니다. 평가용 배포 환경에는 `AI_MODE=openai`, `AI_API_KEY`, `COOKIE_SECURE=true`를 설정합니다.

```sh
python -m uvicorn app:app --host 0.0.0.0 --port "${PORT:-8000}"
```

외부 평가용 서비스에서 가입, 로그인, 실제 초안 생성, 대화 기록 조회, 로그아웃을 검증했습니다. 후속 수정으로 문맥을 유지하는 동작은 아래 로컬 증빙에서 확인할 수 있습니다.

## 시스템 구조

브라우저 HTML·CSS·JS → FastAPI → AI API. FastAPI가 SQLite에서 세션과 최근 대화를 조회한 후, 생성한 초안을 대화 기록으로 저장하고 브라우저에 반환합니다.

| API | 요청 예시 | 성공 응답 예시 |
|---|---|---|
| POST /api/register | `{"username":"writer01","password":"local-example"}` | 201 `{"ok":true}` |
| POST /api/login | 가입과 동일 | `{"ok":true}`와 세션 쿠키 |
| POST /api/logout | `{}` | `{"ok":true}` |
| GET /api/me | 세션 쿠키 | `{"username":"writer01","mode":"demo"}` |
| POST /api/chat | `{"channel":"shorts","question":"이 작품을 소개해 주세요"}` | `{"id":1,"created_at":"2026-12-08T00:00:00+00:00","channel":"shorts","question":"이 작품을 소개해 주세요","answer":"초안"}` |
| GET /api/me/chats | 세션 쿠키 | 위 대화 객체의 배열 |

| SQLite 테이블 | 필드 |
|---|---|
| users | id, username, salt, password_hash |
| sessions | token_hash, user_id, expires_at |
| chats | id, user_id, created_at(UTC), channel, question, answer |

| 환경 변수 | 설정 |
|---|---|
| AI_MODE | demo 또는 openai |
| AI_API_KEY | 서버에서만 읽는 API 키 |
| AI_MODEL | 계정에서 사용 가능한 모델. 기본값 gpt-5.4-mini |
| AI_CHAT_URL | 서버에서 호출하는 Chat Completions 전체 주소 |
| AI_TIMEOUT | HTTP 요청 타임아웃(초) |
| DB_PATH | SQLite 경로 |
| COOKIE_SECURE | HTTPS 배포에서는 true, 로컬 HTTP에서는 false |

`.env.example`을 복사해 사용하고 실제 키는 `.env` 또는 배포 환경 변수에만 입력합니다. 애플리케이션의 운영 로그에는 질문, 답변, 비밀번호, API 키를 기록하지 않습니다.

## 역할 기록

1인 수행 전환. 송하는 서비스 주제와 요구사항을 정하고 OpenAI 키를 발급·설정했습니다. 로컬에서 최초 생성, 후속 수정, 기록 조회와 로그아웃을 검증하고 화면을 캡처했습니다. Codex는 구현 정리, 테스트, 문서와 GitHub 반영을 지원했습니다. 1인 수행에 대한 평가 기준은 운영진 확인이 필요합니다.

## Git 이력과 검증

기본 브랜치는 main입니다. 설정, 구현·검증, 배포 문서 작업을 브랜치에서 진행하고 PR로 병합했습니다.

- [GitHub 저장소](https://github.com/Leesongha12/promo-chat)
- [설정 PR #1](https://github.com/Leesongha12/promo-chat/pull/1)
- [구현·검증 PR #2](https://github.com/Leesongha12/promo-chat/pull/2)
- [공개 배포 검증 PR #3](https://github.com/Leesongha12/promo-chat/pull/3)

`python -m unittest discover -s tests -v`로 가입, 로그인, 접근 제어, 사용자별 조회, 문맥 유지, AI 타임아웃과 HTTP 오류 후 복구를 검사합니다. 오류 테스트는 AI 응답을 모의 처리하며 키와 사용료가 필요 없습니다.

로그인된 브라우저에서 `GET /api/me/chats`를 열면 최근 기록의 생성 시각, 질문, 응답을 확인할 수 있습니다. SQLite CLI가 설치된 환경에서는 `sqlite3 data/promo.sqlite3 ".read scripts/check_logs.sql"`로 사용자별 기록을 확인할 수 있습니다.

Railway 서비스는 저장소의 Dockerfile로 배포했습니다. 볼륨은 /app/data에 연결하고 SQLite는 /app/data/promo.sqlite3에 저장합니다. 외부 HTTPS 주소에서 가입, 보안 쿠키 로그인, 실제 AI 생성, 사용자별 기록 조회와 로그아웃을 확인했습니다.

Docker 환경에서는 `docker build -t promo-chat .`으로 이미지를 빌드합니다. 외부 배포는 HTTPS를 제공하는 환경에서 `COOKIE_SECURE=true`를 설정하고, `DB_PATH`를 영구 볼륨의 파일 경로로 지정합니다. API 키는 호스팅 비밀 변수로 설정합니다.

## 로컬 실행 증빙

### 실제 쇼츠 생성과 후속 요청

최초 작품 소개를 바탕으로 생성한 대본과, 첫 3초만 질문형으로 바꿔 달라는 후속 요청 및 수정 결과입니다.

![최초 생성 및 후속 요청 결과](docs/evidence/context.png)

### 사용자별 대화 기록

로그인 상태에서 `/api/me/chats`를 열어 생성 시각, 원래 요청과 후속 요청, 응답이 저장된 것을 확인했습니다.

![사용자별 대화 기록 API 응답](docs/evidence/history.png)

### AI 호출과 DB 저장

요청별로 같은 `request_id`에 요청 수신, AI 호출과 응답, DB 저장 성공이 기록됐습니다.

![AI 호출과 DB 저장 로그](docs/evidence/server-log.png)

### 비로그인 화면

로그아웃 후에는 가입·로그인 화면이 표시됩니다. 비로그인 API 요청의 401 응답은 자동 검증에서도 확인합니다.

![로그아웃 후 인증 화면](docs/evidence/access.png)
