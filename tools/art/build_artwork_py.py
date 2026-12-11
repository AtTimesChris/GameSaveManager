"""Writes artwork.py: the pictures (base64) plus the code that puts them in place."""
import base64, sys
from pathlib import Path
here = Path(__file__).resolve().parent
target = Path(sys.argv[1])
pics = {name: base64.b64encode((here / f"{name}.png").read_bytes()).decode("ascii") for name in
        ("icon", "cover", "wide", "hero", "logo")}
lines = []
for name, data in pics.items():
    chunks = [data[i:i + 120] for i in range(0, len(data), 120)]
    lines.append(f'    "{name}": (\n' + "\n".join(f'        "{c}"' for c in chunks) + "\n    ),")
PICTURES = "PICTURES = {\n" + "\n".join(lines) + "\n}\n"

CODE = r'''"""
artwork.py - the Game Save Manager pictures and where they go (14.8.14).
    python savemanager.py artwork          icon + Steam library pictures for the Game Save Manager shortcut,
                                            and a desktop / Start-menu shortcut with the icon on this device
The pictures are kept in this file and unpacked into the art/ folder next to the program when needed (a program
package can only carry files, not folders, for the versions that install it). Called as  module.run(sm, ...).
"""
import base64
import os
import struct
import subprocess
import sys
import zlib
from pathlib import Path

NAMES = {"icon": "icon.png", "cover": "cover.png", "wide": "wide.png", "hero": "hero.png", "logo": "logo.png"}
# Steam's grid folder names for a non-Steam shortcut with this appid
GRID = {"cover": "{appid}p.png", "wide": "{appid}.png", "hero": "{appid}_hero.png", "logo": "{appid}_logo.png",
        "icon": "{appid}_icon.png"}
SHORTCUT_NAME = "Game Save Manager"


def picture(name):
    return base64.b64decode("".join(PICTURES[name]))


def ico_from_png(png):
    """A Windows .ico holding one 256x256 PNG (Windows Vista and newer read PNG inside .ico)."""
    header = struct.pack("<HHH", 0, 1, 1)
    entry = struct.pack("<BBBBHHII", 0, 0, 0, 0, 1, 32, len(png), 6 + 16)
    return header + entry + png


def unpack(sm):
    """Writes the pictures into <program>/art/ (only when missing or different). Returns {name: path}."""
    folder = Path(sm.SCRIPT_DIR) / "art"
    folder.mkdir(parents=True, exist_ok=True)
    paths = {}

    for key, file_name in NAMES.items():
        data = picture(key)
        path = folder / file_name

        if not path.is_file() or path.read_bytes() != data:
            path.write_bytes(data)

        paths[key] = path

    ico = folder / "icon.ico"
    data = ico_from_png(picture("icon"))

    if not ico.is_file() or ico.read_bytes() != data:
        ico.write_bytes(data)

    paths["ico"] = ico
    return paths


def legacy_appid(exe, name):
    """The id Steam gives a non-Steam shortcut (also its grid file name) when shortcuts.vdf holds none."""
    return zlib.crc32((exe + name).encode("utf-8")) | 0x80000000


def is_manager_shortcut(exe, options):
    """A shortcut that opens Game Save Manager itself (its menu), not a game started through it."""
    text = f"{exe} {options}".lower()
    return ("gamesavemanager" in text.replace(" ", "") or "savemanager.py" in text) and " launch " not in f" {text} "


def program_command(sm, platform):
    """(Exe, StartDir, LaunchOptions) for a new Game Save Manager shortcut on this device."""
    folder = Path(sm.SCRIPT_DIR)

    if platform == "Windows":
        return f'"{folder / "GameSaveManager.bat"}"', f'"{folder}"', ""

    return f'"{folder / "GameSaveManager.sh"}"', f'"{folder}"', ""


def steam_pictures(sm, config, platform, steamsetup, files=None, yes=False):
    """
    Puts the pictures on every Game Save Manager shortcut in Steam (grid folder), sets its icon, and adds the shortcut
    when there is none. Grid pictures can be written while Steam runs (Steam shows them after it restarts); the icon
    and a new shortcut need Steam closed for a moment (desktop mode only, like Steam setup).
    """
    paths = unpack(sm)
    vdfs = files if files is not None else steamsetup.shortcut_files(sm, platform)

    if not vdfs:
        print("No Steam shortcuts file found on this device (is Steam installed and started once?).")
        return 1

    icon = str(paths["ico"] if platform == "Windows" else paths["icon"])
    plan = []

    for vdf in vdfs:
        root = steamsetup.parse_vdf(Path(vdf).read_bytes())
        _, shortcuts = steamsetup.field(root, "shortcuts")
        entries = shortcuts[2] if shortcuts else []
        found = []

        for index, entry in enumerate(entries):
            fields = entry[2]
            exe, options = steamsetup.get_text(fields, "Exe"), steamsetup.get_text(fields, "LaunchOptions")

            if is_manager_shortcut(exe, options):
                _, item = steamsetup.field(fields, "appid")
                appid = (item[2] & 0xFFFFFFFF) if item and item[0] == 0x02 else legacy_appid(exe, steamsetup.get_text(fields, "AppName"))
                found.append((index, appid, steamsetup.get_text(fields, "AppName")))

        plan.append((vdf, root, found))

    for vdf, _, found in plan:
        names = ", ".join(f"'{name}'" for _, _, name in found) or "none yet - one will be added"
        print(f"  Steam user {Path(vdf).parent.parent.name}: Game Save Manager shortcut(s): {names}")

    if not yes and sm.ask("Put the Game Save Manager pictures and icon on these in Steam? "
                          "(Steam is closed and started again if it needs to be) [y/N]: ").strip().lower() != "y":
        print("Nothing was changed.")
        return 1

    need_vdf = any(not found for _, _, found in plan) or any(found for _, _, found in plan)
    gaming = steamsetup.steam_running(platform) and steamsetup.in_gaming_mode(platform)

    def write_all():
        for vdf, root, found in plan:
            _, shortcuts = steamsetup.field(root, "shortcuts")

            if not found and not gaming:
                exe, start, options = program_command(sm, platform)
                appid = legacy_appid(exe, SHORTCUT_NAME)
                signed = appid - (1 << 32) if appid >= (1 << 31) else appid
                number = str(len(shortcuts[2]))
                shortcuts[2].append((0x00, number, [
                    (0x02, "appid", appid & 0xFFFFFFFF), (0x01, "AppName", SHORTCUT_NAME), (0x01, "Exe", exe),
                    (0x01, "StartDir", start), (0x01, "icon", icon), (0x01, "ShortcutPath", ""),
                    (0x01, "LaunchOptions", options), (0x02, "IsHidden", 0), (0x02, "AllowDesktopConfig", 1),
                    (0x02, "AllowOverlay", 1), (0x02, "OpenVR", 0), (0x02, "Devkit", 0), (0x01, "DevkitGameID", ""),
                    (0x02, "DevkitOverrideAppID", 0), (0x02, "LastPlayTime", 0), (0x01, "FlatpakAppID", ""),
                    (0x00, "tags", [])]))
                found.append((len(shortcuts[2]) - 1, appid, SHORTCUT_NAME))
                print(f"  Added the shortcut '{SHORTCUT_NAME}' ({signed}).")
            elif not gaming:
                for index, _, _ in found:
                    steamsetup.set_text(shortcuts[2][index][2], "icon", icon)

            grid = Path(vdf).parent / "grid"
            grid.mkdir(parents=True, exist_ok=True)

            for _, appid, name in found:
                for key, pattern in GRID.items():
                    (grid / pattern.format(appid=appid)).write_bytes(picture(key))

                print(f"  Pictures written for '{name}' in {grid}")

            if not gaming:
                backup = steamsetup.backup_shortcuts(sm, vdf, "before-artwork")
                temp = str(vdf) + ".tmp"
                Path(temp).write_bytes(steamsetup.dump_vdf(root))
                os.replace(temp, vdf)
                print(f"  Saved {vdf} (backup: {backup})")

        return 0

    if gaming:
        print("Gaming mode: only the pictures are written (the icon and a new shortcut need Desktop mode).")
        result = write_all()
        print("Restart Steam (or the Deck) to see them.")
        return result

    return steamsetup.with_steam_closed(sm, platform, write_all) if need_vdf else write_all()


def windows_shortcuts(sm, paths):
    """Desktop and Start-menu shortcuts to GameSaveManager.bat with the icon (PowerShell's WScript.Shell)."""
    folder = Path(sm.SCRIPT_DIR)
    places = [Path(os.environ.get("USERPROFILE", str(Path.home()))) / "Desktop",
              Path(os.environ.get("APPDATA", "")) / "Microsoft" / "Windows" / "Start Menu" / "Programs"]
    made = []

    for place in places:
        if not place.is_dir():
            continue

        link = place / f"{SHORTCUT_NAME}.lnk"
        quote = lambda value: str(value).replace("'", "''")
        script = (f"$s = (New-Object -ComObject WScript.Shell).CreateShortcut('{quote(link)}'); "
                  f"$s.TargetPath = '{quote(folder / 'GameSaveManager.bat')}'; $s.WorkingDirectory = '{quote(folder)}'; "
                  f"$s.IconLocation = '{quote(paths['ico'])},0'; $s.Description = 'Game Save Manager'; $s.Save()")
        subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", script],
                       capture_output=True, timeout=30)

        if link.is_file():
            made.append(str(link))

    return made


def run(sm, config, platform, args=None):
    yes = bool(getattr(args, "yes", False))
    paths = unpack(sm)
    print(f"\nPictures ready in {paths['icon'].parent}")
    what = getattr(args, "what", None) or "all"

    if what in ("all", "desktop"):
        if platform == "Windows":
            if yes or sm.ask("Make a desktop and Start-menu shortcut with the icon? [Y/n]: ").strip().lower() != "n":
                made = windows_shortcuts(sm, paths)
                print("  Made: " + (", ".join(made) if made else "none (PowerShell could not make them)"))
        else:
            sm.cmd_desktopicon(None, config, platform)

    if what in ("all", "steam"):
        sys.path.insert(0, str(sm.SCRIPT_DIR))
        import steamsetup
        return steam_pictures(sm, config, platform, steamsetup, yes=yes)

    return 0
'''
target.write_text(CODE.replace("NAMES = {", PICTURES + "\n\nNAMES = {", 1), encoding="utf-8")
print("wrote", target, target.stat().st_size)
