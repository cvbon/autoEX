# GEMINI.md — 오토 익스플로러 공동 작업 안내 (Gemini · Claude · 사람 개발자 공용)

이 파일 하나만 읽으면 지금 상태를 알 수 있게 만들었다. 작업을 시작하기 전에 끝까지 읽고, 작업이 끝나면 아래 "끝낼 때" 를 지킨다.

## 1. 기본 정보
| 항목 | 값 |
|---|---|
| 게임 | 오토 익스플로러 (오토배틀 로그라이트 웹게임). PvE 100층 클리어 → 이후 4인 코옵·PvP |
| 저장소 | https://github.com/cvbon/autoEX (비공개) |
| 게임 파일 | `public/index.html` 한 파일 (HTML + JS + 이미지 base64). 배포되는 것은 `public/` 폴더뿐 |
| 사이트 | https://autoex-sigma.vercel.app (`main` 에 올리면 1~2분 뒤 자동 배포) |
| 서버 | Supabase 프로젝트 `xtzrvwozdhtnuazwqagz` (서울). 표 구조는 `supabase/*.sql` |
| 로그인 | 닉네임 + 비밀번호(6자 이상). 내부적으로 Supabase Auth 사용 |

## 2. 꼭 지킬 규칙 (깨면 실제 사용자 데이터가 망가짐)
1. **계정별 저장 분리**: 로컬 캐시 주인 `ae_cache_owner` 검사, `resetLocalSessionState()`·`applyFullSavePayload()` 구조를 지우거나 우회하지 않는다. 지우면 같은 브라우저에서 계정을 바꿀 때 진행도가 섞인다(12-05 실제로 재현된 버그).
2. **비밀번호를 어디에도 저장하지 않는다** (localStorage·코드·로그 모두).
3. **키**: 코드에는 Supabase Publishable key(`sb_publishable_...`)만. Secret key·DB 비밀번호는 저장소·채팅 어디에도 넣지 않는다.
4. **치트(개발자 메뉴)**: `profiles.is_dev = true` 계정에만 보인다. 새 치트 버튼도 `#devToolsWrap` 안에 넣고 핸들러 첫 줄에 `if (!activeAccount.isDev) return;`.
5. **로컬 저장 키 이름은 `ae_` 로 시작**. 옛 이름(에슬라봉 계열)은 다시 쓰지 않는다.
6. **표 구조를 바꾸면** `supabase/` 에 번호를 붙인 새 SQL 파일(예: `03_xxx.sql`)을 만들고, 사람이 Supabase SQL Editor 에서 실행해야 반영된다고 인수인계에 적는다.
7. **의도가 불분명한 수치·기능은 추측해서 바꾸지 않는다.** `docs/계획.md` "확인 필요" 칸에 적고 사람에게 묻는다.

## 3. 코드 지도 (`public/index.html` 안에서 검색할 이름)
| 기능 | 찾을 이름 |
|---|---|
| Supabase 설정 | `window.AE_CONFIG` (파일 맨 위) |
| 로그인·가입·클라우드 저장 | `AE_SB`, `cloudSignUp`, `cloudSignIn`, `enterCloudAccount`, `cloudPushNow`, `syncAccountSave` |
| 세이브 만들기·적용 | `buildFullSavePayload`, `applyFullSavePayload`, `saveRunState`, `resumeSavedRun`, `resetRunMemory` |
| 오류 자동 기록 | `aeLogCrash` (코드: JS_ERROR · PROMISE · RES_LOAD · FPS_DROP · FPS_LOW · FREEZE · ABNORMAL_EXIT) |
| F1 신고 창 | `aeOpenReport`, `aeSendReport`, `#reportModal` |
| 전투 | `startBattle`, `updateBattle`, `dealDamage`, `makeBattleUnit` |
| 게임 버전 | `AE_GAME_VERSION` — 고친 것을 올릴 때마다 숫자를 올린다(오류 기록에 버전이 같이 남는다) |

## 4. 지금 문제와 개선 방향
상세 목록은 `docs/문제점_개선계획.md`, 최근 한 일은 `docs/인수인계.md`, 결정 대기는 `docs/계획.md`.

## 5. 실제 오류·신고 보는 법 (Supabase 대시보드 → SQL Editor)
```sql
-- 최근 F1 신고
select created_at, ticket, nickname, category, kind, memo, state, status from public.reports order by created_at desc limit 50;
-- 많이 난 오류
select code, message, sum(repeat_count) n, max(created_at) last from public.crashes group by 1,2 order by last desc limit 50;
```
Gemini 가 대시보드를 직접 못 보면, 사람이 위 결과를 복사해서 넘겨 준다. 고친 신고는 `reports.status` 를 `수정됨` 으로 바꾼다.

## 6. 작업 방법
- 작은 수정: `main` 에 바로 올려도 된다(두 사람 모두 같은 권한).
- 큰 수정(전투·저장·로그인 구조): 가지를 만들어 올리고 PR 로 합친다. 시작 전에 `docs/계획.md` "진행 중" 칸에 이름을 적어 충돌을 막는다.
- Gemini 캔버스로 만든 새 `index.html` 을 통째로 덮어쓸 때는, 덮어쓰기 전에 위 2절 규칙 코드가 새 파일에 그대로 있는지 확인한다(특히 `AE_CONFIG`, 계정 분리, 오류 기록, F1).

## 7. 끝낼 때
1. `docs/인수인계.md` 맨 위에 날짜·누가·한 일·남은 일 3~5줄.
2. 고친 문제는 `docs/문제점_개선계획.md` 에서 상태를 "완료" 로 바꾼다.
3. `AE_GAME_VERSION` 숫자를 올린다.
4. 사이트에서 직접 열어 가입·로그인·1층 전투가 되는지 확인한다.
