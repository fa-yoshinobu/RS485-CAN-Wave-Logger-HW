"""Rebuild the browser viewer models (enclosure/viewer/models/*.js) from this repo's 3D data.

usage: python scripts/build_viewer_models.py
needs: cadquery-ocp (pip install cadquery-ocp) for STEP sources; KiCad 10 kicad-cli for PCB sources.
Each model is a GLB, gzip-compressed and base64-encoded into a script, so enclosure/viewer/index.html
works when opened straight from disk."""
import base64
import gzip
import os
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "enclosure/viewer/models"
# name: (kind, source, option) - kind "step" (option: top-level component to leave out), "pcb" or "glb".
SOURCES = {
    # The assembly STEP's PCBA has no colours; the viewer shows the KiCad export in its place.
    "rs485": ("step", "enclosure/3d-models/Wave-Logger-Assembly.step", "PCBA including silkscreen"),
    "rs485-pcba": ("pcb", "pcb/RS485-CAN-Wave-Logger.kicad_pcb", None),
}


def step_to_glb(step, glb, drop=None):
    """Colored assembly STEP to Y-up GLB in metres, keeping part names."""
    from OCP.BRepMesh import BRepMesh_IncrementalMesh
    from OCP.IFSelect import IFSelect_RetDone
    from OCP.Message import Message_ProgressRange
    from OCP.RWGltf import RWGltf_CafWriter
    from OCP.RWMesh import RWMesh_CoordinateSystem_Yup, RWMesh_CoordinateSystem_Zup
    from OCP.STEPCAFControl import STEPCAFControl_Reader
    from OCP.TCollection import TCollection_ExtendedString
    from OCP.TDataStd import TDataStd_Name
    from OCP.TDocStd import TDocStd_Document
    from OCP.XCAFDoc import XCAFDoc_DocumentTool
    from OCP.collections import IndexedDataMap_TCollection_AsciiString_TCollection_AsciiString as FileInfo
    from OCP.collections import Sequence_TDF_Label

    doc = TDocStd_Document(TCollection_ExtendedString("BinXCAF"))
    reader = STEPCAFControl_Reader()
    reader.SetColorMode(True)
    reader.SetNameMode(True)
    assert reader.ReadFile(str(step)) == IFSelect_RetDone and reader.Transfer(doc), step
    shapes = XCAFDoc_DocumentTool.ShapeTool_s(doc.Main())
    roots = Sequence_TDF_Label()
    shapes.GetFreeShapes(roots)
    if drop:
        parts = Sequence_TDF_Label()
        shapes.GetComponents_s(roots.Value(1), parts)
        found = 0
        for i in range(1, parts.Length() + 1):
            attr = TDataStd_Name()
            if parts.Value(i).FindAttribute(TDataStd_Name.GetID_s(), attr) and attr.Get().ToExtString() == drop:
                shapes.RemoveComponent(parts.Value(i))
                found += 1
        assert found == 1, f"component {drop!r} not found in {step}"
        shapes.UpdateAssemblies()
    for i in range(1, roots.Length() + 1):
        BRepMesh_IncrementalMesh(shapes.GetShape_s(roots.Value(i)), .06, False, .24, False)
    writer = RWGltf_CafWriter(str(glb), True)
    writer.SetMergeFaces(True)
    conversion = writer.ChangeCoordinateSystemConverter()
    conversion.SetInputCoordinateSystem(RWMesh_CoordinateSystem_Zup)
    conversion.SetOutputCoordinateSystem(RWMesh_CoordinateSystem_Yup)
    assert writer.Perform(doc, FileInfo(), Message_ProgressRange()), step


def pcb_to_glb(pcb, glb):
    kicad = os.environ.get("KICAD_CLI", r"C:\Program Files\KiCad\10.0\bin\kicad-cli.exe")
    subprocess.run([kicad, "pcb", "export", "glb", "--force", "--subst-models", "--include-silkscreen",
                    "--include-soldermask", "--include-pads", "-o", str(glb), str(pcb)], check=True,
                   env={**os.environ, "PCB_RULE_ROOT": os.environ.get("PCB_RULE_ROOT", str(ROOT.parent / "PCB_Rule"))})


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        for name, (kind, source, option) in SOURCES.items():
            src, glb = ROOT / source, Path(tmp) / f"{name}.glb"
            if kind == "step":
                step_to_glb(src, glb, option)
            elif kind == "pcb":
                pcb_to_glb(src, glb)
            else:
                glb = src
            data = glb.read_bytes()
            assert data[:4] == b"glTF", f"{glb} is not a GLB"
            packed = base64.b64encode(gzip.compress(data, 9, mtime=0)).decode()
            (OUT / f"{name}.js").write_text(f'VIEWER_MODELS["{name}"]="{packed}";\n', newline="\n")
            print(f"{name}.js  {len(data) // 1024} KiB GLB -> {len(packed) // 1024} KiB")


if __name__ == "__main__":
    main()
