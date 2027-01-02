#!/usr/bin/env python3
"""
RomM link for Game Save Manager (14.8.1): keeps emulator saves in step with a RomM server, both ways.
14.8.6: a save that is a folder of files (Switch, PS2 folder card) is sent as one zip and unpacked again when fetched;
'RommAutoSync' in Settings syncs the linked games by itself after Sync all and before and after a Steam launch.

    python savemanager.py romm pair              connect: the server's address and the pairing code RomM shows (7PR2-3TF6)
    python savemanager.py romm status            is the server reachable, is the token accepted, what is linked
    python savemanager.py romm link "<game>"     choose the ROM in RomM that a game's save belongs to
    python savemanager.py romm link --all ["words"]   suggest a ROM for every game that can be linked (14.8.8: only names
                                                 with those words, e.g. "DuckStation"); confirm in one go
    python savemanager.py romm unlink "<game>"
    python savemanager.py romm unlink --gone          (14.8.7: unlink every save that is GONE HERE, asks first)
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
import io
import json
import os
import re
import subprocess
import sys
import urllib.error
import urllib.parse
import urllib.request
import uuid
import zipfile
from pathlib import Path

import gameids

FILE = "RomM.json"
SLOT = "GameSaveManager"               # the slot name this program's saves use in RomM
TIMEOUT = 20
AUTO_TIMEOUT = 8                       # 14.8.6: the automatic sync gives up sooner, so a game launch is never held up long
ZIP_STAMP = (1980, 1, 1, 0, 0, 0)      # every file in a save zip gets this date, so the same files make the same zip
ZIP_MAX_BYTES = 512 * 1024 * 1024      # a folder save larger than this is not sent


class SameHost(urllib.request.HTTPRedirectHandler):
    """15.5.0: Python sends the token along when a server points to another address. Another host never gets it."""

    def redirect_request(self, request, fp, code, message, headers, address):
        if urllib.parse.urlsplit(address).hostname != urllib.parse.urlsplit(request.full_url).hostname:
            raise urllib.error.URLError("it points to another address; the token was not sent there")

        return super().redirect_request(request, fp, code, message, headers, address)


OPENER = urllib.request.build_opener(SameHost)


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


ROMM_COPIES = 10


def only_yours(path):
    """
    The token is only for your own user: 15.5.0 on the Deck, 15.6.0 on Windows (you, and Windows itself). Every save makes a new file,
    which gets the rights of the program folder, so this is done each time. When it cannot be done the rights are put back as they were.
    """
    path = Path(path)

    try:
        if not sys.platform.startswith("win"):
            os.chmod(path, 0o700 if path.is_dir() else 0o600)
            return

        rights = ":(OI)(CI)(F)" if path.is_dir() else ":(F)"
        me = os.environ.get("USERDOMAIN", "") + "\\" + os.environ.get("USERNAME", "")
        run = lambda *what: subprocess.run(["icacls", str(path), *what, "/Q"], capture_output=True, timeout=20, stdin=subprocess.DEVNULL,
                                           creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)).returncode == 0

        # first your own right, and only when that worked the others away: never a file that nobody can open
        if run("/grant:r", me + rights, "*S-1-5-18" + rights) and not (run("/inheritance:r") and os.access(path, os.R_OK | os.W_OK)):
            run("/reset")
    except (OSError, subprocess.SubprocessError):
        pass


def save(sm, data):
    """Writes RomM.json. 14.8.8: when the links change, the file from before is kept in Backups/RomM (this device only)."""
    path = config_path(sm)

    try:
        with open(path, "r", encoding="utf-8") as f:
            before = json.load(f)

        if before.get("links") != data.get("links"):
            folder = sm.SCRIPT_DIR / "Backups" / "RomM"
            folder.mkdir(parents=True, exist_ok=True)
            only_yours(folder)
            stamp = sm.datetime.now().strftime("%Y%m%d-%H%M%S")
            (folder / f"RomM.json.bak-{stamp}").write_bytes(Path(path).read_bytes())

            for old in sorted(folder.glob("RomM.json.bak-*"))[:-ROMM_COPIES]:
                old.unlink()
    except (OSError, ValueError, AttributeError):
        pass

    sm.write_json_atomic(path, data, ensure_ascii=False)

    only_yours(path)


def age_note(what, details):
    """14.8.8: when RomM's copy was made, and a warning when a fetch would replace a file here that is newer."""
    remote = details.get("remote") or {}
    stamp = str(remote.get("updated_at") or "")

    if not stamp:
        return ""

    note = f"  [RomM copy {stamp[:16].replace('T', ' ')}]"

    try:
        remote_time = sm_datetime().fromisoformat(stamp.replace("Z", "+00:00"))

        if remote_time.tzinfo is not None:
            remote_time = remote_time.astimezone().replace(tzinfo=None)

        path = details.get("path")

        if what in ("download", "gone") and path and Path(path).is_file():
            newer = sm_datetime().fromtimestamp(Path(path).stat().st_mtime) - remote_time

            if newer.days >= 1:
                note += f"  NOTE: your file here is {newer.days} day(s) newer than RomM's copy"
    except (OSError, ValueError, TypeError):
        pass

    return note


def sm_datetime():
    from datetime import datetime
    return datetime


class Api:
    """The few RomM calls this link needs. Raises RommError with a plain sentence when something goes wrong."""

    def __init__(self, address, token="", timeout=TIMEOUT):
        self.address = str(address).rstrip("/")
        self.token = token
        self.timeout = timeout
        self.all_saves, self.changed = None, set()               # 15.5.0: every save in one answer (read_all_saves)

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
            with OPENER.open(request, timeout=self.timeout) as response:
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
            why = str(getattr(error, "reason", error))

            if self.token:                                  # 15.7.0: a token with a line break in it came back in Python's own message
                why = why.replace(repr(self.token)[1:-1], "(token)").replace(self.token, "(token)")

            raise RommError(f"RomM is not reachable at {self.address} ({why})") from None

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


def zip_fingerprint(content):
    """
    15.4.1: the fingerprint RomM itself gives a zip: not the MD5 of the file but of its contents ("name:md5" of every file, sorted).
    Found with RomM 5.4.1: all 54 zips there had this one, so every folder save looked changed in RomM. None = not a zip.
    """
    try:
        with zipfile.ZipFile(io.BytesIO(content)) as archive:
            rows = [f"{name}:{hashlib.md5(archive.read(name)).hexdigest()}" for name in sorted(archive.namelist()) if not name.endswith("/")]
    except (zipfile.BadZipFile, OSError, RuntimeError, NotImplementedError, EOFError):
        return None

    return hashlib.md5("\n".join(rows).encode("utf-8")).hexdigest()


def own_zip(content):
    """15.8.1: the names in a zip that this program made (zip_bytes gives every file one fixed date), or None for anything else."""
    if content[:4] != b"PK\x03\x04":
        return None

    try:
        with zipfile.ZipFile(io.BytesIO(content)) as archive:
            rows = archive.infolist()
    except (zipfile.BadZipFile, OSError):
        return None

    return [r.filename for r in rows] if rows and all(r.date_time == ZIP_STAMP and r.compress_type == zipfile.ZIP_STORED for r in rows) else None


def unwrap(content, name):
    """
    15.8.1: (the save itself, how many zips were around it). 15.4.1 to 15.8.0 could write RomM's whole zip as the save file, and the next
    upload wrapped it again. Only a zip of this program that holds nothing but a file of this same name is opened.
    """
    layers, name = 0, name.replace("\\", "/").split("/")[-1]

    while layers < 50:
        inside = own_zip(content)

        if not inside or len(inside) != 1 or inside[0].split("/")[-1] != name:
            break

        with zipfile.ZipFile(io.BytesIO(content)) as archive:
            content = archive.read(inside[0])

        layers += 1

    return content, layers


def wrapped_saves(folder, limit=64 * 1024 * 1024):
    """15.8.1: the files below a folder that are a zip of themselves (damaged by the fault above). Reads four bytes of each other file."""
    found = []

    for path in (p for p in Path(folder).rglob("*") if p.is_file()):
        try:
            with open(path, "rb") as f:
                if f.read(4) != b"PK\x03\x04" or path.stat().st_size > limit:
                    continue

            if unwrap(path.read_bytes(), path.name)[1]:
                found.append(path)
        except OSError:
            continue

    return found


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

    return None, f"the save is {len(files)} files"


def zip_bytes(files):
    """
    14.8.6: one zip of a folder save, built the same way every time (names sorted, one fixed date, not compressed),
    so the same files give the same fingerprint on the PC and the Deck. files = {"relative/key": Path}.
    """
    buffer = io.BytesIO()

    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_STORED) as archive:
        for key in sorted(files):
            info = zipfile.ZipInfo(key.replace("\\", "/"), ZIP_STAMP)
            info.external_attr = 0o644 << 16
            archive.writestr(info, Path(files[key]).read_bytes())

    return buffer.getvalue()


def save_payload(sm, game, settings, platform, link=None):
    """
    What is sent to RomM for a game: {"kind": "file", "path", "stem"} for a save that is one file (a memory card),
    {"kind": "zip", "files", "save_set", "stem"} for a save kept in a folder (14.8.6: Switch, PS2 folder card), or
    (None, why not) when there is nothing to link. A link made before 14.8.6 stays a single file.
    """
    path, why = single_save_file(sm, game, settings, platform)
    kind = (link or {}).get("kind") or ("file" if link else None)       # link without a kind = made before 14.8.6
    save_set = sm.get_save_set(game, settings, platform)

    if not save_set:
        return None, "no save path on this device"

    first = save_set.locations[0][1]
    folder_like = save_set.labelled or first.is_dir() or (not first.exists() and not first.suffix)

    if kind == "file" or (kind is None and not folder_like):
        return ({"kind": "file", "path": path, "stem": path.stem}, "") if path is not None else (None, why)

    exclude = list(settings.get("GlobalExclude", [])) + list(game.get("Exclude", []))
    files = save_set.files(game.get("Include", []), exclude) if save_set.exists() else {}

    if not files and kind != "zip":
        return None, "no save file here yet"

    return {"kind": "zip", "files": files, "save_set": save_set, "stem": sm.safe_name(game["Name"])}, ""


def search_name(game_name):
    """'DuckStation - Castlevania - Symphony of the Night (USA)_1' -> 'Castlevania - Symphony of the Night'."""
    name = game_name.split(" - ", 1)[1] if " - " in game_name and game_name.split(" - ", 1)[0] in (
        "DuckStation", "PS2", "Dolphin GC USA", "Dolphin GC EUR", "Switch") else game_name
    name = re.sub(r"_\d+$", "", name)
    return re.sub(r"\s*[\(\[][^\)\]]*[\)\]]", "", name).strip() or game_name


def read_all_saves(api):
    """15.5.0: one question for all saves instead of one for each game (89 games: 4 seconds instead of 2.5 minutes). An older or newer
    RomM that does not answer with a plain list: one by one, as before."""
    try:
        answer = api.call("GET", "/api/saves")
        api.all_saves = answer if isinstance(answer, list) and all(isinstance(s, dict) and "rom_id" in s and "slot" in s for s in answer) else None
    except RommError:
        api.all_saves = None


def newest_remote(api, rom_id, slot=SLOT):
    """This program's save for a ROM in RomM (the newest in our slot), or None."""
    known = getattr(api, "all_saves", None)
    saves = [s for s in known or [] if s["rom_id"] == rom_id and s["slot"] == slot] if known and rom_id not in getattr(api, "changed", ()) else []

    if not saves:                                           # "not there" is never taken from the long list: that would send a save again
        saves = api.call("GET", "/api/saves", {"rom_id": rom_id, "slot": slot}) or []

    saves = [s for s in saves if isinstance(s, dict) and not s.get("missing_from_fs")]
    return max(saves, key=lambda s: str(s.get("updated_at", "")), default=None)


def plan_one(sm, api, data, game, settings, platform):
    """What a sync would do for one linked game: (action, text, details). Reads only."""
    name = game["Name"]
    link = data["links"][name]
    payload, why = save_payload(sm, game, settings, platform, link)

    if payload is None:
        return "skip", why, {}

    blob, path = None, payload.get("path")

    if payload["kind"] == "zip":
        size = sum(f.stat().st_size for f in payload["files"].values())

        if size > ZIP_MAX_BYTES:
            return "skip", f"the save folder is {size // (1024 * 1024)} MB (more than {ZIP_MAX_BYTES // (1024 * 1024)} MB is not sent)", {}

        blob = zip_bytes(payload["files"]) if payload["files"] else None
        local = hashlib.md5(blob).hexdigest() if blob else None
    else:
        local = md5_of(path) if path.is_file() else None

    remote = newest_remote(api, link["rom_id"], slot_of(link))
    remote_hash = (remote or {}).get("content_hash")
    base = data["base"].get(name)

    if remote and payload["kind"] == "file" and str(remote.get("file_name", "")).lower().endswith(".zip"):
        # 15.8.1: this link is from before 14.8.6 (one file), the other device sends the folder as a zip: compare zip with zip from now on
        as_zip, _ = save_payload(sm, game, settings, platform, {"kind": "zip"})
        folder_like = as_zip and (as_zip["save_set"].labelled or as_zip["save_set"].locations[0][1].is_dir())

        if folder_like and as_zip["files"]:
            payload, blob = as_zip, zip_bytes(as_zip["files"])
            base, local = (hashlib.md5(blob).hexdigest() if base == local else base), hashlib.md5(blob).hexdigest()

    if remote and not remote_hash:                       # an older upload without a fingerprint: read it to know
        remote_hash = hashlib.md5(api.call("GET", f"/api/saves/{remote['id']}/content", raw=True)).hexdigest()

    if remote and payload["kind"] == "zip" and remote_hash not in (local, base):         # 15.4.1: RomM's own way for zips
        if blob and remote_hash == zip_fingerprint(blob):
            remote_hash = local
        else:                                            # really another save, or only this device's is new: the file itself tells
            remote_hash = hashlib.md5(api.call("GET", f"/api/saves/{remote['id']}/content", raw=True)).hexdigest()

    details = {"path": path, "local": local, "remote": remote, "remote_hash": remote_hash, "payload": payload, "blob": blob}

    if not remote and not local:
        return "nothing", "no save here and none in RomM", details

    if not remote:
        return "upload", "not in RomM yet", details

    if not local and base:                               # 14.8.6: synced before, gone here now - deleted or moved on purpose?
        return "gone", "the save here is gone since the last sync (deleted or moved?); RomM still has it", details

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
    link = data["links"][game["Name"]]
    payload = details.get("payload") or {"kind": "file", "path": details["path"]}
    damaged = [p.name for p in (payload["files"].values() if payload["kind"] == "zip" else [payload["path"]])
               if p.stat().st_size <= 64 * 1024 * 1024 and unwrap(p.read_bytes(), p.name)[1]]

    if damaged:                                              # 15.8.1: never wrap it once more
        return f"NOT sent: {damaged[0]} is not a save but a zip of it (a fault of 15.4.1 to 15.8.0). Restore the version from before that"

    if payload["kind"] == "zip":
        file_name, content = payload["stem"] + ".zip", details.get("blob") or zip_bytes(payload["files"])
    else:
        file_name, content = payload["path"].name, payload["path"].read_bytes()

    api.call("POST", "/api/saves", {"rom_id": link["rom_id"], "slot": slot_of(link), "emulator": "GameSaveManager",
                                    "content_hash": details["local"], "overwrite": "true"},
             files={"saveFile": (file_name, content)})
    getattr(api, "changed", set()).add(link["rom_id"])
    link["kind"] = payload["kind"]
    data["base"][game["Name"]] = details["local"]
    save(sm, data)
    return "sent to RomM" + (f" (as one zip of {len(payload['files'])} files)" if payload["kind"] == "zip" else "")


def zip_targets(content, save_set):
    """
    14.8.6: [(Path on this device, bytes)] for every file in a save zip from RomM, or (None, why) when the zip is
    not one this program would make: a name that climbs out of the save folder, a location this device does not have.
    """
    try:
        archive = zipfile.ZipFile(io.BytesIO(content))
    except zipfile.BadZipFile:
        return None, "the file from RomM is not a zip"

    bases = [Path(os.path.abspath(path)) for _, path in save_set.locations]
    found = []

    with archive:
        if sum(info.file_size for info in archive.infolist()) > 4 * ZIP_MAX_BYTES:             # 15.5.0: never fill the disk or the memory
            return None, "the zip from RomM unpacks to far more than a save"

        for info in archive.infolist():
            if info.is_dir():
                continue

            name = info.filename.replace("\\", "/")
            parts = name.split("/")

            if name.startswith("/") or ":" in parts[0] or ".." in parts or not name.strip("/"):
                return None, f"the zip holds a name that is not allowed ({info.filename})"

            target = save_set.target(name)

            if target is None:
                return None, f"{name} belongs to a save location this device does not have"

            target = Path(os.path.abspath(target))

            if not any(target == base or base in target.parents for base in bases):
                return None, f"{name} would land outside the save folder"

            found.append((target, archive.read(info)))

    return found, ""


def do_download(sm, api, data, game, details, settings, platform, device_name):
    remote, path = details["remote"], details["path"]
    content = api.call("GET", f"/api/saves/{remote['id']}/content", raw=True)

    if not content:
        return "NOT fetched: RomM sent an empty file"

    got = hashlib.md5(content).hexdigest()

    if remote.get("content_hash") and remote["content_hash"] not in (got, zip_fingerprint(content)):
        return "NOT fetched: the file from RomM does not match its fingerprint"

    payload = details.get("payload") or {"kind": "file", "path": path}
    targets = None

    if payload["kind"] == "file" and own_zip(content):       # 15.8.1: the zip itself was written as the save
        content, layers = unwrap(content, path.name)

        if not layers:
            return "NOT fetched: RomM has a zip of other files, and this save is one file"
    elif payload["kind"] == "zip":
        targets, why = zip_targets(content, payload["save_set"])

        if targets is None:
            return f"NOT fetched: {why}"

        targets = [(target, unwrap(body, target.name)[0]) for target, body in targets]       # 15.8.1: wrapped by an older version

        # 15.9.32: slot00 a file here and a folder there: the unpacking stopped halfway, and the next backup sent half of each save to the NAS
        clash = sorted(sm.what_goes({name: Path(old) for name, old in (payload.get("files") or {}).items()}, [target for target, _ in targets], False))
        clash = clash or sorted({target.name for target, _ in targets if target.is_dir() or any(parent.is_file() for parent in target.parents)})      # also what no list names

        if clash:
            return f"NOT fetched: the save in RomM is laid out differently ({', '.join(clash[:3])}): Sync all brings it from the other device, or use Restore"

    if details.get("local"):                             # the save here goes into the normal backups first
        result, _ = sm.post_game_backup(game, settings, platform, device_name)

        if result not in ("backed_up", "unchanged"):
            return f"NOT fetched: this device's save could not be backed up first ({result})"

    for target, body in targets if targets is not None else [(path, content)]:
        target.parent.mkdir(parents=True, exist_ok=True)
        temp = target.with_name(target.name + ".romm-part")
        temp.write_bytes(body)
        os.replace(temp, target)

    data["links"][game["Name"]]["kind"] = payload["kind"]
    data["base"][game["Name"]] = got
    save(sm, data)

    try:
        sm.post_game_backup(game, settings, platform, device_name)       # the fetched save reaches the NAS and the other device
    except Exception:
        sm.plog.exception("ROMM     the save fetched from RomM could not be backed up now")

    extra = ""

    if targets is not None:
        kept = len(set(payload["files"].values()) - {t for t, _ in targets}) if payload.get("files") else 0
        extra = f", {len(targets)} files" + (f"; {kept} file(s) here that RomM's zip does not have were left as they are" if kept else "")

    return f"fetched from RomM (the save you had is in Versions{extra})"


# ---------------------------------------------------------------------------------------------------------------
# 14.8.4  romm link --all: suggest a ROM for every game that can be linked, confirm them in one go
# ---------------------------------------------------------------------------------------------------------------
PLATFORM_OF_PREFIX = [("DuckStation - ", {"psx"}), ("Dolphin GC", {"ngc"}), ("PS2 - ", {"ps2"}), ("Switch - ", {"switch", "switch-2"})]
GOOD_MATCH = 0.72                      # below this a suggestion is not offered (link those by hand)
GAMECUBE_CODES = {code: name for code, name in gameids.NAMES.items() if len(code) == 4}        # 15.4.0: every name is in gameids.py


def slot_of(link):
    """The RomM slot a linked game's save uses. Several games on one ROM (memory cards) each have their own."""
    return link.get("slot") or SLOT


def norm_title(text):
    """'Castlevania: Symphony of the Night (USA) [!]' -> 'castlevania symphony of the night'."""
    text = re.sub(r"[\(\[][^\)\]]*[\)\]]", " ", str(text or "")).lower()
    text = re.sub(r"\.(chd|pbp|iso|bin|cue|rvz|gcm|nsp|xci|zip|7z)$", "", text.strip())
    text = re.sub(r"[^a-z0-9]+", " ", text)
    return re.sub(r"^the |, the$", "", text).strip()


def title_score(a, b):
    import difflib

    a, b = norm_title(a), norm_title(b)

    if not a or not b:
        return 0.0

    if a == b:
        return 1.0

    ratio = difflib.SequenceMatcher(None, a, b).ratio()
    shorter, longer = sorted((a, b), key=len)

    if len(shorter) >= 6 and (longer.startswith(shorter + " ") or longer.endswith(" " + shorter)):
        ratio = max(ratio, 0.8)        # "parasite eve" in "parasite eve usa"

    def numbers(text):
        return set(re.findall(r"\b(?:\d+|ii|iii|iv|v|vi|vii|viii|ix|x|remastered|remake|hd|zero|beyond)\b", text))

    if ratio < 0.85 and not {x for x in a.split() if len(x) > 2} & set(b.split()):
        ratio = min(ratio, 0.6)        # 15.4.0: no word in common: "Sonic Origins" is not "Ys Origin"

    if numbers(a) != numbers(b):
        ratio = min(ratio, 0.6)        # a sequel, a remake or a numbered entry is a different game

    return ratio


def all_roms(api, slugs):
    """Every ROM on the platforms with these slugs (several hundred at most), read once."""
    wanted = [p for p in (api.call("GET", "/api/platforms") or []) if p.get("slug") in slugs]
    roms = []

    for platform in wanted:
        offset = 0

        while True:
            page = api.call("GET", "/api/roms", {"platform_ids": platform["id"], "limit": 500, "offset": offset}) or {}
            items = page.get("items", [])
            roms += items

            if len(items) < 500:
                break

            offset += 500

    return roms


def gc_code_of(rom):
    """15.3.1: a GameCube ROM's game code from RomM's title ID, which RomM may keep as hex text ('47414645' = 'GAFE')."""
    text = str(rom.get("title_id") or "").strip().upper()

    if re.fullmatch(r"(?:[0-9A-F]{2}){4,6}", text):
        try:
            decoded = bytes.fromhex(text).decode("ascii")

            if re.fullmatch(r"[0-9A-Z]{4,6}", decoded):
                return decoded[:4]
        except (ValueError, UnicodeDecodeError):
            pass

    return text[:4]


def switch_ids_of(rom):
    """15.3.1: the Switch title IDs a ROM names: RomM's title ID, else the ones in brackets in its file name ([0100300012F2A000])."""
    found = {str(rom.get("title_id") or "").upper()} | set(re.findall(r"\[([0-9A-F]{16})\]", str(rom.get("fs_name") or "").upper()))
    found.discard("")
    return found | {t[:-3] + "000" for t in found if t.endswith("800")}         # an update's file names its game's ID + 800


def disc_serial(text):
    """15.3.1: 'SLUS-20216' / 'SLUS_202.16' / 'BASLUS-20216dq8' -> 'SLUS20216' (a PS1 / PS2 disc code), or ''."""
    found = re.search(r"([A-Z]{4})[-_ ]?(\d{3})\.?(\d{2})", str(text or "").upper())
    return found.group(1) + found.group(2) + found.group(3) if found else ""


def card_serial(name):
    """15.3.1: the disc code a PS2 card folder or a PS1 card is named by: 'PS2 - BASLUS-20216' / 'DuckStation - SLUS-01235_1'."""
    found = re.match(r"^PS2 - B[A-Z]([A-Z]{4}-\d{5})", name) or re.match(r"^DuckStation - ([A-Z]{4}-\d{5})(?:_\d+)?$", name)
    return disc_serial(found.group(1)) if found else ""


def is_part(rom):
    """15.4.0: one piece of a packed ROM (...part2.rar) or a stray .metadata file: the whole game is the better choice."""
    return bool(re.search(r"\.part\d+(\.\w+)?$|\.metadata", str(rom.get("fs_name") or ""), re.I))


def initials_of(text):
    """15.4.0: "Fire Emblem Fortune's Weave" -> 'FEFW' (a ROM may be kept as 'FEFW ROM')."""
    return "".join(word[0] for word in re.sub(r"[\(\[].*?[\)\]]", " ", str(text or "")).split() if word[0].isalnum()).upper()


def best_by_name(words, roms):
    """15.4.0: (rom, score, by) - the ROM whose title is most like `words`; by "initials" when only those fit."""
    best, best_key, by = None, (0.0, False), "name"

    for rom in roms:
        score = max((title_score(words, title) for title in [rom.get("name"), rom.get("fs_name_no_tags"), rom.get("fs_name")]
                     + list(rom.get("alternative_names") or [])), default=0.0)

        if (score, not is_part(rom)) > best_key:
            best, best_key = rom, (score, not is_part(rom))

    if best_key[0] < GOOD_MATCH and len(initials_of(words)) >= 3:
        for rom in sorted(roms, key=is_part):
            short = re.sub(r"\.part\d+(\.\w+)?$|\.\w{2,4}$", "", str(rom.get("fs_name") or ""))
            short = re.sub(r"\b(rom|game|switch)\b", "", short, flags=re.I).strip(" -_")

            if short == initials_of(words):
                return rom, 0.8, "initials"

    return best, best_key[0], by


def suggest(game, roms, known=""):
    """(rom, score, how) - the best ROM for a game, or (None, 0, why). known: 15.3.1, the name of a Switch game called by its ID
    (15.4.0: of a PS2 / PS1 card or a GameCube save called by its code too)."""
    name = game["Name"]
    gc_code = re.match(r"^Dolphin GC \w+ - [0-9A-Za-z]{2}-([0-9A-Z]{4})-", name)
    serial = card_serial(name)

    if serial:                         # 15.3.1: a card named by its disc code: the ROM with that code in RomM
        for rom in roms:
            if disc_serial(rom.get("title_id")) == serial or disc_serial(rom.get("fs_name")) == serial:
                return rom, 1.0, f"disc code {serial[:4]}-{serial[4:]}"

        code = f"{serial[:4]}-{serial[4:]}"

        if known:                      # 15.4.0: RomM does not know the code of every file: look for the game's name (you confirm it)
            best, score, _ = best_by_name(known, roms)

            if best is not None and score >= GOOD_MATCH:
                return best, min(score, 0.99), f"disc code {code} = {known}"

            return None, score, f"disc code {code} = {known}: no ROM with this code or name in RomM"

        if name.startswith("PS2 - "):
            return None, 0.0, f"disc code {code}: no ROM with it in RomM"

    if gc_code:                        # a GameCube save names its game code (GZLE = Zelda Wind Waker, USA)
        code = gc_code.group(1)

        for rom in roms:                   # the ROM's own ID, or the code in brackets in its file name ([GZLE01])
            if gc_code_of(rom) == code or str(rom.get("title_id") or "").upper().startswith(code) or re.search(
                    r"[\[\(]" + code + r"[0-9A-Z]{0,2}[\]\)]", str(rom.get("fs_name") or "").upper()):
                return rom, 1.0, f"game code {code}"

        title = known or GAMECUBE_CODES.get(code)

        if title:
            best, score, _ = best_by_name(title, roms)

            if best is not None and score >= GOOD_MATCH:
                other = re.fullmatch(r"[0-9A-Z]{4}", gc_code_of(best)) and gc_code_of(best) != code       # 15.4.0: another region's
                return best, min(score, 0.99) if other else score, f"game code {code} = {title}"

        return None, 0.0, f"game code {code}{f' = {title}' if title else ''}: no matching ROM found"

    title_id = str(game.get("SwitchTitleID") or "").upper()

    if title_id:                       # 15.3.1: the game's own file first (not a stray .metadata file, not an update)
        found = [rom for rom in roms if title_id in switch_ids_of(rom)]
        best = min(found, key=lambda rom: (".metadata" in str(rom.get("fs_name") or "").lower(),
                                           title_id not in str(rom.get("fs_name") or "").upper() and
                                           title_id != str(rom.get("title_id") or "").upper()), default=None)

        if best is not None:
            return best, 1.0, "Switch title ID"

    words = known or search_name(name)

    if re.fullmatch(r"[A-Z]{4}-\d{5}", words) or "shared_card" in words.lower():
        return None, 0.0, "the card is named by a disc code, not a title"

    best, best_score, by = best_by_name(words, roms)

    if by == "initials":
        return best, best_score, f"initials of {words}"

    if best is None or best_score < GOOD_MATCH:
        if title_id and not known and title_id in name.upper():
            return None, best_score, f'no name known for this ID. Give it one:  python savemanager.py gameid {title_id} "<name>"'

        return None, best_score, f"{known}: no ROM with this ID or name in RomM" if known else "no ROM with a close enough name"

    return best, best_score, "name"


def known_name(sm, game):
    """15.3.1: the name in brackets of a game called by its ID (searched in RomM by that name), or ""."""
    try:
        return sm.also_known(game) if hasattr(sm, "also_known") else ""
    except Exception:
        return ""


def print_missed(missed):
    """15.4.0: the saves without a suggestion, by what the matter is: not in RomM, no name known, or not one game's save."""
    shared = [m for m in missed if re.search(r"shared_card|DATA-SYSTEM|other saves", m[0], re.I)]
    nameless = [m for m in missed if m not in shared and "no name known" in m[1]]
    absent = [m for m in missed if m not in shared and m not in nameless]

    for rows, text in ((absent, "not found in RomM (add the ROM there, or link by hand with  romm link \"<game>\")"),
                       (nameless, "called by an ID no name is known for"), (shared, "not the save of one game, so never linked")):
        if rows:
            print(f"\n{len(rows)} save(s) {text}:")

            for name, why in rows:
                print(f"      {name}" + ("" if rows is shared else f"  ({why})"))


def link_all(sm, api, data, config, settings, platform, wanted=""):
    """
    Suggests a ROM for every game that can be linked and is not yet, then links the ones you keep.
    14.8.8: `wanted` (romm link --all "<words>") keeps only games whose name holds those words, e.g. "DuckStation".
    """
    games = []

    for game in sm.available_games(config["Games"], settings, platform):
        if game["Name"] in data["links"] or (wanted and wanted not in game["Name"].lower()):
            continue

        payload, _ = save_payload(sm, game, settings, platform)

        if payload is not None:
            games.append((game, payload))

    if not games:
        print("Every game that can be linked already is.")
        return 0

    slugs = set()

    for game, _ in games:
        slugs |= next((s for prefix, s in PLATFORM_OF_PREFIX if game["Name"].startswith(prefix)), set())

    by_platform = {}
    roms = all_roms(api, slugs) if slugs else []

    for rom in roms:
        by_platform.setdefault(rom.get("platform_slug"), []).append(rom)

    offers, missed = [], []

    for game, path in games:
        own = next((s for prefix, s in PLATFORM_OF_PREFIX if game["Name"].startswith(prefix)), None)

        if own is None:                # PC games and other saves: RomM holds ROMs, so they are left out quietly
            continue

        rom, score, how = suggest(game, [r for slug in own for r in by_platform.get(slug, [])], known_name(sm, game))

        if rom:
            offers.append((game, path, rom, score, how))
        else:
            missed.append((game["Name"], how))

    if not offers:
        print("No good suggestion was found.")
        print_missed(missed)
        return 0

    print("\nSuggested links (game on this device  ->  ROM in RomM):")

    for number, (game, path, rom, score, how) in enumerate(offers, start=1):
        called = known_name(sm, game)
        print(f" {number:>3}  {game['Name']}{f'  ({called})' if called else ''}\n        ->  {rom.get('name')}   [{rom.get('platform_display_name') or rom.get('platform_slug')}]"
              f"   ({how}{'' if how != 'name' else f', {int(score * 100)}% alike'})")

    print_missed(missed)

    answer = sm.ask(f"\nEnter = link all {len(offers)}   numbers = link only these (e.g. 1 3)   Q = cancel: ").strip().lower()

    if answer in ("q", "n"):
        print("Nothing was linked.")
        return 1

    only = {int(n) for n in re.findall(r"\d+", answer)}                       # 15.4.1: until 15.4.0 numbers meant "leave these out"
    chosen = [offer for number, offer in enumerate(offers, start=1) if number in only or not answer]

    if not chosen:
        print("No number of this list in that answer: nothing was linked.")
        return 1

    used = {}

    for name, link in data["links"].items():
        used.setdefault(link["rom_id"], []).append(name)

    for game, path, rom, score, how in chosen:
        used.setdefault(rom["id"], []).append(game["Name"])

    for game, path, rom, score, how in chosen:
        add_link(data, game, path, rom, len(used[rom["id"]]) > 1)

    save(sm, data)
    sm.plog.info("ROMM     link --all: %d game(s) linked", len(chosen))
    print(f"Linked {len(chosen)} game(s). Nothing was sent yet:  romm list  (changes nothing), then  romm sync")
    return 0


def add_link(data, game, path, rom, shared=None):
    """Links a game to a ROM. Several saves for one ROM (cards): each keeps its own save slot in RomM."""
    if shared is None:
        shared = any(link["rom_id"] == rom["id"] for name, link in data["links"].items() if name != game["Name"])

    link = {"rom_id": rom["id"], "rom_name": rom.get("name") or rom.get("fs_name"),
            "platform": rom.get("platform_display_name") or rom.get("platform_slug"), "kind": path["kind"]}

    if shared:
        link["slot"] = f"{SLOT} - {path['stem']}"

    data["links"][game["Name"]] = link


REGIONS = {"U": ("usa",), "E": ("europe",), "P": ("japan",)}      # the third letter of a disc code (SLUS, SLES, SLPS)


def sure_by_name(sm, api, data, game, rom, roms):
    """
    16.1 (the user: "should this not be done itself"): may a game be linked by its name without a question? Only when nothing can go wrong with it: exactly the same whole name,
    no other ROM of that name on the system, a ROM that no other save is linked to, another region not named, and no save of it in RomM yet, from nobody. So the first thing
    that happens is that your save goes there; nothing can come back over it. "" = yes, else why not.
    """
    plain = lambda text: re.sub(r"[^a-z0-9]", "", str(text or "").lower().replace("&", "and"))
    words, name = plain(known_name(sm, game) or search_name(game["Name"])), plain(rom.get("name"))

    if not words or words != name:
        return "the names are not exactly the same"

    if is_part(rom):                                       # 16.2: RomM: a game is one file or one folder; loose parts of a packed one are games of their own there
        return "RomM has it only in loose parts (.part1.rar ...): put them in one folder there"

    if sum(plain(one.get("name")) == name for one in roms if not is_part(one)) != 1:
        return "RomM has more than one ROM of that name"

    if any(link.get("rom_id") == rom["id"] for link in data["links"].values()):
        return "another save is linked to that ROM"

    code, file = card_serial(game["Name"]) or "", str(rom.get("fs_name") or "").lower()
    named = {letter for letter, words_of in REGIONS.items() if any(word in file for word in words_of)}

    if code and named and code[2:3] in REGIONS and code[2:3] not in named:
        return "the ROM is of another region"

    try:
        return "RomM has a save of it already" if api.call("GET", "/api/saves", {"rom_id": rom["id"]}) else ""
    except RommError as error:                              # the certain ones are linked all the same
        return f"RomM did not say whether it has a save: {error}"


def linked_by_another(api, data, payload, roms):
    """
    16.7: the save in RomM that another device of yours sent for this very game: made by this program, in its slot, with the name that this device gives the file too. Then the ROM was
    chosen there, and no name has to be compared (the Deck asked about seven games that the PC had linked long ago; RomM.json is never shared). Every such save must belong to one ROM.
    None = there is none. Linking puts nothing in place: two saves that differ are asked about, as always.
    """
    stem = payload["stem"]
    ids = {rom["id"] for rom in roms}

    if getattr(api, "all_saves", None) is None:
        read_all_saves(api)

    found = [s for s in api.all_saves or [] if s["rom_id"] in ids and str(s.get("slot") or "").split(" - ")[0] == SLOT and s.get("emulator") == SLOT and not s.get("missing_from_fs")
             and re.sub(r"\s*\[\d{4}-\d\d-\d\d[^\]]*\]$", "", Path(str(s.get("file_name") or "")).stem) == stem]

    if len({(s["rom_id"], s["slot"]) for s in found}) != 1 or any(link.get("rom_id") == found[0]["rom_id"] and slot_of(link) == found[0]["slot"] for link in data["links"].values()):
        return None

    return found[0]


def sure_links(sm, api, data, games, settings, platform):
    """
    15.3.0: links by itself the games whose ROM in RomM is certain: the same Switch title ID or GameCube game code. 16.1: also by the name alone, when nothing can
    go wrong (sure_by_name). Any other match by name could put a save on the wrong game: those are counted for 'romm link --all'.
    Returns (names linked now, how many more a name suggests).
    """
    todo = []

    for game in sm.available_games(games, settings, platform):
        if game["Name"] in data["links"] or not any(game["Name"].startswith(prefix) for prefix, _ in PLATFORM_OF_PREFIX):
            continue

        payload, _ = save_payload(sm, game, settings, platform)

        if payload is not None:
            todo.append((game, payload))

    if not todo:
        return [], 0

    own = lambda game: next((s for prefix, s in PLATFORM_OF_PREFIX if game["Name"].startswith(prefix)), set())
    slugs = set().union(*(own(game) for game, _ in todo))
    by_platform = {}

    for rom in (all_roms(api, slugs) if slugs else []):
        by_platform.setdefault(rom.get("platform_slug"), []).append(rom)

    linked, maybe, unsure, parts = [], 0, [], []

    for game, payload in todo:
        roms = [r for slug in own(game) for r in by_platform.get(slug, [])]
        theirs = linked_by_another(api, data, payload, roms)      # 16.7

        if theirs:
            add_link(data, game, payload, next(rom for rom in roms if rom["id"] == theirs["rom_id"]))
            data["links"][game["Name"]].update({"slot": theirs["slot"]} if theirs["slot"] != SLOT else {})
            linked.append(game["Name"])
            sm.plog.info("ROMM     linked as on another device: %s", game["Name"])
            continue

        rom, score, how = suggest(game, roms, known_name(sm, game))

        if not rom:
            continue

        why = "" if score >= 1.0 and how != "name" else sure_by_name(sm, api, data, game, rom, roms)

        if not why:
            add_link(data, game, payload, rom)
            linked.append(game["Name"])
        else:
            maybe += 1
            unsure.append(known_name(sm, game) or game["Name"])
            parts += [unsure[-1]] if is_part(rom) else []
            sm.plog.info("ROMM     not linked by itself: %s -> %s (%s)", known_name(sm, game) or game["Name"], rom.get("name"), why)

    if linked:
        save(sm, data)

    try:                                                    # 16.2: the panels say that something waits here; it stood only in the log
        sm.write_json_atomic(sm.state_path("romm-maybe.json"), {"games": unsure, "parts": parts}, ensure_ascii=False)
    except Exception:
        sm.passed_over("the uncertain RomM games were not written down")

    return linked, maybe


def auto_sync(sm, settings, platform, games, when=""):
    """
    14.8.6: the sync that runs by itself when 'RommAutoSync' is on (after Sync all; before and after a Steam launch).
    Only the linked games among `games`. Sends and fetches what has changed on one side only; a save changed on both
    sides is only written to the log (choose with  romm sync). Never asks anything. Returns a short summary or None.
    """
    data = load(sm)
    after_sync_all = when == "after Sync all"               # 15.3.0: only then are new games linked (it reads RomM's ROM lists)

    if not (data["address"] and data["token"] and (data["links"] or after_sync_all)):
        return None

    if not after_sync_all and not [g for g in games if isinstance(g, dict) and g.get("Name") in data["links"]]:
        return None

    log = getattr(sm, "log", None) or sm.plog
    device_name = sm.get_device_name(settings, platform)
    api = Api(data["address"], data["token"], timeout=AUTO_TIMEOUT)

    try:
        api.call("GET", "/api/heartbeat")
    except RommError as error:
        log.warning("RomM auto sync%s skipped: %s", f" ({when})" if when else "", error)
        return "RomM not reachable"

    new, maybe = [], 0

    if after_sync_all:
        try:
            new, maybe = sure_links(sm, api, data, games, settings, platform)

            if new:
                log.info("RomM: linked by itself (the same title ID, game code or whole name): %s", ", ".join(new))

            if maybe:
                log.info("RomM: %d more game(s) look like a ROM there, but it is not certain: More tools > RomM shows them and asks", maybe)
        except Exception as error:                     # linking never stops the sync of the games already linked
            log.warning("RomM: new links skipped (%s)", error)

    linked = [g for g in games if isinstance(g, dict) and g.get("Name") in data["links"] and not sm.shrunk(device_name, g["Name"])]      # 16.0: nor to RomM

    if not linked:
        return f"{maybe} could be linked by name (romm link --all)" if maybe else "nothing linked yet"

    if len(linked) > 3:
        read_all_saves(api)

    counts = {"linked": len(new), "sent": 0, "fetched": 0, "both changed": 0, "gone here": 0, "failed": 0}

    for game in linked:
        name = game["Name"]

        try:
            what, text, details = plan_one(sm, api, data, game, settings, platform)

            if what == "same" and data["base"].get(name) != details["local"]:
                data["base"][name] = details["local"]
                save(sm, data)

            if what in ("conflict", "gone"):
                counts["both changed" if what == "conflict" else "gone here"] += 1
                log.warning("RomM: %s %s - left as it is; choose with  romm sync", name,
                            "changed here and in RomM" if what == "conflict" else "is gone here since the last sync")
                continue

            if what not in ("upload", "download"):
                continue

            result = do_upload(sm, api, data, game, details) if what == "upload" else do_download(
                sm, api, data, game, details, settings, platform, device_name)
            ok = not result.startswith("NOT")
            counts["failed" if not ok else ("sent" if what == "upload" else "fetched")] += 1
            (log.info if ok else log.warning)("RomM: %s: %s", name, result)
        except Exception as error:                     # one game's problem never stops the others or the launch
            counts["failed"] += 1
            log.warning("RomM: %s: failed (%s)", name, error)

    summary = ", ".join(f"{n} {k}" for k, n in counts.items() if n) or "everything in step"
    log.info("RomM auto sync%s: %s", f" ({when})" if when else "", summary)
    return summary


def unlink_gone(sm, api, data, by_name, settings, platform):
    """
    14.8.7: romm unlink --gone. Lists every linked save that is GONE HERE (synced before, deleted or merged here since)
    and, after a yes, removes those links on this device. Nothing is deleted in RomM or here.
    """
    gone = []

    for name in sorted(data["links"]):
        if name not in by_name:
            continue

        try:
            what, _, _ = plan_one(sm, api, data, by_name[name], settings, platform)
        except RommError as error:
            print(f"  {name}: could not be checked ({error})")
            continue

        if what == "gone":
            gone.append(name)

    if not gone:
        print("No linked save is GONE HERE. Nothing was changed.")
        return 0

    print(f"\nGONE HERE on this device ({len(gone)}): the save was synced before and is not here any more.")

    for name in gone:
        print(f"  - {name}  ->  {data['links'][name].get('rom_name')}")

    if sm.ask(f"\nUnlink these {len(gone)}? RomM keeps its copies; nothing is deleted. [y/N]: ").strip().lower() != "y":
        print("Nothing was changed.")
        return 1

    for name in gone:
        data["links"].pop(name, None)
        data["base"].pop(name, None)
        sm.plog.info("ROMM     %s unlinked (GONE HERE)", name)

    save(sm, data)
    print(f"Unlinked {len(gone)}. RomM still holds their saves.")
    return 0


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

        if action == "linkall" or (action == "link" and getattr(args, "all", False)):
            return link_all(sm, api, data, config, settings, platform, (getattr(args, "game", None) or "").lower())

        if action == "unlink" and getattr(args, "gone", False):
            return unlink_gone(sm, api, data, by_name, settings, platform)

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

            payload, why = save_payload(sm, game, settings, platform)

            if payload is None:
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
                                           "platform": rom.get("platform_display_name") or rom.get("platform_slug"),
                                           "kind": payload["kind"]}        # 14.8.6: file, or zip for a folder save

                    if any(l["rom_id"] == rom["id"] for n, l in data["links"].items() if n != name):
                        data["links"][name]["slot"] = f"{SLOT} - {payload['stem']}"     # 14.8.4: another card of this game is linked
                    save(sm, data)
                    sm.plog.info("ROMM     %s linked to ROM %s (%s)", name, rom["id"], data["links"][name]["rom_name"])
                    print(f"{name}  <->  {data['links'][name]['rom_name']}. Nothing was sent yet:  romm sync")
                    return 0

                term = pick

        if action == "update":           # 15.3.1: link new games (certain ones by themselves, name matches asked), then sync
            new, maybe = sure_links(sm, api, data, config["Games"], settings, platform)

            if new:
                sm.plog.info("ROMM     update: linked by itself: %s", ", ".join(new))
                print(f"Linked by themselves ({len(new)}, the same title ID, game code or disc code):")

                for name in new:
                    print(f"   {name}  ->  {data['links'][name].get('rom_name')}")
            else:
                print("No new certain match (title ID, game code or disc code).")

            if maybe:
                print(f"\n{maybe} more game(s) match a ROM by name - choose which to link:")
                link_all(sm, api, data, config, settings, platform)

            action = "sync"
            print("\nNow the sync of every linked save:")

        if action in ("list", "sync"):
            if not data["links"]:
                print('Nothing is linked yet:  python savemanager.py romm link "<game>"')
                return 0

            wanted = (getattr(args, "game", None) or "").lower()
            plans = []

            if len([name for name in data["links"] if wanted in name.lower()]) > 3:
                read_all_saves(api)

            for name in sorted(data["links"]):
                if wanted and wanted not in name.lower():
                    continue

                if name not in by_name:
                    plans.append((name, "skip", "not in Games.json on this device any more", {}))
                    continue

                plans.append((name,) + plan_one(sm, api, data, by_name[name], settings, platform))

            words = {"upload": "send to RomM", "download": "fetch from RomM", "conflict": "BOTH CHANGED", "same": "in step",
                     "nothing": "nothing to do", "skip": "skipped", "gone": "GONE HERE"}
            print()

            for name, what, text, details in plans:
                print(f"  {words[what]:<16} {name}  ->  {data['links'][name].get('rom_name')}   ({text}){age_note(what, details)}")

            for name, what, _, details in plans:
                if what == "same" and data["base"].get(name) != details["local"]:
                    data["base"][name] = details["local"]
                    save(sm, data)

            todo = [p for p in plans if p[1] in ("upload", "download", "conflict", "gone")]

            if action == "list" or not todo:
                print("\n  Nothing was changed." if action == "list" else "\n  Everything linked is in step.")
                return 0

            yes = getattr(args, "yes", False)

            if not yes and sm.ask(f"\nGo ahead with {len([p for p in todo if p[1] not in ('conflict', 'gone')])} transfer(s)? [y/N]: ").strip().lower() != "y":
                print("Nothing was changed.")
                return 1

            for name, what, text, details in todo:
                game = by_name[name]

                if what == "gone":                       # 14.8.6: never fetched without your choice
                    pick = "" if yes else sm.ask(f"{name}: the save here is gone since the last sync.  F = fetch RomM's copy   "
                                                 f"Enter = leave it gone (RomM keeps its copy): ").strip().lower()

                    if pick != "f":
                        print(f"  {name}: left as it is (not fetched; RomM keeps its copy)")
                        continue

                    what = "download"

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

        print("Use: romm pair | status | link <game> | unlink <game> | unlink --gone | list | sync [--yes]")
        return 1
    except RommError as error:
        print(str(error))
        return 1
