-- Piccab: a picture-library category for suffixes (word cards made by tools/list-scenes/make.py from suffixes.json).
-- Run once in Supabase → SQL Editor before importing. Safe to run again.
insert into public.gallery_categories (id, name_th, name_en, emoji, sort) values
  ('suffixes', 'คำลงท้าย (Suffixes)', 'Suffixes', '🧱', 157)
on conflict (id) do nothing;
notify pgrst, 'reload schema';
