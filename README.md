# Auto Explorer (오토 익스플로러)

오토배틀 로그라이트 웹게임. PvE 100층 클리어 → 이후 4인 코옵 / PvP 확장 예정.

## 처음 온 사람(사람·AI 공통) 읽는 순서
1. `CLAUDE.md` — 작업 규칙 (두 사람이 같이 개발하는 규칙)
2. `docs/인수인계.md` — 지금 상태, 최근 한 일, 알려진 문제
3. `docs/계획.md` — 앞으로 할 일 (맨 위 = 최우선)

## 폴더
| 경로 | 내용 |
|---|---|
| `public/index.html` | 게임 본체 (한 파일). **배포되는 것은 `public/` 폴더뿐** |
| `supabase/*.sql` | DB 설정 SQL. 번호 순서대로 SQL Editor 에서 실행 |
| `docs/` | 인수인계·계획·결정 기록 (배포 안 됨) |
| `tests/` | 가짜 Supabase 서버 + 브라우저 자동 테스트 |

## 실행
- 로컬: `public/index.html` 을 브라우저로 열기 (온라인 로그인은 인터넷 필요)
- 배포: Cloudflare Pages → 이 저장소 연결 → Build output directory = `public`

## 서버 (Supabase)
- 프로젝트: `xtzrvwozdhtnuazwqagz` (Seoul)
- 게임에는 **Publishable key 만** 들어감 (`public/index.html` 상단 `AE_CONFIG`)
- ⛔ Secret key, DB 비밀번호는 절대 커밋 금지
