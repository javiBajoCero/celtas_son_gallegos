# celtas_son_gallegos

Age of Empires II **HD** (2013) mod that makes the Celts more *gallegos*: GADIS markets, Galician
taunts, music and menu art.

## Install / uninstall

Double-click **`install_mod.bat`**. A menu opens:

1. **Install / update.** Before any game file is overwritten, the original is copied to
   `backup_original\` (only the first time, so the backup always holds the untouched original).
2. **Uninstall.** Puts every original file back and removes files the mod added.
   `uninstall_mod.bat` does the same thing directly.
3. **Status.** Shows which mod files are installed, outdated or missing.
4. **Open SLP Studio.**
5. **Change game folder.**

The game folder is found automatically through Steam. If that fails, the installer asks for the
path once and remembers it in `tools\game_path.txt`. Close the game before installing.

Why copying and not Steam Workshop? The game preloads its data (unit sounds especially) before
mods are applied, so workshop mods don't take effect. Overwriting the files is the only way that
works, and the backup makes it safe.

## Publishing an update to Steam Workshop

Double-click **`publicar_en_steam.bat`**. It copies only what players need (no `.git`, no backups)
and uploads it as an update of the existing item 3391782739 using SteamCMD, Valve's official
command-line tool. You type your Steam password and Steam Guard code into SteamCMD yourself.
The first time, download SteamCMD from https://developer.valvesoftware.com/wiki/SteamCMD and unzip
it to `C:\steamcmd`.

## Tools

| Tool | What it does |
|---|---|
| `tools\run_slp_studio.bat` | **SLP Studio**: browse all game graphics (`resources\_common\drs\graphics`) or the mod's, play animations in any player colour, export frames to PNG, edit a frame in Paint and re-import it, build a new SLP from a folder of PNGs, set hotspots, and save into the mod. It never writes into the game folder. |
| `tools\slp.py` | Python library to read and write SLP 2.0N sprites (used by SLP Studio). |
| `tools\installer.ps1` | The installer logic behind `install_mod.bat`. |

SLP Studio needs Python 3 (python.org). Pillow is installed automatically the first time.

**Editing in Paint:** magenta `255,0,255` = transparent, purple `128,0,128` = shadow, and the
player-1 blue shades become player colour.

## What the mod changes (Celts only)

| Celt building | Change | Sprite |
|---|---|---|
| Market (Feudal / Castle / Imperial) | GADIS sign, empanadas, pulpo á feira plates, copper pulpo pot | `30001` / `30002` / `30003.slp` |
| Wonder | Cathedral of Santiago: twin Obradoiro towers, scallop shell, baroque dome, golden granite | `3538.slp` (Celt-only sprite) |
| House (all ages) | Hórreo next to the house | `30011` / `30012` / `30013.slp` |
| Barracks (all ages) | "GUARDIA CIVIL" plaque, seized bales and a little pile of white powder at the entrance | `30031` / `30032` / `30033.slp` |
| Dock (all ages) | Piles of nasas (octopus pots: black mesh, yellow floats) and a few loose octopuses on the boards | `30051` / `30052` / `30053.slp` (only the building piece of the dock is swapped) |
| Fishing Ship → **Percebeiro** | Motor boat without sail, two percebeiros in wetsuits and orange vests with their scrapers, cargo full of percebes, player-colour flag. Renamed *Percebeiro* (Spanish and English texts) | `30041.slp` |
| King → **Feijoo** | Renamed *Feijoo*, 1.5x bigger, dark suit, white shirt, tie in player colour, grey hair and glasses (all animations) | `30061`–`30064.slp` |
| Castle | Sede del PP de Galicia: big "PP DE GALICIA" plaque, "SEDE" plaque and a white/blue flag on the tower | `30071.slp` |
| Town Center → research **Vigo en Navidad** | New Celt-only technology at the Town Center (Feudal Age, 400 gold, 45 s). It switches on Vigo's Christmas lights (bulbs on every eave and ridge, garlands, light curtains and the giant tree) and gives commerce +20%: Trade Carts and Trade Cogs +20% speed, market fee -20%. The lights stay on after aging up. | `30091`–`30115.slp`, `tools\vigo_tech.py` |
| Stone / Fortified Wall | Walls of Lugo: dark slate, round towers (*cubos*), and a rubia gallega cow on some segments (random) | `30021` / `30022.slp` |

Because most Celt buildings share their sprites with the Britons, French and Spanish, the new
art uses **new sprite numbers (30001+)**, and the patched data files in `resources\_common\dat\`
point *only the Celts* at them. Other civs are untouched.

### Adding another Celt building

1. Open **SLP Studio**, find the original sprite (the IDs are listed by `tools\celt_patch.py`),
   export it, edit it, and save it into the mod as a new number (e.g. `30021.slp`).
2. Add the building to `tools\celt_graphics.json` (unit id and new sprite number).
3. Run `python tools\celt_patch.py`. It reads the ORIGINAL data files (from `backup_original`
   if the mod is installed, otherwise from the game) and writes the patched ones into the repo.
4. Run `install_mod.bat`.

Note: patched data files make the game differ from unmodded players, so play multiplayer only with
people who have the same mod.

## Notes

- Celt villagers (men and women) say "pues yo estaba cagando" on about 1 in 5 clicks. The audio is
  `resources\_common\drs\sounds\30001.wav`: the game finds sounds by number, not by name. The
  chance is set in the `voices` section of `tools\celt_graphics.json`. To add another voice line,
  save it as a 16-bit mono 16000 Hz wav with a free number and add an entry there.
- The Central European market (`2275.slp`) is no longer part of the mod, so Goths, Teutons,
  Vikings and Huns keep their normal market. The first GADIS market drawing is kept in
  `art\2275_gadis_market_central_european.slp`.

Made by Javi el fodechincho
