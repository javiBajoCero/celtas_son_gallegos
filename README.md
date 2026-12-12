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

## Tools

| Tool | What it does |
|---|---|
| `tools\run_slp_studio.bat` | **SLP Studio**: browse all game graphics (`resources\_common\drs\graphics`) or the mod's, play animations in any player colour, export frames to PNG, edit a frame in Paint and re-import it, build a new SLP from a folder of PNGs, set hotspots, and save into the mod. It never writes into the game folder. |
| `tools\slp.py` | Python library to read and write SLP 2.0N sprites (used by SLP Studio). |
| `tools\installer.ps1` | The installer logic behind `install_mod.bat`. |

SLP Studio needs Python 3 (python.org). Pillow is installed automatically the first time.

**Editing in Paint:** magenta `255,0,255` = transparent, purple `128,0,128` = shadow, and the
player-1 blue shades become player colour.

## Notes

- Graphics are shared by architecture set. `2275.slp` (the GADIS market) is the Western European
  market, so it currently appears for Britons, Franks, Goths, Teutons and Vikings as well as the
  Celts. A Celt-only change requires editing the game's data file (`empires2_x1_p1.dat`) so that
  only the Celts point to new graphic and sound IDs. This is planned.
- `resources\_common\drs\sounds\puesyoestabacagando.wav` is never loaded by the game, because sound
  files must be named after a sound ID (e.g. `5322.wav`).

Made by Javi el fodechincho
