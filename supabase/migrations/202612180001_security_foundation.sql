create extension if not exists pgcrypto;

create table if not exists public.staff_members (
  id uuid primary key default gen_random_uuid(),
  auth_user_id uuid not null unique references auth.users(id) on delete restrict,
  email text not null,
  role text not null check (role in (
    'super_admin','operations_manager','loan_officer','finance_officer',
    'risk_officer','customer_support','auditor'
  )),
  status text not null default 'invited'
    check (status in ('invited','active','suspended','disabled')),
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

create table if not exists public.security_audit_events (
  id bigint generated always as identity primary key,
  actor_user_id uuid references auth.users(id) on delete set null,
  event_type text not null,
  outcome text not null check (outcome in ('success','failure','rate_limited','denied')),
  metadata jsonb not null default '{}'::jsonb,
  created_at timestamptz not null default now()
);
create index if not exists security_audit_actor_created_idx
  on public.security_audit_events(actor_user_id, created_at desc);

create table if not exists public.id_last4_attempt_windows (
  auth_user_id uuid primary key references auth.users(id) on delete cascade,
  window_started_at timestamptz not null default now(),
  attempt_count integer not null default 0 check (attempt_count >= 0),
  locked_until timestamptz
);

create or replace function public.consume_id_last4_attempt(p_user_id uuid)
returns boolean language plpgsql security definer set search_path = ''
as $$
declare r public.id_last4_attempt_windows%rowtype;
begin
  insert into public.id_last4_attempt_windows(auth_user_id)
  values (p_user_id) on conflict (auth_user_id) do nothing;
  select * into r from public.id_last4_attempt_windows
    where auth_user_id = p_user_id for update;
  if r.locked_until is not null and r.locked_until > now() then return false; end if;
  if r.window_started_at < now() - interval '15 minutes' then
    update public.id_last4_attempt_windows
      set window_started_at=now(), attempt_count=1, locked_until=null
      where auth_user_id=p_user_id;
    return true;
  end if;
  if r.attempt_count >= 5 then
    update public.id_last4_attempt_windows
      set locked_until=now()+interval '30 minutes' where auth_user_id=p_user_id;
    return false;
  end if;
  update public.id_last4_attempt_windows set attempt_count=attempt_count+1
    where auth_user_id=p_user_id;
  return true;
end;
$$;

revoke all on function public.consume_id_last4_attempt(uuid) from public, anon, authenticated;
grant execute on function public.consume_id_last4_attempt(uuid) to service_role;

alter table public.staff_members enable row level security;
alter table public.security_audit_events enable row level security;
alter table public.id_last4_attempt_windows enable row level security;
revoke all on public.staff_members from anon, authenticated;
revoke all on public.security_audit_events from anon, authenticated;
revoke all on public.id_last4_attempt_windows from anon, authenticated;

do $$
begin
  if to_regclass('public.borrower_profiles') is not null then
    execute 'alter table public.borrower_profiles enable row level security';
    execute 'revoke all on public.borrower_profiles from anon, authenticated';
  end if;
end $$;

comment on table public.staff_members is
  'Private staff authorization mapping; never authorize from user-editable JWT metadata.';
comment on table public.security_audit_events is
  'Security event history. Restrict update/delete to trusted maintenance roles.';
