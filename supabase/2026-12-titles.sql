-- Piccab: 📜 the title (ฉายา) a learner chose to show, earned in the manuals (ตำราวิชา) of the picture library.
-- Kept as "<category>:<step 1-3>" (no free text); the app turns it into a name. Shown to friends and in classes.
-- Run once in Supabase → SQL Editor. Safe to run again.
alter table public.friend_profiles add column if not exists title text;
alter table public.class_members add column if not exists title text;
do $$ begin
  alter table public.friend_profiles add constraint friend_profiles_title_check check (title is null or title ~ '^[a-z][a-z0-9-]{1,30}:[1-3]$');
exception when duplicate_object then null; end $$;
do $$ begin
  alter table public.class_members add constraint class_members_title_check check (title is null or title ~ '^[a-z][a-z0-9-]{1,30}:[1-3]$');
exception when duplicate_object then null; end $$;
notify pgrst, 'reload schema';
