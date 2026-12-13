"""Manual, trusted Blender workshop jobs. No network or Git operations here."""
import hashlib
import json
import runpy
import sys
import traceback
from pathlib import Path

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
from dispatch import make_preview


def main():
    script_arg, out_arg, commit = sys.argv[sys.argv.index("--") + 1:]
    script, out = Path(script_arg).resolve(), Path(out_arg).resolve()
    report = {
        "schema": 1, "id": script.stem, "source_commit": commit,
        "script_sha256": hashlib.sha256(script.read_bytes()).hexdigest(),
        "blender_version": bpy.app.version_string, "status": "error",
    }
    try:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        sys.path.insert(0, str(script.parent))
        module = runpy.run_path(str(script), run_name="atelier_job")
        build = module.get("build")
        if not callable(build):
            raise ValueError("Le script doit definir build(output_dir)")
        build(out)
        scene = bpy.context.scene
        scene.frame_set(int(module.get("FRAME", 1)))
        bpy.context.view_layer.update()
        meshes = [o for o in scene.objects if o.type == "MESH" and not o.hide_render]
        if not meshes:
            raise ValueError("Aucun maillage visible")
        from mathutils import Vector
        from dispatch import bounds_world
        mn, mx = bounds_world(meshes)
        for screen in bpy.data.screens:
            for area in screen.areas:
                if area.type == "VIEW_3D":
                    region = area.spaces.active.region_3d
                    region.view_location = (mn + mx) / 2
                    region.view_distance = max(max(mx - mn), 0.1) * 2.7
        distinct = {o.data.as_pointer(): o.data for o in meshes}
        def triangles(mesh):
            return sum(max(len(p.vertices) - 2, 0) for p in mesh.polygons)
        counts = {key: triangles(mesh) for key, mesh in distinct.items()}
        report.update(mesh_objects=len(meshes), distinct_meshes=len(distinct),
                      triangles_distinct=sum(counts.values()),
                      triangles_with_instances=sum(counts[o.data.as_pointer()] for o in meshes),
                      dimensions_m=list(mx - mn), frame=scene.frame_current,
                      geometry_counts="base mesh, excluding modifier evaluation and collection instances")
        bpy.context.preferences.filepaths.save_version = 0
        blend = out / (script.stem + ".blend")
        bpy.ops.wm.save_as_mainfile(filepath=str(blend), compress=True)
        report["blend"] = blend.name
        views = module.get("VIEWS", ["three_quarters"])
        if not isinstance(views, list) or any(v not in ("front", "side", "back", "three_quarters", "top") for v in views):
            raise ValueError("VIEWS invalide")
        if views:
            images, engine = make_preview(bpy, meshes, out, views, 960)
            report["render_engine"] = engine
        images = sorted(p.name for p in out.glob("*.jpg") if p.stat().st_size < 2_000_000)
        if not images:
            raise RuntimeError("Aucun JPG publiable (<2 Mo)")
        report["images_jpg"] = images
        report["status"] = "ok"
    except Exception as exc:
        report.update(error_type=type(exc).__name__, message=str(exc))
        traceback.print_exc()
        raise
    finally:
        (out / "report.json").write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    main()
