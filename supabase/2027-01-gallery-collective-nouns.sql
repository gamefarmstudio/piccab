-- Piccab: a picture-library category for group words (a herd of cows, a peloton of cyclists) (word cards made by tools/list-scenes/make.py from collective-nouns.json).
-- Run once in Supabase → SQL Editor before importing. Safe to run again.
insert into public.gallery_categories (id, name_th, name_en, emoji, sort) values
  ('collective-nouns', 'คำเรียกกลุ่ม (Collective Nouns)', 'Collective nouns', '🐝', 159)
on conflict (id) do nothing;
notify pgrst, 'reload schema';
