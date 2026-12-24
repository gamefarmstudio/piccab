-- Piccab — 🔔 a daily reminder to practise (web push). Run once in Supabase → SQL Editor. Safe to run again.
-- Only the Worker (secret key) reads or writes these: no policies, nothing for signed-in users directly.
create table if not exists public.push_keys (              -- the key pair that signs the pushes; the Worker makes it the first time
  id smallint primary key default 1 check (id = 1), pub text not null, priv text not null, created_at timestamptz not null default now());
create table if not exists public.push_subs (              -- one row per device that said yes
  endpoint text primary key check (length(endpoint) <= 1000), user_id uuid not null references auth.users on delete cascade,
  p256dh text not null, auth text not null, created_at timestamptz not null default now());
create index if not exists push_subs_user on public.push_subs (user_id);
create table if not exists public.push_prefs (             -- one row per account: when, and what to say
  user_id uuid primary key references auth.users on delete cascade,
  enabled boolean not null default true, at_min smallint not null default 1140 check (at_min between 0 and 1439),   -- minutes after midnight, local
  tz text not null default 'Asia/Bangkok', lang text not null default 'th',
  plan jsonb not null default '{}'::jsonb check (pg_column_size(plan) <= 4000),
  next_at timestamptz, test_at timestamptz, updated_at timestamptz not null default now());
create index if not exists push_prefs_next on public.push_prefs (next_at) where enabled;
alter table public.push_keys enable row level security;
alter table public.push_subs enable row level security;
alter table public.push_prefs enable row level security;
revoke all on public.push_keys, public.push_subs, public.push_prefs from anon, authenticated;
grant all on public.push_keys, public.push_subs, public.push_prefs to service_role;

-- a new time, time zone or "on" → the next time to send
create or replace function public.push_set_next() returns trigger language plpgsql set search_path = '' as $$
declare t timestamptz;
begin
  t := ((pg_catalog.timezone(new.tz, now()))::date + pg_catalog.make_interval(mins => new.at_min::int)) at time zone new.tz;
  if t <= now() then t := ((pg_catalog.timezone(new.tz, now()))::date + 1 + pg_catalog.make_interval(mins => new.at_min::int)) at time zone new.tz; end if;
  new.next_at := t; return new;
end $$;
drop trigger if exists push_set_next on public.push_prefs;
create trigger push_set_next before insert or update of at_min, tz, enabled on public.push_prefs for each row execute function public.push_set_next();

-- take the accounts whose time has come (each once: their next time is set to tomorrow at once), with their devices
create or replace function public.push_take(p_n int default 15)
returns table (user_id uuid, lang text, tz text, plan jsonb, late_min int, subs jsonb)
language sql security definer set search_path = '' as $$
  with due as (
    select p.user_id, p.next_at from public.push_prefs p where p.enabled and p.next_at <= now() order by p.next_at limit p_n for update skip locked
  ), upd as (
    update public.push_prefs p
       set next_at = ((pg_catalog.timezone(p.tz, now()))::date + 1 + pg_catalog.make_interval(mins => p.at_min::int)) at time zone p.tz
      from due where p.user_id = due.user_id
    returning p.user_id, p.lang, p.tz, p.plan, (extract(epoch from now() - due.next_at) / 60)::int as late_min
  )
  select u.user_id, u.lang, u.tz, u.plan, u.late_min,
         coalesce((select jsonb_agg(jsonb_build_object('endpoint', s.endpoint, 'p256dh', s.p256dh, 'auth', s.auth)) from public.push_subs s where s.user_id = u.user_id), '[]'::jsonb)
    from upd u;
$$;
revoke all on function public.push_take(int) from public, anon, authenticated;
grant execute on function public.push_take(int) to service_role;
notify pgrst, 'reload schema';
