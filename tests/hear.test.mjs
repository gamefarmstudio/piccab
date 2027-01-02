// 🎤 What the browser heard, compared with the sentence: how many words from the start count as said.
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { hearWords } from '../app/js/hear.js';
const n = (s, heard, from = 0) => hearWords(s.split(' '), from, [].concat(heard));
const R = 'He wants to break a record in the 100-metre race.';
const all = [
  [R, 'he wants to break a record in the 100 metre race'], [R, 'He wants to break a record in the 100-meter race'], [R, 'he wants to break a record in the 100m race'], [R, 'he wants to break the record in 100 meter race'],
  [R, 'he wants to brake a record in the one hundred meter race'], [R, 'um he wants to break a a record in the hundred metre race'], [R, 'he want to break a records in the 100 m race'],
  ["I don't like it.", "I do not like it"], ["I'm going to the cinema.", 'I am going to the cinema'], ["It's raining cats and dogs.", "it is raining cats and dogs"], ["We can't stop now.", 'we cannot stop now'],
  ["Tom's favourite colour is grey.", "toms favorite color is gray"], ['There are two cats.', 'there are to cats'], ['She has 25 books.', 'she has twenty-five books'], ['The shop opens at 7:00.', "the shop opens at seven o'clock"],
  ['We watched the football match.', 'we watched the foot ball match'], ['I want ice cream.', 'I want icecream'], ['She travelled to the theatre.', 'she traveled to the theater'], ['Please realise it costs $5.', 'please realize it costs five dollars'],
  ['I have a hundred friends.', 'i have 100 friends'], ['Come in.', 'come in'], ['The dog ate it.', 'the dog 8 it'] ];
for (const [s, h] of all) assert.equal(n(s, h), s.split(' ').length, s + ' ← ' + h);
const part = [
  [R, 'he wants to break', 4], [R, 'he wants', 2], [R, 'he wants to break a', 5], [R, 'he break wants to', 3], [R, 'race metre the in record', 0], [R, 'banana', 0], [R, '', 0], [R, 'a', 0],
  [R, 'he wants to break a banana in the race', 5], [R, 'he wants to break a record in the 100', 8],                 // half of "100-metre" is not the word yet
  ['The cat sat on the mat.', 'the cat on the mat', 2], ['I like cats.', 'I like dogs', 2], ['She is cooking.', 'he is cooking', 0], ['I see a big dog.', 'I see a dog', 3] ];
const bad = part.filter(([s, h, k]) => n(s, h) !== k).map(([s, h, k]) => `${s} ← ${h}: ${n(s, h)}, not ${k}`); assert.deepEqual(bad, []);
assert.equal(n(R, 'a record in the 100 metre race', 4), 10);        // going on from where it stopped
assert.equal(n(R, R, 4), 10);                                       // or the whole sentence again
assert.equal(n(R, 'to break a record in the 100 metre race', 4), 10);   // or from a few words back
assert.equal(n(R, 'hello there', 4), 4);                            // never fewer than are in place
assert.equal(n(R, ['he once to break', 'he wants to break']), 4);   // the best of the guesses
// every sentence of the sets made for the library: said as written → complete; said backwards → not
let c = 0, back = 0;
for (const f of ['idioms', 'phrasal-verbs', 'synonyms', 'antonyms', 'suffixes', 'core-500', 'collective-nouns', 'exam-m1']) for (const g of JSON.parse(readFileSync(new URL(`../tools/list-scenes/${f}.json`, import.meta.url))).groups) for (const w of g.words) {
  if (!w.en) continue; const s = w.en.trim().split(/\s+/); c++;
  assert.equal(hearWords(s, 0, [w.en.toLowerCase().replace(/[.,!?"“”]/g, '')]), s.length, w.en);
  if (s.length > 3 && hearWords(s, 0, [s.slice().reverse().join(' ')]) >= s.length) { back++; console.log('backwards counted:', w.en); }
}
assert.equal(back, 0); console.log(`hearing sentences ok (${c} library sentences)`);
