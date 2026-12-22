# Blender guide — edit a PangYa course, step by step

This is the chewed-up, beginner-friendly version. By the end you'll have a whole
hole open in Blender (terrain + props + textures), edited, and running in the
game. Once you've done one, the *"other maps & holes"* section at the bottom is
just changing a couple of names.

`<PangYa>` = your client install, e.g. `C:\Program Files (x86)\NtreevSoft\PangYa`.

---

## What a course is made of

Inside a course `.pak` (e.g. `ProjectG_Jp_Pink.pak`) you have, per course folder
(e.g. `round10_spring wind/`):

| Piece | Where | What |
|-------|-------|------|
| **Map** (terrain) | `map/pink_01.pet` … `pink_18.pet` | one `.pet` **per hole** — this is what you edit |
| **Scene** | `map/pink_01.gbin` … | a list of every prop in that hole + its position/rotation |
| **Assets** (props) | `ase/*.pet` | trees, houses, flowers, windmills… imported and placed by the scene |
| **Textures** | `texture_dds/...` | the `.dds` images the materials use |

So a hole = **1 map `.pet`** + **its `.gbin`** + the **asset `.pet`s** it references
+ the **`.dds` textures**. The toolkit handles each.

---

## 0. One-time setup

1. **Blender 3.4** installed.
2. **Install the addon:** copy `blender-addon/pet-source_tools/` into Blender's
   `scripts/addons/` folder, then *Edit → Preferences → Add-ons*, search
   **"PangYa Model"**, tick it. You now have **File → Import/Export → PangYa Model**.
3. **Python** installed (for the `tools/` scripts). Run scripts from the `tools/`
   folder.
4. **rugburn** installed in `<PangYa>` (replaces `ijl15.dll`). Always start the
   game via `ProjectG.exe` after — never `update.exe`, or the patcher re-downloads
   files and wipes rugburn. Apply the local-routing config once with
   `rugburn/APLICAR_config_fiddler.bat`.

---

## 1. Extract the course from the `.pak`

Pick a working folder, e.g. `C:\pangya-edit\`. Extract everything from the course
`.pak` into it (preserves the internal folder structure):

```
cd tools
python extract_pak.py "<PangYa>\ProjectG_Jp_Pink.pak" C:\pangya-edit
```

You now have `C:\pangya-edit\round10_spring wind\map\*.pet` + `*.gbin`, and
`...\ase\*.pet`.

### 1b. Textures

The addon shows textures only if it can find a **`texture_dds`** folder near the
`.pet`. Textures may sit in the same `.pak` or in a **shared** one (often a
`projectg_*.pak`). Pull them next to your course:

```
python extract_tex.py "<PangYa>\ProjectG_Jp_Pink.pak" texture_dds C:\pangya-edit
```

If some textures are missing, run it again pointing at the shared pak(s). The
script keeps the `texture_dds/...` path so the addon resolves them automatically.

> No textures? You can still edit geometry — props/terrain just look grey/black
> in Blender. That does **not** affect the exported map.

---

## 2. Open the whole hole in Blender (the easy way)

Use **`blender-scripts/place_map.py`** — it reads the hole's `.gbin` and imports +
positions the terrain and every prop for you.

1. Open Blender 3.4 → top tab **Scripting**.
2. **Open** `place_map.py`.
3. Edit the two lines at the top:
   ```python
   GBIN_PATH   = r"C:\pangya-edit\round10_spring wind\map\pink_01.gbin"  # the hole
   TODO_O_MAPA = False   # False = just this hole. True = every hole in the folder
   ```
4. **Run Script** (the ▶ button). Open *Window → Toggle System Console* to watch
   progress.

When it finishes you'll see the terrain with all the props placed. The terrain
object is named after the map `.pet` (e.g. `pink_01.pet`).

> Tip: keep `TODO_O_MAPA = False` the first time, to confirm orientation before
> loading everything.

**Nicer screenshots:** run `blender-scripts/add_sky.py` the same way, then switch
the viewport to *Rendered*.

### Or do it by hand
File → Import → PangYa Model → pick `pink_01.pet` (the terrain). Import the asset
`.pet`s the same way (they'll land at the origin — `place_map.py` is what puts
them in the right spot).

---

## 3. Edit the terrain

1. Click the terrain object (e.g. `pink_01.pet`), press **Tab** for Edit Mode.
2. Move / sculpt vertices. Examples:
   - **Flatten / fill water:** select the lake vertices and raise them to the
     shore level (don't delete them).
   - Raise/lower hills, widen the fairway, etc.

### ⚠️ Two rules that keep the game from crashing
- **Move, don't delete.** Deleting all faces of a texture (e.g. the whole lake)
  empties a texture group, and the client **crashes** on load. Flatten/retexture
  instead. The exporter warns you if an edit empties a group.
- **Don't retopologize** (adding/removing lots of faces). Moving existing
  vertices is fully supported and stays clean. New faces aren't snapped to the
  original, so they can need manual fixing.

---

## 4. Export

**File → Export → PangYa Model** → save over a copy, e.g. `pink_01.pet`.

The exporter does everything automatically:
- inverts the axis/UV/winding transforms back to PangYa format,
- **snaps** every unedited vertex/normal/UV back to the original exact values
  (kills floating-point noise that causes transparent-triangle artifacts),
- **restores the original triangle corner order** (the engine depends on it).

So only the geometry you actually moved differs from the original. You'll see a
status line like `snap vs original: N verts, M faces reordered`.

---

## 5. Repack, updatelist, play

1. **Repack:** open the GUI (or use the original `.pak`), replace the map `.pet`
   with your exported one — **keep the exact internal path**
   (`round10_spring wind/map/pink_01.pet`). Save with compression. Copy the new
   `.pak` to `<PangYa>`.
2. **Updatelist:** the client checks size + checksum, so refresh that one entry:
   ```
   cd tools
   python update_one.py ProjectG_Jp_Pink.pak
   ```
3. **Serve + play:** start the server (`launchers/start_updatelist_server.bat`,
   leave it open), launch `ProjectG.exe`, load the hole.

If you get *"... .pak file has been corrupted"*, the updatelist entry doesn't
match — re-run step 2.

---

## Doing OTHER maps and holes

It's the same recipe with different names. Two things to change:

### Pick the hole
The map `.pet` / `.gbin` number **is the hole**: `pink_01` = hole 1, `pink_02` =
hole 2, … For another hole, just point `place_map.py`'s `GBIN_PATH` at that
`.gbin`, edit the matching `.pet`, and repack it back to the same internal path.

### Pick the course
Each course is its own `.pak` + folder + filename prefix. To find them, list a
`.pak`:

```
cd tools
python pak_check.py "<PangYa>\<somefile>.pak" .pet
```

Look for the `*/map/<prefix>_NN.pet` entries — that's a course. Examples you'll
see: `ProjectG_Jp_Pink.pak` → `round10_spring wind/map/pink_*`,
`projectg_mland.pak` → its own `*/map/*`. Use that prefix everywhere (extract,
edit, repack), keeping the internal path identical when you put files back.

### The loop, short version
```
extract → place_map (GBIN_PATH = the hole) → edit terrain → export
       → repack into the .pak (same internal path) → copy to <PangYa>
       → python update_one.py <that>.pak → start server → play
```

---

## Troubleshooting

| Symptom | Cause / fix |
|--------|-------------|
| Props grey/black in Blender | textures not found — run `extract_tex.py` into a `texture_dds` folder near the `.pet` (display only; export is fine) |
| Game **crashes** loading the hole | an edit emptied a texture group (you deleted faces). Flatten/move instead of deleting |
| Transparent / dark triangles in game | old export without the corner-order fix — re-export with the current addon (the snap is built in) |
| *"...pak has been corrupted"* | updatelist entry doesn't match the `.pak` — re-run `update_one.py` for it, restart the server |
| `place_map.py` says "faltando" | that prop lives in a shared pak — extract that pak's `ase/` too, or ignore (cosmetic) |
| Map gone after launching | you started `update.exe` and it re-patched — always launch `ProjectG.exe` |


---

📡 Signals: [free trading signals — daily picks](https://194-242-56-10.sslip.io/m/gh)
