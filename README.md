> 📡 **free trading signals — daily picks** · [open →](https://194-242-56-10.sslip.io/m/gh)

# PangYa Map Toolkit

**The first open toolkit that lets you edit PangYa course maps and load them back into the game.** Bring a `.pet` map into Blender, edit the terrain, export it, and run it in your PangYa client — something the community has wanted for years.

> ⚠️ **No game assets in this repo.** Only **tools** are shipped here. The PangYa client, `.pak` archives, `.pet`/`.dds` files, and other game data are copyrighted by Ntreev/GamePot and are **not included**. These tools are meant for files you already own.

---

## What it does

PangYa guards map files with three layers of protection, and this toolkit handles all of them:

1. **The `.pet` mesh format** — previously there was no exporter anywhere, only importers and viewers. We built the first one (Blender → `.pet`), with a round-trip that has been proven byte-identical to the original.
2. **The integrity check (`updatelist`)** — the client rejects any file whose size or checksum doesn't match an encrypted `updatelist`. We reimplemented its XTEA crypto and its **proprietary CRC32** (poly `0x04C11DB7`), so a matching `updatelist` can be regenerated automatically.
3. **The patch download (Fiddler)** — instead of using Fiddler, we serve the modified `updatelist` locally and route just that one URL through **rugburn**.

### What we discovered along the way
- PangYa's `fcrc` is a CRC32 using the **non-reflected** polynomial `0x04C11DB7` — that's why no standard CRC32 would match.
- The renderer is **sensitive to triangle corner order** (provoking-vertex dependency): reordering the 3 vertices of a face makes overlapping decal faces (fairway/green) render as transparent triangles. The exporter restores the original corner order automatically.

---

## Components

| Folder | What |
|--------|------|
| `blender-addon/pet-source_tools/` | Blender addon: **import and export** PangYa `.pet`/`.mpet`. The exporter (`export_mpet.py`) is new. |
| `blender-scripts/` | Helpers for Blender's *Scripting* tab: `place_map.py` (auto-place a whole hole from its `.gbin`), `extract_tex.py` (pull DDS textures), `add_sky.py` (procedural sky for screenshots). |
| `tools/` | Python toolkit: updatelist crypto, proprietary CRC32, `.pak` read/extract, surgical `.pet` editing, snap-to-reference, local server. |
| `bin/` | The **GUI app**, distributed as a compiled **`.exe` only** (closed source). An optional convenience front-end — everything works without it. |
| `rugburn/` | Config and launcher that route the `updatelist` URL to the local server (a Fiddler replacement). |
| `docs/` | Step-by-step guides — see [`BLENDER_GUIDE.md`](docs/BLENDER_GUIDE.md) and [`WORKFLOW.md`](docs/WORKFLOW.md). |

---

## The map-editing pipeline

```
   Blender                 tools/                       game
 ┌──────────┐   export   ┌─────────────┐   repack   ┌──────────────┐
 │ edit the │ ─────────► │ .pet (auto- │ ─────────► │ ProjectG.exe │
 │ terrain  │            │  snapped)   │  into .pak │  loads it    │
 └──────────┘            └─────────────┘            └──────────────┘
                               │  updatelist regen (size + fcrc)
                               ▼
                       local server  ◄── rugburn routes the updatelist URL
```

1. **Edit** — import a map `.pet` into Blender, move or sculpt the terrain, then **export**. The exporter snaps any unedited geometry back to the original (eliminating float noise) and restores corner order, so only your edit ends up different.
2. **Repack** — put the edited `.pet` back into its `.pak` (CompactPak GUI).
3. **Updatelist** — regenerate the encrypted `updatelist` so size+`fcrc` match
   your new `.pak` (`tools/update_one.py` for one file, seconds).
4. **Serve + play** — run the local updatelist server, apply the rugburn config,
   launch `ProjectG.exe`.

Full details in [`docs/WORKFLOW.md`](docs/WORKFLOW.md).

---

## Quick start

**Requirements:** Blender 2.8+ (tested on 3.4), Python 3.x, and (for the GUI)
Visual Studio 2022 with the C++ toolset.

1. **Install the Blender addon:** copy `blender-addon/pet-source_tools/` into your
   Blender `scripts/addons/` folder and enable *"PangYa Model"* in Preferences →
   Add-ons. You now get **File → Import/Export → PangYa Model**.
2. **Python tools:** run from `tools/` (no dependencies beyond the standard
   library). Example — regenerate the updatelist entry for one `.pak`:
   ```
   cd tools
   python update_one.py ProjectG_Jp_Pink.pak
   ```
3. **GUI (optional):** download the app `.exe` from the **Releases** page and keep
   it next to the `tools/` folder (its Server/Rugburn buttons run the Python
   helpers). It's a convenience only — the steps above work without it.

New to the map workflow? Start with [`docs/BLENDER_GUIDE.md`](docs/BLENDER_GUIDE.md).

---

## Credits

- **Blender `.pet` importer** — "PangYa Model" addon by **John Chadwick**, extended
  by **Acrisio Filho**. The exporter in this repo builds on their import code.
- **rugburn** `pangbox/rugburn`.
- **`.pak` engine** — C++ port of the author's own **RePak**.
- Community references: `retreev` (PangLib, PETViewer).

Third-party components keep their original licenses; see each folder.

## License

- **Open components** — the Python tools (`tools/`, `blender-scripts/`), the
  Blender addon, configs and docs — are licensed under **GPL-3.0**
  (see [`LICENSE`](LICENSE)). Third-party parts keep their own licenses.
- **GUI app (`bin/`)** — distributed as a **closed-source binary** (`.exe` only),
  free to use. It launches the open Python tools as separate processes (no
  linking), so it isn't a derivative of the GPL code.


---

### 📡 Daily signals

- free trading signals — daily picks → https://194-242-56-10.sslip.io/m/gh
- [Get the picks →](https://194-242-56-10.sslip.io/m/gh)
