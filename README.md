# Honkai: Star Rail Currency Wars bot

Plays the Overclock mode of Currency Wars, on the difficulty set in `config.json`, to finish the missions that give Stellar Jade.
It runs locally: it takes screenshots, reads them with Windows OCR and image matching, and sends ordinary mouse input.
Built for the Indonesian UI at 2560x1600 fullscreen on Windows, Python 3.12.

## Run

1. Start the click driver (Windows asks for administrator rights, because the game runs elevated):
   `.\start_driver.cmd`. It is ready when `driver.log` shows `READY admin=True dry_run=False`. It stops after 150 minutes.
2. Start the bot: `python -u bot.py --minutes 120`
3. Keep the game in front. The bot waits while another window is in front. **F12 is the emergency stop.**

`bot.py` can be restarted at any time without restarting the driver. Run only one driver and one bot at a time.

## Files

| File | Purpose |
| --- | --- |
| `driver.py` | Elevated process that performs the clicks listed in `commands.jsonl` |
| `bot.py` | Main loop: screenshot, read (`View`), decide, send clicks; logs to `bot.log`, frames to `shots/` |
| `reader.py`, `ocr.py` | Names the current screen, reads numbers and text |
| `brain.py` | All decisions: shop, savings, team, items, cards |
| `synergy.py` | Bond thresholds and how well characters work together (the weights are estimates) |
| `units.py`, `cards.py`, `items.py` | Characters, card ratings, item recognition and recipes |
| `config.json` | Target bonds, level goals, savings, refresh limits |
| `apply_guide.py` | Finds a strategy in the in-game guide and applies it |
| `now.py`, `act.py`, `watch.sh` | Show the current screen, do one action, wait for the end or a stall |

`act.py` and `recorder.py` need `libs/` on `PYTHONPATH`.

## Tests

`test_hp_card.py`, `test_armor.py`, `test_dear.py`, `test_locked.py`, `test_difficulty.py`, `test_waiting.py`, `test_bonus.py`,
`test_cards.py`, `test_glow.py`, `test_talk.py`, `test_short_team.py`, `test_advice.py`, `test_last_round.py`, `test_round.py`,
`test_seed.py`, `test_faces.py`, `test_sim.py`, `test_bag.py`, `test_items.py`, `test_saving.py`, `test_synergy.py`, `test_numbers.py`, `test_brain.py` (30 simulated
matches), `test_sequence.py a` and `test_sequence.py b` (recorded match), `replay.py` (must never click on `unknown` or
`battle`). They need the recordings in `fixtures/`, `captures/` and `shots/`. These folders and `recs/` show the account UID, so
they are not in the repository; the bot fills `recs/` again while it plays. Windows OCR cannot run in several threads
of one process; use separate processes.

## Rules

- Screenshots and mouse input only: no memory reading, injection, game file changes or anti-cheat evasion.
- Never click on an unknown screen or during a battle.
- Never buy anything with real money or change account settings, and never buy items paid with team HP.
- Do not save coins for interest (user decision of 2026-12-27); see `save_tiers` below.
- The game's terms of service forbid automation. The account risk is the owner's.

## Current state (2026-12-27)

- Last live match (2026-12-27, 16:30): won on Perunggu 1 with 67 HP and all 7 Taman Monster members.
  The bot was stopped and fixed several times during the match; a full match without help is not proven yet.
- `difficulty` counts steps from the bottom of the list: 1-3 are Besi Hitam 1-3, 4-6 are Perunggu 1-3. A higher rank
  needs its name in `RANKS` (`brain.py`).
- The goal comp is applied in the in-game guide by hand before a match; the bot does not do this yet.
- Added during that match:
  - refreshing stops while the coins left would not pay the dearest missing member (`gap_price`)
  - a missing member that is too dear is kept with the shop lock; the bot sells reserves and returns for it
  - a Plot Armor that sends its wearer away is never chosen, and armor goes to comp members before stand-ins
  - a card paid with team HP is rated 0 ("Pertukaran Tidak Setara" turned 100 HP into 19); not yet used in a live match
  - characters with an hourglass on the bench are locked and are not counted as team members
- Added during the live match of 2026-12-27 (user rules):
  - stage 1 fills every place first, with outsiders if needed (`fill_first_until`), before EXP is bought
  - strategies and environments for another comp are rated 0, for the goal comp 10; free refreshes are used
  - items are only given to members of the goal comp
  - after a drag the board is read again while the bond glow hides a portrait
- Added before that match:
  - members of the goal bonds are fielded first; free places are filled with others in every stage, who leave when a
    member arrives (`only_comp_from` and `fill_first_until` at [9, 9] mean: never leave places empty)
  - basic item parts are combined in the item list first, the finished item goes to the member it is advised for
  - stars are read from the board; copies of the main damage dealers (`core`) are bought up to two stars first
  - while members are missing, coins go to searching instead of other copies (measured in `HASIL.md`)
  - items follow the game's own "Rekomendasi" panel; it is opened once per character and kept in `recs/`
  - the round is counted up on the result screen, because the shop does not show it
- Saving is off (`save_tiers` [0]): twelve recorded rounds left with 20-32 coins paid no interest. [20] switches it on.
- The simulator (`sim.py`) guesses the strength of the enemies, so its win rates say nothing certain about higher difficulties.
- Known gaps: the Trailblaze shop is not used; the paid refresh of Plot Armor cards is not used.
- `frozen_*/` are copies of the bot that measurements refer to; `old2/` holds earlier versions.
