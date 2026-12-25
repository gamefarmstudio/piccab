-- Piccab: a picture-library category for the core exam words (each word with a synonym and an opposite) (word cards made by tools/list-scenes/make.py from core-500.json).
-- Run once in Supabase → SQL Editor before importing. Safe to run again.
insert into public.gallery_categories (id, name_th, name_en, emoji, sort) values
  ('core-500', 'ศัพท์สอบพื้นฐาน (Core 500)', 'Core 500', '🔑', 158)
on conflict (id) do nothing;
notify pgrst, 'reload schema';
