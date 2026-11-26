/* Pure typing-test maths (no page elements). Mirrors typing_core.py. */

function buildText(samples, seconds) {
  const needed = Math.max(150, Math.floor((seconds / 60) * 450));
  const pool = [...samples];
  for (let i = pool.length - 1; i > 0; i--) { // shuffle
    const j = Math.floor(Math.random() * (i + 1));
    [pool[i], pool[j]] = [pool[j], pool[i]];
  }
  const chosen = [];
  let length = 0;
  for (const sentence of pool) {
    chosen.push(sentence);
    length += sentence.length + 1;
    if (length >= needed) break;
  }
  return chosen.join(" ");
}

/* One "word" = 5 characters. Accuracy counts every keystroke, even ones you corrected. */
function computeStats(target, typed, seconds, strokes, misses) {
  seconds = Math.max(seconds, 1);
  let correct = 0;
  for (let i = 0; i < typed.length && i < target.length; i++) if (typed[i] === target[i]) correct++;
  const minutes = seconds / 60;
  return {
    wpm: correct / 5 / minutes,
    rawWpm: typed.length / 5 / minutes,
    accuracy: strokes ? (100 * (strokes - misses)) / strokes : 100,
    correct, strokes, misses,
  };
}

function ratingFor(ratings, wpm) {
  for (const [limit, title, message] of ratings) if (wpm < limit) return { title, message };
  const last = ratings[ratings.length - 1];
  return { title: last[1], message: last[2] };
}

if (typeof module !== "undefined") module.exports = { buildText, computeStats, ratingFor };
