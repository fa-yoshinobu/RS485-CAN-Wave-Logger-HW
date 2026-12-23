"""Export and check the production Gerber/drill ZIP with KiCad 10's Python.

Windows: & 'C:/Program Files/KiCad/10.0/bin/python.exe' scripts/export_fabrication.py

Stops before writing anything if ERC has errors or DRC (with schematic parity) reports
violations, unconnected items or parity differences. The PCBA BOM and CPL are maintained by
hand (the CPL carries JLCPCB rotation offsets); this script checks them against the board.
Outputs: manufacturing/Rev<n>/<project>-Rev<n>-Gerber.zip and
docs/verification/Rev<n>/<project>-Rev<n>-{DRC.json,ERC.rpt,validation.txt}.
<n> comes from the board title block; put the BOM and CPL of that Rev in manufacturing/Rev<n>/ first.
The ordered manufacturing/Rev1/ is an archive: this script refuses to write there.
"""
import argparse, csv, hashlib, json, shutil, subprocess, sys, tempfile, zipfile
from pathlib import Path

import pcbnew as k

# Plot the silkscreen with solder-mask openings removed (matches the verified production ZIP).
SUBTRACT_MASK_FROM_SILK = True

ROOT = Path(__file__).resolve().parents[1]
PCB_DIR = ROOT / "pcb"
PROJECT = next(PCB_DIR.glob("*.kicad_pro")).stem
BOARD = PCB_DIR / f"{PROJECT}.kicad_pcb"
SCH = PCB_DIR / f"{PROJECT}.kicad_sch"
ORDERED = {"1"}  # Revs already ordered; their files must never change


def check(ok, msg):
    if not ok:
        sys.exit("ERROR: " + msg)


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def run(cli, *args):
    r = subprocess.run([str(cli), *map(str, args)], capture_output=True, text=True)
    check(r.returncode == 0, f"kicad-cli {' '.join(map(str, args[:3]))} failed:\n{r.stdout}{r.stderr}")


def rows(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--kicad-cli", type=Path,
                    default=shutil.which("kicad-cli") or Path(sys.executable).with_name("kicad-cli.exe"))
    args = ap.parse_args()
    board = k.LoadBoard(str(BOARD))
    rev = board.GetTitleBlock().GetRevision().strip()
    check(rev not in ORDERED, f"Rev{rev} is already ordered; raise the Rev in the title blocks first")
    label = f"{PROJECT}-Rev{rev}"
    MFG = ROOT / "manufacturing" / f"Rev{rev}"
    REPORTS = ROOT / "docs" / "verification" / f"Rev{rev}"
    bom_path, cpl_path = MFG / f"{label}-PCBA-BOM.csv", MFG / f"{label}-PCBA-CPL.csv"
    check(bom_path.exists() and cpl_path.exists(), f"missing {bom_path.name} or {cpl_path.name}")
    sources = [BOARD, SCH, BOARD.with_suffix(".kicad_pro")]
    before = [sha(p) for p in sources]
    report = [label, f"KiCad {k.GetBuildVersion()}"] + [f"{p.name} SHA256 {h}" for p, h in zip(sources, before)]

    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        # ERC / DRC gate
        run(args.kicad_cli, "sch", "erc", "--severity-error", "--exit-code-violations", "-o", tmp / "erc_err.rpt", SCH)
        run(args.kicad_cli, "sch", "erc", "-o", tmp / "erc.rpt", SCH)
        run(args.kicad_cli, "pcb", "drc", "--schematic-parity", "--refill-zones", "--format", "json",
            "-o", tmp / "drc.json", BOARD)
        drc = json.loads((tmp / "drc.json").read_text(encoding="utf-8"))
        counts = {key: len(drc.get(key, [])) for key in ("violations", "unconnected_items", "schematic_parity")}
        check(not any(counts.values()), f"DRC not clean: {counts}")
        check([sha(p) for p in sources] == before, "DRC changed the design files; save in KiCad and rerun")
        report.append("ERC: 0 errors. DRC: 0 violations, 0 unconnected items, 0 schematic parity differences.")

        # BOM / CPL against the board
        bom = rows(bom_path)
        refs = [r.strip() for row in bom for r in row["Designator"].split(",")]
        check(len(refs) == len(set(refs)), "duplicate designators in BOM")
        cpl = {row["Designator"]: row for row in rows(cpl_path)}
        check(set(cpl) == set(refs), f"BOM/CPL designators differ: {sorted(set(cpl) ^ set(refs))}")
        fps = {fp.GetReference(): fp for fp in board.GetFootprints()}
        po = board.GetPlotOptions()
        origin = board.GetDesignSettings().GetAuxOrigin() if po.GetUseAuxOrigin() else k.VECTOR2I(0, 0)
        paste = 0
        for ref in refs:
            check(ref in fps, f"{ref} in BOM but not on board")
            fp, row = fps[ref], cpl[ref]
            check(fp.GetLayer() == k.B_Cu and row["Layer"].strip().lower() == "bottom", f"{ref}: not a bottom placement")
            check(not fp.IsDNP(), f"{ref}: DNP on board but in BOM")
            x = k.ToMM(fp.GetPosition().x - origin.x)
            y = -k.ToMM(fp.GetPosition().y - origin.y)
            check(abs(float(row["Mid X"]) - x) < 0.001 and abs(float(row["Mid Y"]) - y) < 0.001,
                  f"{ref}: CPL position {row['Mid X']},{row['Mid Y']} != board {x:.4f},{y:.4f}")
            paste += sum(1 for p in fp.Pads() if p.IsOnLayer(k.B_Paste))
        report.append(f"PCBA: {len(bom)} BOM lines, {len(refs)} bottom placements; CPL positions match the board.")

        # Work copy: paste only on factory-assembled pads, production plot options
        work = tmp / "work"
        shutil.copytree(PCB_DIR, work, ignore=shutil.ignore_patterns(".history", "*.lck"))
        wb = k.LoadBoard(str(work / BOARD.name))
        for fp in wb.GetFootprints():
            if fp.GetReference() in refs:
                continue
            for pad in fp.Pads():
                layers = pad.GetLayerSet()
                if layers.Contains(k.B_Paste):
                    layers.RemoveLayer(k.B_Paste); pad.SetLayerSet(layers)
        wpo = wb.GetPlotOptions()
        wpo.SetUseGerberProtelExtensions(True)
        wpo.SetSubtractMaskFromSilk(SUBTRACT_MASK_FROM_SILK)
        wb.SetPlotOptions(wpo)
        wb.Save(str(work / BOARD.name))
        out = tmp / "gerber"; out.mkdir()
        run(args.kicad_cli, "pcb", "export", "gerbers", "--board-plot-params", "-o", out, work / BOARD.name)
        run(args.kicad_cli, "pcb", "export", "drill", "--excellon-separate-th", "--drill-origin", "plot",
            "-o", str(out) + "/", work / BOARD.name)

        # Drop an empty top paste layer and keep the job file consistent with the ZIP
        for f in out.glob("*F_Paste*"):
            check(f.read_text().count("D03*") == 0, "top paste openings found; this board is bottom-assembly only")
            f.unlink()
        job = next(out.glob("*.gbrjob"))
        j = json.loads(job.read_text(encoding="utf-8"))
        j["FilesAttributes"] = [a for a in j["FilesAttributes"] if (out / a["Path"]).exists()]
        job.write_text(json.dumps(j, indent=2, ensure_ascii=False), encoding="utf-8")
        flashes = sum(f.read_text().count("D03*") for f in out.glob("*B_Paste*"))
        check(flashes == paste, f"bottom paste openings {flashes} != factory pad count {paste}")
        report.append(f"B.Paste: {flashes} openings, all on factory-assembled pads.")

        zpath = tmp / f"{label}-Gerber.zip"
        files = sorted(out.iterdir())
        with zipfile.ZipFile(zpath, "w", zipfile.ZIP_DEFLATED) as z:
            for f in files:
                z.write(f, f.name)
        with zipfile.ZipFile(zpath) as z:
            check(z.testzip() is None and len(z.namelist()) == len(files), "ZIP integrity failure")
        check([sha(p) for p in sources] == before, "design changed during export; rerun")

        MFG.mkdir(parents=True, exist_ok=True); REPORTS.mkdir(parents=True, exist_ok=True)
        shutil.copy2(zpath, MFG / zpath.name)
        shutil.copy2(tmp / "drc.json", REPORTS / f"{label}-DRC.json")
        shutil.copy2(tmp / "erc.rpt", REPORTS / f"{label}-ERC.rpt")
        report.append(f"Archive: {len(files)} files: " + ", ".join(f.name for f in files))
        for p in (MFG / zpath.name, bom_path, cpl_path):
            report.append(f"{p.name} SHA256 {sha(p)}")
        (REPORTS / f"{label}-validation.txt").write_text("\n".join(report) + "\n", encoding="utf-8")
    print("\n".join(report))


if __name__ == "__main__":
    main()
