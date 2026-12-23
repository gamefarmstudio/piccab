-- Piccab: a picture-library category for synonyms (word cards made by tools/list-scenes/make.py from synonyms.json).
-- Run once in Supabase → SQL Editor before importing. Safe to run again.
insert into public.gallery_categories (id, name_th, name_en, emoji, sort) values
  ('synonyms', 'คำเหมือน (Synonyms)', 'Synonyms', '🧩', 155)
on conflict (id) do nothing;
notify pgrst, 'reload schema';
