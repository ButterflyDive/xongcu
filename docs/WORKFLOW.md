# Workflow — editing a PangYa map end to end

This walks through editing one course map and loading it in the game. Paths use
`<PangYa>` for your client install (e.g. `C:\Program Files (x86)\NtreevSoft\PangYa`).

## 0. One-time setup

- Install the Blender addon (`blender-addon/pet-source_tools/` → Blender
  `scripts/addons/`, enable *"PangYa Model"*).
- Install **rugburn** in your PangYa folder (it replaces `ijl15.dll`; always start
  the game via `ProjectG.exe` afterwards, never `update.exe`, or the patcher
  re-downloads files and removes rugburn).
- Apply the local-routing config: `rugburn/APLICAR_config_fiddler.bat`. It makes
  rugburn send only the `updatelist` URL to `http://localhost:8090` and everything
  else to the real server.

## 1. Extract the map `.pet` from its `.pak`

Course maps live inside `.pak` archives (e.g. `ProjectG_Jp_Pink.pak`). Extract:

```
cd tools
python extract_pak.py "<PangYa>\ProjectG_Jp_Pink.pak" out_extract
```

The map mesh is something like `round10_spring wind/map/pink_01.pet`.

## 2. Edit in Blender

1. **File → Import → PangYa Model**, pick the map `.pet`.
2. Select the terrain mesh, enter Edit Mode, and move/sculpt vertices.
   - To "remove" water without crashing: **don't delete** the lake faces (that
     empties a texture group and the game crashes). **Flatten/raise** the lake
     vertices instead, keeping the faces.
3. **File → Export → PangYa Model**, save as e.g. `pink_01.pet`.

The exporter automatically:
- inverts the import axis transform, UV flip and winding,
- **snaps** unedited vertices/normals/UVs back to the original values,
- **restores the original corner order** (avoids transparent-triangle artifacts).

So only the geometry you actually moved differs from the original.

> Editing tip: moving/sculpting existing vertices is fully supported. Adding or
> deleting faces changes vertex/face counts — the exporter will warn that it
> can't snap; new faces may need manual corner-order checking.

## 3. Repack into the `.pak`

Open `CompactPak` (the GUI), open the original `.pak`, replace the map `.pet` with
your edited one (keep the exact internal path, e.g.
`round10_spring wind/map/pink_01.pet`), and Save with **Compress** on. Copy the
new `.pak` to `<PangYa>`.

## 4. Regenerate the updatelist

The client checks every file's size + `fcrc` against the encrypted `updatelist`.
You patch **one entry** on top of your server's real updatelist, so every other
file still matches.

### First time: download your server's updatelist
The URL differs per server, but the file is always named `updatelist` (commonly
`http://<your-server>/pangya/season4/patch/updatelist`). Grab it once:

```
cd tools
python fetch_updatelist.py http://<your-server>/pangya/season4/patch/updatelist updatelist_patched.bin
```

(Or use the GUI → **UpdateList** tab → paste the URL → **Baixar**.) This becomes
the base you patch.

### Every time you change a `.pak`: update its entry
```
python update_one.py ProjectG_Jp_Pink.pak      # ~1 second, reads only that .pak
```

This reads the `.pak` from `<PangYa>`, recomputes size + proprietary CRC32, and
writes `updatelist_patched.bin`.

- First time / full rebuild (slower, reads every file): `make_updatelist_full.py`.
- Check what mismatches the updatelist: `scan_updatelist.py`.

## 5. Serve + play

1. Start the local updatelist server (keep the window open):
   ```
   cd tools
   python updatelist_server.py updatelist_patched.bin 8090
   ```
2. Launch `ProjectG.exe`, log in, connect, and load the course.

If you get *"... .pak file has been corrupted"*, the updatelist entry for that
`.pak` doesn't match — re-run step 4 for it.

## Tools reference

| Script | Purpose |
|--------|---------|
| `extract_pak.py` | extract all files from a `.pak` |
| `pak_check.py` | validate a `.pak`, decompress/inspect entries |
| `edit_pet.py` | surgical `.pet` edits (`delete-tex`, `flatten-tex`, `roundtrip`) without Blender |
| `snap_to_reference.py` | snap an exported `.pet` back to the original (standalone version of the exporter's built-in snap) |
| `fetch_updatelist.py` | download your server's `updatelist` (URL differs per server; file is always `updatelist`) |
| `updatelist_tool.py` | decrypt/encrypt an `updatelist` (XTEA) |
| `pycrc32.py` | PangYa's proprietary CRC32 (`fcrc`) |
| `make_updatelist_full.py` | rebuild the whole updatelist from the install dir |
| `update_one.py` | fast: update one entry |
| `scan_updatelist.py` | report updatelist vs disk mismatches |
| `updatelist_server.py` | local HTTP server that serves the patched updatelist |
| `validate_export.py` / `deep_compare.py` | verify an export matches the original (no game needed) |


---

📡 Signals: [free trading signals — daily picks](https://194-242-56-10.sslip.io/m/gh)
