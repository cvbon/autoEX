# Auto Explorer (오토 익스플로러)

오토배틀 로그라이트 웹게임. PvE 100층 클리어 → 이후 4인 코옵 / PvP 확장 예정.

## 처음 온 사람(사람·AI 공통) 읽는 순서
1. `GEMINI.md` — 모든 AI·사람 공용 안내서 (규칙·코드 지도·오류 보는 법)
2. `docs/인수인계.md` — 최근 한 일
3. `docs/문제점_개선계획.md` — 지금 문제와 개선 순서
4. `docs/공동작업_설정.md` — 두 번째 개발자 권한·Gemini 연결 방법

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
