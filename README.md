# celtas_son_gallegos

Age of Empires II **HD** (2013) mod that makes the Celts more *galegos*, with millennial humour and
cheap pop culture: GADIS markets, the Cathedral of Santiago, hórreos, the walls of Lugo with cows,
King Feijoo, percebeiros, narcolanchas, Vigo's Christmas lights and more.

**Only the Celts change.** Britons, Franks, Spanish and every other civ stay exactly as they were.

Steam Workshop item: 3391782739.

## Install / uninstall

Close the game, then double-click **`install_mod.bat`**. A menu opens:

1. **Install / update.** Before any game file is overwritten, the original is copied to
   `backup_original\` (only the first time, so the backup always holds the untouched original).
2. **Uninstall.** Puts every original file back and removes files the mod added.
   `uninstall_mod.bat` does the same thing directly.
3. **Status.** Shows which mod files are installed, outdated or missing.
4. **Open SLP Studio.**
5. **Change game folder.**
6. **Desktop shortcut.** Creates a shortcut that installs the mod.
7. **Steam launch option.** Shows the line to paste into Steam so the mod installs itself every
   time you start the game: right-click the game in Steam → Properties → Launch options, and paste
   the path to `install_mod.bat` followed by `auto %command%`. It installs quietly, then starts the
   game.

The game folder is found automatically through Steam. If that fails, the installer asks for the
path once and remembers it in `tools\game_path.txt`.

Why copying and not just Steam Workshop? The game preloads its data (unit sounds especially) before
mods are applied, so workshop mods don't take effect. Overwriting the files is the only way that
works, and the backup makes it safe.

After installing, start a new game with the **Celts** to see the changes.

## What the mod changes (Celts only)

### Buildings

| Celt building | Change | Sprite |
|---|---|---|
| Market (Feudal / Castle / Imperial) | GADIS sign, empanadas, pulpo á feira plates, copper pulpo pot | `30001` / `30002` / `30003.slp` |
| Wonder | Orquesta Panorama night: the unfolded stage truck with a huge LED screen saying ORQUESTA PANORAMA, truss full of coloured spotlights, speaker stacks, the band on stage, the verbena crowd under strings of festival bulbs and the PANORAMA trucks parked behind Plays the "¡maravilla!" clip when clicked and when it is finished | `30185.slp`, `sounds\30010.wav` |
| Monastery (all ages) | Cathedral of Santiago: twin Obradoiro towers, scallop shell, baroque dome, golden granite (the old wonder art, scaled to the monastery size) | `30181.slp` |
| House (all ages) | Hórreo next to the house | `30011` / `30012` / `30013.slp` |
| Stone / Fortified Wall | Muralla de Lugo: flat-topped wall of layered grey-brown slate with a round *cubo* on every segment. The corner and end towers have grass on top with a rubia gallega cow grazing; on fortified walls the cow wears a black *boina* | `30021` / `30022.slp` |
| Gates (all directions, open and closed, stone and fortified) | Lugo gate: a piece of the same slate wall with a round arch of slate voussoirs, wooden doors when closed and the open vault when open, between two slate *cubos* identical to the wall towers. No flags | `30131`–`30158.slp` |
| Barracks (all ages) | Guardia Civil casa-cuartel: cream building with granite plinth and quoins, red tile hip roof, windows with player-colour shutters, green GUARDIA CIVIL sign over the door, Spanish flag, seized bales and white powder in the forecourt. Feudal adds a second floor, a sentry box and a guard with tricornio; Castle/Imperial add the white-and-green patrol car | `30031` / `30032` / `30033.slp` |
| Dock (all ages) | Galician fishing port: big stacks of nasas (black mesh octopus traps with yellow and orange floats), blue crates full of sardines, octopuses hanging to dry on a line, and the Galician flag (white with the blue band) | `30051` / `30052` / `30053.slp` |
| Castle | The normal castle with a party office at street level built into its front wall, like a shop in any Galician town: blue fascia saying POPULARES, white aluminium shop front, glass double door and campaign posters in the windows | `30071.slp` |
| Town Center, houses and castle | Vigo's Christmas lights, after researching *Vigo en Navidad* (see below) | TC `30081`–`30115`, houses `30191`–`30193`, castle `30194.slp` |

### Units

| Celt unit | Change | Sprite |
|---|---|---|
| King → **Feijoo** | Brand-new figure (not the king redrawn): a man in a dark suit, white shirt and player-colour tie, grey hair, glasses and a big nose. Own standing, walking, dying and corpse animations in every direction. Speaks with his own voice line when clicked or ordered | `30061`–`30064.slp`, `sounds\30009.wav` |
| Fishing Ship → **Percebeiros** | Motor boat without sail, two percebeiros in wetsuits and orange vests with their scrapers, cargo full of percebes, player-colour flag | `30041.slp` |
| Fire Ship → **Planeadora** | Black semi-rigid speedboat (inflatable tubes with a player-colour stripe), deck crammed with white taped bales piled into a mountain, blue fuel drums at the bow, a pilot in a hoodie at the console and three big outboard engines | `30121.slp` |
| Fast Fire Ship → **Planeadora de Arousa** | Longer and wider, an even bigger mountain of bales and four outboard engines | `30122.slp` |
| Monk → **Gaiteiro** | Traditional Galician piper: monteira hat with red trim and pompoms, white shirt, black waistcoat, red faixa, black breeches, white stockings, and the gaita (bag in player colour, drone with red tassel, chanter in both hands). Plays while standing and walking, plays hard when converting, carries the relic in his arms. His own gaita sound replaces the monk chant and the 'wololo' (when clicked, ordered and converting) | `30201`–`30207.slp`, `sounds\30008.wav` |
| Trebuchet | When set up, a pulpo chiringuito appears beside it: straw roof on four poles, counter in player colour, copper pot of octopus with steam, the pulpeira with her red headscarf and plates of pulpo á feira. It throws spinning octopuses instead of stones | `30211`–`30213`, `30215.slp` |
| Woad Raider → **Hurzos** | Unique unit. A huge shirtless bruiser in player-colour shorts with a gold chain and a HURZOS tattoo on his right arm; fights with his fists. Costs 120 food and only 5 gold (normally 65 food, 25 gold). Very slow (speed 0.55, slower than a villager) but very strong: 170 HP / 26 attack, 10 against buildings. Speaks with his own two voice lines when clicked or ordered | `30161`–`30165.slp`, `sounds\30006`–`30007.wav` |
| Elite Woad Raider → **Hurzos de élite** | The evolution: bigger belly, thicker arms and a big ginger cat sitting on his left shoulder. 280 HP / 42 attack, 18 against buildings, same slow speed and voices | `30171`–`30174.slp` |
| Villagers (men and women) | Say "pues yo estaba cagando" on about 1 in 5 clicks; the normal Celt voices play the rest of the time | `sounds\30001.wav` |
| Villagers (economy) | Cost **75 food** instead of 50, but gather food faster: farmers, hunters, foragers and shepherds **1.5x**, fishermen on the shore and fishing boats (Percebeiros) **2.5x**. Technologies still add their bonuses on top | data only |
| Gates | Custom opening sound (Celt gates only; other civs keep the normal one) | `sounds\30002.wav` |
| Burning buildings and ships | Custom fire sounds (Celt fires only; other civs keep the normal fire) | `sounds\30003`–`30005.wav` |

### New technology: Vigo en Navidad

Researched at the Town Center (Feudal Age, 400 gold, 45 s), with its own Christmas-tree icon.

- Switches on Vigo's Christmas lights on the Town Center (bulbs on every eave and ridge, garlands,
  light curtains and the giant tree), on every house (garlands, light curtains and a star on the
  chimney) and on the castle (big garlands across the walls and the tower, star on top).
  The lights stay on after aging up.
- Commerce +20%: Trade Carts and Trade Cogs +20% speed, market fee -20%.

Names and tooltips are in Spanish and English.

## Tools

| Tool | What it does |
|---|---|
| `tools\run_slp_studio.bat` | **SLP Studio**: browse all game graphics or the mod's, play animations in any player colour, export frames to PNG, edit a frame in Paint and re-import it, build a new SLP from a folder of PNGs, set hotspots, and save into the mod. It never writes into the game folder. |
| `tools\slp.py` | Python library to read and write SLP 2.0N sprites (used by SLP Studio). |
| `tools\celt_patch.py` | Builds the patched data files (`resources\_common\dat\`) from the ORIGINAL ones: points the Celts at the new sprites, renames units, adds the voice lines and the Vigo technology. |
| `tools\celt_graphics.json` | The list of Celt changes `celt_patch.py` applies (sprites, names, voices, Vigo tech settings). |
| `tools\dat57.py` | Reader for the HD data files (graphics, units, civs, technologies, effects, sounds). |
| `tools\vigo_tech.py` | Adds the *Vigo en Navidad* technology and the lit Town Center pieces. |
| `tools\sound_patch.py` | Adds Celt-only voice lines to existing unit sounds. |
| `tools\strings_patch.py` + `tools\celt_strings.json` | Adds the mod's names and tooltips to the Spanish and English text files. |
| `tools\installer.ps1` | The installer logic behind `install_mod.bat`. |
| `tools\test_installer.bat` | Self-test of the installer on a fake game folder (never touches the real game). |

SLP Studio and the patch scripts need Python 3 (python.org). Pillow is installed automatically the
first time SLP Studio runs.

**Editing in Paint:** magenta `255,0,255` = transparent, purple `128,0,128` = shadow, and the
player-1 blue shades become player colour.

## How it works

Most Celt buildings and units share their sprites with the Britons, French and Spanish, so the new
art uses **new sprite numbers (30001+)**, and the patched data files point *only the Celts* at
them. `celt_patch.py` checks that every other civ is unchanged before it writes anything.

### Adding another change

1. Open **SLP Studio**, find the original sprite, export it, edit it, and save it into the mod as a
   new number (e.g. `30131.slp`).
2. Add the unit or building to `tools\celt_graphics.json` (unit id and new sprite number).
3. New names or tooltips go in `tools\celt_strings.json`. Text ids must be unused and **below
   32768** (the game can't read higher ones and shows internal names instead). A button's tooltip
   is its text id + 20000.
4. New voice lines: save a 16-bit mono 16000 Hz wav as `resources\_common\drs\sounds\<number>.wav`
   (the game finds sounds by number, not by name) and add an entry to `voices` in
   `celt_graphics.json`. `chance` is the percentage of clicks that play it.
5. Run `python tools\celt_patch.py` and `python tools\strings_patch.py`. They read the ORIGINAL
   files (from `backup_original` if the mod is installed, otherwise from the game) and write the
   patched ones into the repo.
6. Run `install_mod.bat`.

Patched data files make the game differ from unmodded players, so play multiplayer only with
people who have the same mod.

## Publishing an update to Steam Workshop

Use the game's own mod uploader. The Workshop description is in `_publish-info.txt`; keep it short
(about 250 characters), because the uploader cuts off anything longer.

`publicar_en_steam.bat` is an alternative that uploads with SteamCMD, Valve's command-line tool
(download it from https://developer.valvesoftware.com/wiki/SteamCMD and unzip it to
`C:\steamcmd`). You type your Steam password and Steam Guard code into SteamCMD yourself.

## Notes

- The first GADIS market drawing (made for the Central European market by mistake) is kept in
  `art\2275_gadis_market_central_european.slp`. It is not installed, so Goths, Teutons, Vikings
  and Huns keep their normal market.
- If the old Workshop version and the local copy in `mods\` are both enabled in the game, disable
  one of them.

Made by Javi el fodechincho
