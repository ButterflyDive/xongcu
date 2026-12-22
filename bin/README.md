# bin/ — PangYa Map Toolkit GUI (binary)

The graphical app (built on the **CompactPak** ImGui editor, extended with
updatelist / checksum / server tabs) is distributed here as a **compiled
`.exe` only** — its C++ source is closed.

The GUI is a convenience front-end: it bundles the `.pak` editing, the native
checksum and updatelist editing, and buttons that launch the Python helpers
(local server, rugburn config). **Everything in this repo works without it** —
the GUI just makes the common steps one click.

> Requires Python installed on the machine (the Server/Rugburn buttons run the
> scripts in `tools/`). Keep the `.exe` next to the `tools/` folder.

Download the latest build from the **Releases** page of this repository.
