# OnTheGoGo: handoff for anyone working on this (human or AI)

**Owner:** the person who runs @tazmaniantrader. **Audience:** the public (Facebook), gig workers first, regular-job people too. English + Español.
**Live:** https://raskull-ux.github.io/onthegogo/  | **Guide page:** /guide.html | **Repo:** Raskull-ux/onthegogo (branch `main` is what is live)

## What GoGo is
A free, no-account money app. Every dollar earned is split into "piles" (rent, gas, food...), the last pile is **Spending money** (what's left, yours to spend). Plus a daily plan checklist. Everything stays on the phone (localStorage key `otgg1`). Look = bright, chunky **game style** (Duolingo/Temu energy): XP + levels, streak flame, daily quests, badges, coin/confetti bursts. Light + Dark mode.

## Files
- `index.html`  the entire app (HTML + CSS + JS, one file, no build step, no frameworks). Keep it that way.
- `guide.html`  60-second public how-to (EN/ES). Update it whenever the app flow changes.
- `sw.js`  offline cache, network-first. **Bump `otgg-vN` whenever you change cached files.**
- `manifest.json`, `icon-*.png`  home-screen install.
- `tests/smoke.py`  must pass before you push (see below).

## The model (read before touching the engine)
- `S.piles[]`: `{id,name,monthly,due?}`. Last pile = Spending money, `monthly` 0, gets the remainder. Never deletable.
- `S.mode`: `'daily'` (gig: each pile fills `monthly/30.4` per day, shortfalls carry) or `'paycheck'` (each calendar month, income fills piles top to bottom up to `monthly`, remainder to Spending).
- `S.income[] {id,date,amount,source}`, `S.out[] {id,date,amount,pile,note,tag,debt}`; `computeAll()` derives everything. Do not store derived numbers.
- "App day": before 4 AM counts as the previous day (`todayKey()`/`logDay()`). Use them, never `new Date()` directly for dates.
- XP, level, badges are **derived** from the data (`xpTotal`, `levelOf`, `badgesCard`). Only `S.best` (best streak) is stored.
- Taxes are optional (`S.taxOn`, `S.taxPct`, `S.state`); state rates in `STATES` are rough estimates, not tax advice.

## Rules that keep it from breaking
1. **Never change the saved data shape without a migration.** Add to `migrate()` and bump `S.v`. Real people will have data on their phones.
2. **Every user-facing string goes in BOTH `T.en` and `T.es`.** Use `t('key')`. No hard-coded English in templates.
3. **Escape user text** with `esc()`. Never put user text inside `onclick='...'` strings; use index/id handlers (`pickSrc(i)`).
4. **Never re-render in an `onchange` on Setup inputs** (it eats the next tap on phones). Update the DOM directly (see `updSum()`).
5. `render()` rebuilds the screen but preserves typed input via `grab()/restore()`. New input ids that must survive go in `KEEP`.
6. **No red anywhere.** Soft goals. Over/short is orange, never alarming. Tone: encouraging, plain words, no jargon.
7. Keep it simple for a stranger: if a new feature needs a paragraph to explain, it probably belongs under Setup > Advanced or shouldn't ship.
8. No servers, no accounts, no tracking, no ads. Privacy is the selling point.
9. No serif fonts. Font is Nunito with system rounded fallback.

## How to work together without stepping on each other
- `git pull --rebase origin main` before you start and before you push.
- Small commits, one change each. Never force-push `main`. If you are doing something bigger, use a branch and tell the owner before merging.
- Before every push: `python3 tests/smoke.py` (needs `pip install playwright` + chromium) must print `ALL PASS`. Add a check to it for anything new you build.
- Add a line to `CHANGELOG.md` for every push (what changed + why). That is how the other person knows what you did.
- Look at it in a 390x844 phone viewport after any UI change.
- Don't "clean up" or reformat code you weren't asked to change. Don't reintroduce the old retro terminal look; the owner wants the game look.

## Current backlog (owner priorities, in order)
1. Keep polishing the game look and make sure every screen (Plan, Totals, Log, Setup, picker) matches it.
2. Test with 3 to 5 real people from the Facebook group; fix where they get stuck.
3. Port the bug fixes to the owner's personal app (separate repo `Raskull-ux/gtl`). **Do not touch GTL unless the owner asks.**
4. Ideas parked: share-a-win card, weekly recap, more badges, Payhip/Facebook launch assets.

## OnTheGoGo specifics
- This app is for **gig drivers**. GoGo (Raskull-ux/gogo) is the general version for everyone. They are separate apps on purpose; do not merge them.
- Same origin as GoGo (raskull-ux.github.io), so storage key and cache names MUST stay different (`otgg1`, `otgg-v*`). The service worker only deletes its own `otgg-` caches.
- Money settings at the top of the driver module: `FUND = {link, raised, goal}` (GPS Fund card, hidden while link is empty) and `SHOP = {tag}` (Amazon Associates ID; empty = plain links, no disclosure). Shop items live in `SHOP_CATS` (EN/ES). Use Amazon search links only, never made-up product URLs.
- Tax dates live in `TAX_DUE`; add the next year's dates before Jan 2028.
- Next: Miles tab (odometer log, deduction estimate, CSV export, Stride CSV import), GPS Fund meter. Owner approves the plan before it's built.

## Look (approved Dec 12)
- Night theme from the v4 Founding Driver card: navy starry sky, gold (#f2bd4b) primary, teal (#3dd1c1) selections/positive, orange (#ff8a1f) pin and warnings. No bright green, no red. Font Poppins. Theme block is at the end of the CSS (`OnTheGoGo night theme`). hero.jpg is the approved card art without text.
