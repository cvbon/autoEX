-- =====================================================================
-- Auto Explorer · Supabase 초기 설정 SQL (v1, 2026-12-05)
-- 사용법: Supabase 대시보드 → 왼쪽 메뉴 SQL Editor → 새 쿼리 → 이 파일 전체 붙여넣기 → Run
-- 여러 번 실행해도 안전하게 작성됨 (if not exists / or replace / drop ... if exists)
-- =====================================================================

-- 1) 플레이어 프로필 (닉네임, 개발자 권한)
create table if not exists public.profiles (
  id          uuid primary key references auth.users (id) on delete cascade,
  nickname    text not null check (char_length(nickname) between 1 and 32),
  is_dev      boolean not null default false,   -- 치트(개발자 메뉴) 권한. 대시보드에서만 바꿀 수 있음
  created_at  timestamptz not null default now()
);
-- 닉네임 대소문자 무시 중복 금지
create unique index if not exists profiles_nickname_lower_uidx on public.profiles (lower(nickname));

-- 2) 클라우드 세이브 (계정당 1줄)
create table if not exists public.saves (
  user_id     uuid primary key references auth.users (id) on delete cascade,
  data        jsonb not null,
  save_ver    int not null default 1,
  updated_at  timestamptz not null default now(),
  constraint saves_size_limit check (pg_column_size(data) < 1500000)  -- 1.5MB 상한 (폭주 저장 방지)
);

-- 3) RLS 켜기 (모든 표 필수)
alter table public.profiles enable row level security;
alter table public.saves    enable row level security;

-- 4) 권한 (2026-05-30 이후 새 프로젝트는 표가 자동 공개되지 않으므로 명시적으로 부여)
revoke all on table public.profiles from anon, authenticated;
revoke all on table public.saves    from anon, authenticated;
grant select                 on table public.profiles to authenticated;   -- 자기 프로필 읽기만 (수정 불가 → is_dev 보호)
grant select, insert, update on table public.saves    to authenticated;   -- 자기 세이브만 (정책으로 제한)

-- 5) 정책: 로그인한 본인 줄만
drop policy if exists "profiles: 본인만 읽기" on public.profiles;
create policy "profiles: 본인만 읽기" on public.profiles
  for select to authenticated
  using ((select auth.uid()) = id);

drop policy if exists "saves: 본인만 읽기" on public.saves;
create policy "saves: 본인만 읽기" on public.saves
  for select to authenticated
  using ((select auth.uid()) = user_id);

drop policy if exists "saves: 본인만 만들기" on public.saves;
create policy "saves: 본인만 만들기" on public.saves
  for insert to authenticated
  with check ((select auth.uid()) = user_id);

drop policy if exists "saves: 본인만 고치기" on public.saves;
create policy "saves: 본인만 고치기" on public.saves
  for update to authenticated
  using ((select auth.uid()) = user_id)
  with check ((select auth.uid()) = user_id);

-- 6) 가입하면 프로필 자동 생성 (닉네임은 가입 때 넘긴 값)
create or replace function public.ae_handle_new_user()
returns trigger
language plpgsql
security definer
set search_path = ''
as $$
declare
  v_nick text := btrim(coalesce(new.raw_user_meta_data ->> 'nickname', ''));
begin
  if v_nick = '' or char_length(v_nick) > 32 then
    raise exception 'invalid nickname';
  end if;
  insert into public.profiles (id, nickname) values (new.id, v_nick);
  return new;
end;
$$;

drop trigger if exists ae_on_auth_user_created on auth.users;
create trigger ae_on_auth_user_created
  after insert on auth.users
  for each row execute function public.ae_handle_new_user();

-- 7) 저장 시각 자동 갱신
create or replace function public.ae_touch_updated_at()
returns trigger
language plpgsql
set search_path = ''
as $$
begin
  new.updated_at := now();
  return new;
end;
$$;

drop trigger if exists ae_saves_touch on public.saves;
create trigger ae_saves_touch
  before update on public.saves
  for each row execute function public.ae_touch_updated_at();

-- 끝. 확인: 왼쪽 Table Editor 에 profiles, saves 두 표가 보이면 성공.
