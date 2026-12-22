# One line for healthcheck.py (TODO 327, 15.9.0)

`healthcheck.py` is being changed in another worktree. This block belongs in its check of the backups (it reads every file of each
`Current`). Without it that check says "files differ from the fingerprint" of a sound copy that was sent while one place of the game was
missing (`not_counted` in meta.json). Only the message is wrong; nothing is changed or lost.

Old:

```python
            if digest != meta["digest"]:
                bad.append((folder.name, "files differ from the fingerprint"))
```

New:

```python
            if digest != meta["digest"] and not sm.nas_copy_complete(folder, {}):      # 15.9.0: also a record that leaves a place out
                bad.append((folder.name, "files differ from the fingerprint"))
```

Delete this file once the line is in.
