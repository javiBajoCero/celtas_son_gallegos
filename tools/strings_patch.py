"""
strings_patch.py - add the mod's own game texts (celt_strings.json) to the language files.

Reads the ORIGINAL key-value-strings-utf8.txt of each language (from backup_original when the
mod is installed, otherwise from the game), adds/replaces the ids from celt_strings.json and
writes the result into this repo: resources/<lang>/strings/key-value/key-value-strings-utf8.txt

Run:  python strings_patch.py            or   python strings_patch.py "path\\to\\Age2HD"
"""
import json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
TOOLS = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.dirname(TOOLS)
REL = os.path.join('strings', 'key-value', 'key-value-strings-utf8.txt')

def main():
    game = sys.argv[1] if len(sys.argv) > 1 else None
    if not game:
        from slp_studio import find_game_folder
        game = find_game_folder()
    cfg = json.load(open(os.path.join(TOOLS, 'celt_strings.json'), encoding='utf-8'))
    for lang, entries in cfg.items():
        if lang.startswith('_'):
            continue
        backup = os.path.join(REPO, 'backup_original', 'resources', lang, REL)
        src = backup if os.path.isfile(backup) else os.path.join(game, 'resources', lang, REL)
        text = open(src, encoding='utf-8', newline='').read()
        nl = '\r\n' if '\r\n' in text else '\n'
        for sid, value in entries.items():
            line = f'{sid} "{value}"'
            pat = re.compile(rf'^{sid} ".*"$', re.M)
            if pat.search(text):
                text = pat.sub(lambda m: line, text)
            else:
                if not text.endswith(nl):
                    text += nl
                text += line + nl
        out = os.path.join(REPO, 'resources', lang, REL)
        os.makedirs(os.path.dirname(out), exist_ok=True)
        open(out, 'w', encoding='utf-8', newline='').write(text)
        print(f'{lang}: {len(entries)} texts -> {out}')

if __name__ == '__main__':
    main()
