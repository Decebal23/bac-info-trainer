# bac-info-trainer

A study app for the Romanian **Bacalaureat, Informatică (mate-info, C++)**. It trains you question by question on **1,120 items from 80 official papers (2010–2027)**: the subjects, the answers, the barem's partial-credit rules and the traps, all dissected in advance.

**Use it:** https://decebal23.github.io/bac-info-trainer/

It's a static web app: plain HTML/CSS/JS, no build step and no backend. It works offline and installs on your phone like an app.

## How to use it

1. **Onboarding (30 s):** pick a daily goal, then take a 10-question placement quiz. That seeds your skill map and your **predicted bac grade**.
2. **Quick round** (home screen): 10 questions in about 5 minutes. It draws on your weakest categories plus any reviews that are due, and ends on a summary screen (XP, accuracy, mastery deltas, badges).
3. **Answering:**
   - **Multiple choice with options:** tap an option for instant right/wrong.
   - **Open items** (and MCQs whose options aren't in the notes): solve it first, press **Show answer**, then grade yourself **Missed / Partly / Got it**, as strictly as the barem would.
   - Keyboard: `space` shows the answer, `1/2/3` grades it, `enter` continues.
4. **Review:** items you miss come back in the review queue (Leitner boxes: 0, 1, 2, 4, 8, 16, 35 days). A cleared review item can drop a bonus XP chest.
5. **Practice:** filter by category, year range and subject I/II/III. Order is smart (due → new), shuffled, or exam order.
6. **Papers:** full papers in exam order, newest first (2027 Model first). Your self-graded score becomes a bac grade, `1 + 9 × points/max`, and is saved to your history.
7. **Skills:** a map of the 13 categories with mastery rings, plus the "what you must master" lesson card for each.
8. **Me:** level, streak calendar, badges, mistakes log ("retry these"), the Perfect 10 guide, settings, and export / import / reset.

## Progression, in short

- **XP:** points × 2 for a correct answer, half for a partial one, and 2 XP for an honest miss. Bonuses: ×1.5 for first-try correct, combo ×1.5 at 3 in a row and ×2 at 6, +5 for a cleared review, ×2 on the daily challenge, a daily-goal bonus that grows with your streak, +30 for a perfect round, and +150 for beating the weekly boss (a full paper at ≥ 8.5).
- **Levels:** 21 levels titled Grade 5 · I → … → Grade 9.5 · II → **Perfect 10**.
- **Mastery:** per category, from your recent accuracy (last 20 answers), Leitner boxes and coverage. "Mastered" means ≥ 90% over your last 20 answers.
- **Predicted grade:** your estimated accuracy per category, weighted by how many points that category was worth on the 2019–2027 papers.
- **Roadmap:** theory cards → category drills → full papers → exam ready. Each stage unlocks at a mastery threshold, and you can skip ahead.
- **Streak:** a day counts when you hit your daily goal. Every 7-day streak earns a freeze (max 3), and a freeze automatically covers a missed day.

Progress lives in `localStorage` under the versioned key `bacinfo.progress` (schema 1). Question ids are stable (`<paper>|<item>`), so updating the data keeps your progress. Use **Export** to move it to another device.

## Updating the data

The questions come from Obsidian notes (`Library/Informatics/Past papers/*.md`, `Bac categories/*.md`, `Perfect 10 guide - Bac informatics.md`).

```powershell
python tools/parse.py --vault "C:/seif/Library/Informatics"   # rewrites data/questions.json + data/categories.json
python tools/parse.py --sample 7                                # also prints 10 random parsed items to spot-check
```

Then bump `VERSION` in `sw.js` (so installed phones refresh), commit and push. GitHub Pages redeploys by itself.

`tools/make_icons.py` regenerates the PNG icons (stdlib only).

## Files

| Path | What |
|---|---|
| `index.html` | shell |
| `js/app.js` | the app: state, progression, views |
| `js/md.js` | tiny markdown + C++ highlighter |
| `css/app.css` | styles (dark/light follow the system) |
| `sw.js`, `manifest.webmanifest`, `icons/` | PWA |
| `data/` | generated question data |
| `tools/` | parser and icon generator |
