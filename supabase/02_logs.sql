-- =====================================================================
-- Auto Explorer · 오류 기록 + F1 신고 SQL (v1, 2026-12-05)
-- 사용법: SQL Editor → + New query → 전체 붙여넣기 → Run (여러 번 실행해도 안전)
-- 게임은 "넣기"만 가능. 읽기는 대시보드(Table Editor)에서만.
-- =====================================================================

-- 1) 자동 오류 기록: JS 오류, 급격한 프레임 저하, 프리즈, 비정상 종료(튕김)
create table if not exists public.crashes (
  id            bigint generated always as identity primary key,
  created_at    timestamptz not null default now(),
  user_id       uuid default auth.uid() references auth.users (id) on delete set null,
  client_id     text not null check (char_length(client_id) <= 64),     -- 브라우저별 무작위 id
  session_id    text check (char_length(session_id) <= 64),             -- 접속 1회 id
  game_version  text check (char_length(game_version) <= 32),
  code          text not null check (char_length(code) <= 32),          -- JS_ERROR / PROMISE / FPS_DROP / FPS_LOW / FREEZE / ABNORMAL_EXIT
  message       text check (char_length(message) <= 2000),
  repeat_count  int not null default 1 check (repeat_count between 1 and 100000), -- 같은 오류 반복 횟수(묶어서 1줄)
  context       jsonb check (pg_column_size(context) < 32000)           -- 그 순간 상황(층·단계·fps·유닛 수·최근 로그 등)
);
create index if not exists crashes_created_idx on public.crashes (created_at desc);
create index if not exists crashes_code_idx    on public.crashes (code, created_at desc);

-- 2) F1 신고 (버그·건의)
create table if not exists public.reports (
  id            bigint generated always as identity primary key,
  created_at    timestamptz not null default now(),
  user_id       uuid default auth.uid() references auth.users (id) on delete set null,
  nickname      text check (char_length(nickname) <= 32),
  client_id     text not null check (char_length(client_id) <= 64),
  game_version  text check (char_length(game_version) <= 32),
  ticket        text check (char_length(ticket) <= 32),                 -- 화면에 보여준 접수 코드
  category      text check (char_length(category) <= 32),               -- 무엇이: 전투/유닛·스킬/아이템·상점/UI/렉·멈춤/저장·로그인/건의/기타
  kind          text check (char_length(kind) <= 32),                   -- 어떻게: 작동 안 함/멈춤·튕김/숫자 이상/그래픽 이상/기타
  memo          text check (char_length(memo) <= 2000),
  state         text check (char_length(state) <= 64),                  -- 어느 화면에서 눌렀나
  context       jsonb check (pg_column_size(context) < 32000),          -- 사람이 읽는 상황
  snapshot      jsonb check (pg_column_size(snapshot) < 200000),        -- 기계가 읽는 상세(유닛·아이템·증강 등)
  status        text not null default '접수',                           -- 개발자용: 접수 → 확인 → 수정됨 / 보류
  dev_note      text                                                    -- 개발자 메모
);
create index if not exists reports_created_idx on public.reports (created_at desc);
create index if not exists reports_status_idx  on public.reports (status, created_at desc);

-- 3) RLS
alter table public.crashes enable row level security;
alter table public.reports enable row level security;

-- 4) 권한: 게임(손님·로그인)은 정해진 칸만 넣기. user_id·status·dev_note 는 못 건드림
revoke all on table public.crashes from anon, authenticated;
revoke all on table public.reports from anon, authenticated;
grant insert (client_id, session_id, game_version, code, message, repeat_count, context)
  on table public.crashes to anon, authenticated;
grant insert (nickname, client_id, game_version, ticket, category, kind, memo, state, context, snapshot)
  on table public.reports to anon, authenticated;

-- 5) 정책: 넣기만. user_id 는 기본값(auth.uid())으로만 채워짐
drop policy if exists "crashes: 게임에서 넣기" on public.crashes;
create policy "crashes: 게임에서 넣기" on public.crashes
  for insert to anon, authenticated
  with check (user_id is not distinct from (select auth.uid()));

drop policy if exists "reports: 게임에서 넣기" on public.reports;
create policy "reports: 게임에서 넣기" on public.reports
  for insert to anon, authenticated
  with check (user_id is not distinct from (select auth.uid()) and status = '접수');

-- 6) 개발자용 보기: 최근 신고 (대시보드 SQL Editor 에서 실행)
--   select created_at, ticket, nickname, category, kind, memo, state, status from public.reports order by created_at desc limit 50;
--   select code, message, sum(repeat_count) n, max(created_at) last from public.crashes group by 1,2 order by last desc limit 50;
