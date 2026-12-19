-- Piccab: a picture-library category for vocabulary in the entrance exam to ม.1 (word cards made by
-- tools/list-scenes/make.py from exam-m1.json). Run once in Supabase → SQL Editor before importing. Safe to run again.
insert into public.gallery_categories (id, name_th, name_en, emoji, sort) values
  ('exam-m1', 'คำศัพท์สอบเข้า ม.1', 'Entrance exam: M.1', '🎯', 150)
on conflict (id) do nothing;
notify pgrst, 'reload schema';
