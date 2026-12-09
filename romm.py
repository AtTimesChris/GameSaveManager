#!/usr/bin/env python3
"""
RomM link for Game Save Manager (14.8.1): keeps single-file emulator saves in step with a RomM server, both ways.

    python savemanager.py romm pair              connect: the server's address and the pairing code RomM shows (7PR2-3TF6)
    python savemanager.py romm status            is the server reachable, is the token accepted, what is linked
    python savemanager.py romm link "<game>"     choose the ROM in RomM that a game's save belongs to
    python savemanager.py romm unlink "<game>"
    python savemanager.py romm list              the links and what a sync would do (changes nothing)
    python savemanager.py romm sync [--yes]      send newer saves to RomM and fetch newer ones from it

How it decides (the same idea as the NAS sync): for every linked game it remembers the fingerprint (MD5) of the save
both sides last agreed on. Only this device changed -> the save is sent to RomM. Only RomM changed -> it is fetched;
the save here is backed up first with the normal backup, so it stays in Versions. Both changed -> you are asked
(with --yes it is only listed). Nothing is ever deleted on either side.

Everything is in RomM.json next to the program: the address, the token and the links. That file stays on this device:
it is never shared through the NAS, never copied to the settings backup and never uploaded to GitHub.
Checked against RomM 5.4.1 (the calls are in docs/ROMM_PLAN.md). Python standard library only.
"""
import hashlib
import json
import os
import re
import urllib.error
import urllib.parse
import urllib.request
import uuid
from pathlib import Path

FILE = "RomM.json"
SLOT = "GameSaveManager"               # the slot name this program's saves use in RomM
TIMEOUT = 20


class RommError(Exception):
    pass


def config_path(sm):
    return Path(sm.SCRIPT_DIR) / FILE


def load(sm):
    try:
        with open(config_path(sm), "r", encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, ValueError):
        data = {}

    data.setdefault("address", "")
    data.setdefault("token", "")
    data.setdefault("links", {})
    data.setdefault("base", {})
    return data


def save(sm, data):
    sm.write_json_atomic(config_path(sm), data, ensure_ascii=False)


class Api:
    """The few RomM calls this link needs. Raises RommError with a plain sentence when something goes wrong."""

    def __init__(self, address, token=""):
        self.address = str(address).rstrip("/")
        self.token = token

    def call(self, method, path, query=None, body=None, files=None, raw=False):
        url = self.address + path

        if query:
            url += "?" + urllib.parse.urlencode({k: v for k, v in query.items() if v is not None})

        headers = {"Accept": "application/json"}
        data = None

        if self.token:
            headers["Authorization"] = "Bearer " + self.token

        if files:
            boundary = "----gsm" + uuid.uuid4().hex
            parts = []

            for field, (file_name, content) in files.items():
                parts.append(("--" + boundary + "\r\n" + f'Content-Disposition: form-data; name="{field}"; filename="{file_name}"\r\n'
                              + "Content-Type: application/octet-stream\r\n\r\n").encode("utf-8") + content + b"\r\n")

            data = b"".join(parts) + ("--" + boundary + "--\r\n").encode("utf-8")
            headers["Content-Type"] = "multipart/form-data; boundary=" + boundary
        elif body is not None:
            data = json.dumps(body).encode("utf-8")
            headers["Content-Type"] = "application/json"

        request = urllib.request.Request(url, data=data, method=method, headers=headers)

        try:
            with urllib.request.urlopen(request, timeout=TIMEOUT) as response:
                content = response.read()
        except urllib.error.HTTPError as error:
            detail = ""

            try:
                detail = json.loads(error.read().decode("utf-8", "replace")).get("detail", "")
            except (ValueError, AttributeError):
                pass

            if error.code in (401, 403):
                raise RommError(f"RomM refused the token ({error.code} {detail}). Pair again: romm pair") from None

            raise RommError(f"RomM answered {error.code} to {method} {path} {detail}".strip()) from None
        except (urllib.error.URLError, OSError, ValueError) as error:
            raise RommError(f"RomM is not reachable at {self.address} ({getattr(error, 'reason', error)})") from None

        if raw:
            return content

        try:
            return json.loads(content.decode("utf-8")) if content else None
        except ValueError:
            raise RommError(f"RomM's answer to {method} {path} was not understood") from None


def pairing_code_forms(typed):
    """'7pr2 3tf6' / '7PR2-3TF6' / '7PR23TF6' -> ['7PR2-3TF6', '7PR23TF6'] (the forms worth trying, as RomM shows it first)."""
    plain = re.sub(r"[^0-9A-Za-z]", "", str(typed or "")).upper()

    if not plain:
        return []

    forms = []

    if len(plain) == 8:
        forms.append(plain[:4] + "-" + plain[4:])

    forms.append(plain)
    return forms


def md5_of(path):
    digest = hashlib.md5()

    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            digest.update(chunk)

    return digest.hexdigest()


def single_save_file(sm, game, settings, platform):
    """The one file that is this game's save on this device, or (None, why not)."""
    save_set = sm.get_save_set(game, settings, platform)

    if not save_set:
        return None, "no save path on this device"

    exclude = list(settings.get("GlobalExclude", [])) + list(game.get("Exclude", []))
    files = save_set.files(game.get("Include", []), exclude) if save_set.exists() else {}

    if len(files) == 1:
        return next(iter(files.values())), ""

    if not files:
        first = save_set.locations[0][1]

        if not save_set.labelled and (first.suffix and not first.is_dir()):
            return first, ""                         # a single-file save that is not there yet (it can be fetched)

        return None, "no save file here yet"

    return None, f"the save is {len(files)} files (only single-file saves are linked for now)"


def search_name(game_name):
    """'DuckStation - Castlevania - Symphony of the Night (USA)_1' -> 'Castlevania - Symphony of the Night'."""
    name = game_name.split(" - ", 1)[1] if " - " in game_name and game_name.split(" - ", 1)[0] in (
        "DuckStation", "PS2", "Dolphin GC USA", "Dolphin GC EUR", "Switch") else game_name
    name = re.sub(r"_\d+$", "", name)
    return re.sub(r"\s*[\(\[][^\)\]]*[\)\]]", "", name).strip() or game_name


def newest_remote(api, rom_id):
    """This program's save for a ROM in RomM (the newest in our slot), or None."""
    saves = api.call("GET", "/api/saves", {"rom_id": rom_id, "slot": SLOT}) or []
    saves = [s for s in saves if isinstance(s, dict) and not s.get("missing_from_fs")]
    return max(saves, key=lambda s: str(s.get("updated_at", "")), default=None)


def plan_one(sm, api, data, game, settings, platform):
    """What a sync would do for one linked game: (action, text, details). Reads only."""
    name = game["Name"]
    link = data["links"][name]
    path, why = single_save_file(sm, game, settings, platform)

    if path is None:
        return "skip", why, {}

    local = md5_of(path) if path.is_file() else None
    remote = newest_remote(api, link["rom_id"])
    remote_hash = (remote or {}).get("content_hash")

    if remote and not remote_hash:                       # an older upload without a fingerprint: read it to know
        remote_hash = hashlib.md5(api.call("GET", f"/api/saves/{remote['id']}/content", raw=True)).hexdigest()

    base = data["base"].get(name)
    details = {"path": path, "local": local, "remote": remote, "remote_hash": remote_hash}

    if not remote and not local:
        return "nothing", "no save here and none in RomM", details

    if not remote:
        return "upload", "not in RomM yet", details

    if not local:
        return "download", "no save here; RomM has one", details

    if local == remote_hash:
        return "same", "the same on both sides", details

    if base == local:
        return "download", "changed in RomM (this device's save is backed up first)", details

    if base == remote_hash:
        return "upload", "changed on this device", details

    return "conflict", "changed on both sides" if base else "different on both sides and never synced before", details


def do_upload(sm, api, data, game, details):
    path = details["path"]
    api.call("POST", "/api/saves", {"rom_id": data["links"][game["Name"]]["rom_id"], "slot": SLOT, "emulator": "GameSaveManager",
                                    "content_hash": details["local"], "overwrite": "true"},
             files={"saveFile": (path.name, path.read_bytes())})
    data["base"][game["Name"]] = details["local"]
    save(sm, data)
    return "sent to RomM"


def do_download(sm, api, data, game, details, settings, platform, device_name):
    remote, path = details["remote"], details["path"]
    content = api.call("GET", f"/api/saves/{remote['id']}/content", raw=True)

    if not content:
        return "NOT fetched: RomM sent an empty file"

    got = hashlib.md5(content).hexdigest()

    if remote.get("content_hash") and got != remote["content_hash"]:
        return "NOT fetched: the file from RomM does not match its fingerprint"

    if path.is_file():                                   # the save here goes into the normal backups first
        result, _ = sm.post_game_backup(game, settings, platform, device_name)

        if result not in ("backed_up", "unchanged"):
            return f"NOT fetched: this device's save could not be backed up first ({result})"

    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_name(path.name + ".romm-part")
    temp.write_bytes(content)
    os.replace(temp, path)
    data["base"][game["Name"]] = got
    save(sm, data)

    try:
        sm.post_game_backup(game, settings, platform, device_name)       # the fetched save reaches the NAS and the other device
    except Exception:
        pass

    return "fetched from RomM (the save you had is in Versions)"


def run(sm, config, platform, args):
    settings = config.get("Settings", {})
    device_name = sm.get_device_name(settings, platform)
    action = (getattr(args, "action", None) or "status").lower()
    data = load(sm)

    try:
        if action == "pair":
            address = sm.ask(f"RomM address, e.g. http://nas:8080 (Enter = {data['address'] or 'cancel'}): ").strip() or data["address"]

            if not address:
                return 1

            if "://" not in address:
                address = "http://" + address

            beat = Api(address).call("GET", "/api/heartbeat")
            print(f"RomM {(beat.get('SYSTEM') or {}).get('VERSION', '?')} answers at {address}.")
            print("In RomM: your profile > Client API Tokens > create a token that may read ROMs and read and write assets,\n"
                  "then choose 'Pair device' on it. RomM shows a code such as 7PR2-3TF6 for a short time - type it straight away.")
            typed = sm.ask("Pairing code (Enter = cancel): ")
            answer = None

            # 14.8.3: RomM 5.4.1 shows letters and digits with a dash (7PR2-3TF6); 14.8.1 kept only the digits. The code
            # is sent as RomM shows it, and without the dash if RomM does not know that form.
            for code in pairing_code_forms(typed):
                try:
                    answer = Api(address).call("POST", "/api/client-tokens/exchange", body={"code": code})
                    break
                except RommError as error:
                    if "404" not in str(error):
                        raise
                    last = error

            if not pairing_code_forms(typed):
                return 1

            if answer is None:
                raise RommError(f"{last} - the code may have run out: create a new one in RomM and type it at once")
            data["address"], data["token"] = address.rstrip("/"), answer["raw_token"]
            save(sm, data)
            sm.plog.info("ROMM     paired with %s as token '%s'", address, answer.get("name"))
            print(f"Paired. Token '{answer.get('name')}' with: {', '.join(answer.get('scopes', [])) or '(no scopes listed)'}.")
            print(f"It is kept in {config_path(sm)} on this device only.")
            return 0

        if action == "status":
            if not data["address"]:
                print("RomM is not set up on this device. Start with:  python savemanager.py romm pair")
                return 1

            beat = Api(data["address"]).call("GET", "/api/heartbeat")
            print(f"RomM {(beat.get('SYSTEM') or {}).get('VERSION', '?')} at {data['address']}: reachable.")

            if not data["token"]:
                print("No token yet:  romm pair")
                return 1

            platforms = Api(data["address"], data["token"]).call("GET", "/api/platforms") or []
            print(f"Token accepted. {len(platforms)} platform(s), {sum(int(p.get('rom_count', 0)) for p in platforms)} ROM(s) in RomM.")
            print(f"{len(data['links'])} game(s) linked on this device ({device_name}).  romm list  shows them.")
            return 0

        if not (data["address"] and data["token"]):
            print("RomM is not set up on this device. Start with:  python savemanager.py romm pair")
            return 1

        api = Api(data["address"], data["token"])
        by_name = {g["Name"]: g for g in config["Games"]}

        if action in ("link", "unlink"):
            game = sm._one_game(config, getattr(args, "game", None))

            if game is None:
                return 1

            name = game["Name"]

            if action == "unlink":
                gone = data["links"].pop(name, None)
                data["base"].pop(name, None)
                save(sm, data)
                print(f"{name}: link removed (nothing was deleted in RomM)." if gone else f"{name} was not linked.")
                return 0

            path, why = single_save_file(sm, game, settings, platform)

            if path is None:
                print(f"{name} cannot be linked: {why}.")
                return 1

            term = search_name(name)

            while True:
                found = (api.call("GET", "/api/roms", {"search_term": term, "limit": 15}) or {}).get("items", [])
                print(f"\nROMs in RomM matching '{term}':" if found else f"\nNo ROM in RomM matches '{term}'.")

                for number, rom in enumerate(found, start=1):
                    print(f" {number:>2}  {rom.get('name') or rom.get('fs_name')}   [{rom.get('platform_display_name') or rom.get('platform_slug', '?')}]   {rom.get('fs_name', '')}")

                pick = sm.ask("Which one? (number, other words = search again, Enter = cancel): ").strip()

                if not pick:
                    return 1

                if pick.isdigit() and 1 <= int(pick) <= len(found):
                    rom = found[int(pick) - 1]
                    data["links"][name] = {"rom_id": rom["id"], "rom_name": rom.get("name") or rom.get("fs_name"),
                                           "platform": rom.get("platform_display_name") or rom.get("platform_slug")}
                    save(sm, data)
                    sm.plog.info("ROMM     %s linked to ROM %s (%s)", name, rom["id"], data["links"][name]["rom_name"])
                    print(f"{name}  <->  {data['links'][name]['rom_name']}. Nothing was sent yet:  romm sync")
                    return 0

                term = pick

        if action in ("list", "sync"):
            if not data["links"]:
                print('Nothing is linked yet:  python savemanager.py romm link "<game>"')
                return 0

            wanted = (getattr(args, "game", None) or "").lower()
            plans = []

            for name in sorted(data["links"]):
                if wanted and wanted not in name.lower():
                    continue

                if name not in by_name:
                    plans.append((name, "skip", "not in Games.json on this device any more", {}))
                    continue

                plans.append((name,) + plan_one(sm, api, data, by_name[name], settings, platform))

            words = {"upload": "send to RomM", "download": "fetch from RomM", "conflict": "BOTH CHANGED", "same": "in step",
                     "nothing": "nothing to do", "skip": "skipped"}
            print()

            for name, what, text, _ in plans:
                print(f"  {words[what]:<16} {name}  ->  {data['links'][name].get('rom_name')}   ({text})")

            for name, what, _, details in plans:
                if what == "same" and data["base"].get(name) != details["local"]:
                    data["base"][name] = details["local"]
                    save(sm, data)

            todo = [p for p in plans if p[1] in ("upload", "download", "conflict")]

            if action == "list" or not todo:
                print("\n  Nothing was changed." if action == "list" else "\n  Everything linked is in step.")
                return 0

            yes = getattr(args, "yes", False)

            if not yes and sm.ask(f"\nGo ahead with {len([p for p in todo if p[1] != 'conflict'])} transfer(s)? [y/N]: ").strip().lower() != "y":
                print("Nothing was changed.")
                return 1

            for name, what, text, details in todo:
                game = by_name[name]

                if what == "conflict":
                    pick = "" if yes else sm.ask(f"{name}: changed on both sides.  R = take RomM's (mine goes to Versions)   "
                                                 f"M = send mine to RomM   Enter = leave both as they are: ").strip().lower()
                    what = {"r": "download", "m": "upload"}.get(pick)

                    if not what:
                        print(f"  {name}: left as it is (both sides keep their save)")
                        continue

                try:
                    result = do_upload(sm, api, data, game, details) if what == "upload" else do_download(
                        sm, api, data, game, details, settings, platform, device_name)
                except RommError as error:
                    result = f"failed: {error}"

                sm.plog.info("ROMM     %s: %s", name, result)
                print(f"  {name}: {result}")

            return 0

        print("Use: romm pair | status | link <game> | unlink <game> | list | sync [--yes]")
        return 1
    except RommError as error:
        print(str(error))
        return 1
