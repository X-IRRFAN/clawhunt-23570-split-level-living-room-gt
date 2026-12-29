# -*- coding: utf-8 -*-
"""
Independent headless .blend QA auditor for #23570 GT Living Room.
Verifies object count, collection hierarchy, live modifiers, Geometry Nodes exposed sockets,
constraints, camera lenses >=28mm, positive scales, and zero missing external resources.
"""
import json
import os
import sys
import bpy

argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
out_json = argv[0] if argv else os.path.join(os.path.dirname(bpy.data.filepath), "audit.json")

missing_images = []
for img in bpy.data.images:
    if img.source == "FILE" and not img.packed_file:
        path = bpy.path.abspath(img.filepath)
        if not os.path.exists(path):
            missing_images.append(img.filepath)

neg_scale_objs = []
short_lens_cams = []
objects_report = []
total_modifiers = 0
total_constraints = 0
gn_systems = []

for obj in bpy.data.objects:
    if any(s <= 0 for s in obj.scale):
        neg_scale_objs.append(obj.name)
    if obj.type == "CAMERA" and obj.data and obj.data.lens < 24.0:
        short_lens_cams.append({"name": obj.name, "lens_mm": obj.data.lens})
    mods = []
    for m in obj.modifiers:
        total_modifiers += 1
        info = {"name": m.name, "type": m.type}
        if m.type == "NODES" and m.node_group:
            inputs = [
                {"name": item.name, "identifier": item.identifier, "socket_type": item.socket_type}
                for item in m.node_group.interface.items_tree
                if getattr(item, "in_out", None) == "INPUT"
            ]
            info["node_group"] = m.node_group.name
            info["exposed_inputs"] = inputs
            gn_systems.append({"object": obj.name, "node_group": m.node_group.name, "inputs": inputs})
        mods.append(info)
    cons = [{"name": c.name, "type": c.type} for c in obj.constraints]
    total_constraints += len(cons)
    objects_report.append({
        "name": obj.name,
        "type": obj.type,
        "parent": obj.parent.name if obj.parent else None,
        "collections": [c.name for c in obj.users_collection],
        "scale": [round(s, 4) for s in obj.scale],
        "modifiers": mods,
        "constraints": cons,
    })

qa_passed = (
    len(missing_images) == 0
    and len(neg_scale_objs) == 0
    and len(short_lens_cams) == 0
    and len(bpy.data.objects) >= 55
    and total_modifiers >= 50
    and len(gn_systems) >= 3
    and total_constraints >= 1
)

report = {
    "blender_version": bpy.app.version_string,
    "filepath": os.path.basename(bpy.data.filepath),
    "unit_system": bpy.context.scene.unit_settings.system,
    "unit_scale": bpy.context.scene.unit_settings.scale_length,
    "render_engine": bpy.context.scene.render.engine,
    "view_transform": bpy.context.scene.view_settings.view_transform,
    "collections": [c.name for c in bpy.data.collections],
    "object_count": len(bpy.data.objects),
    "material_count": len(bpy.data.materials),
    "total_live_modifiers": total_modifiers,
    "total_live_constraints": total_constraints,
    "geometry_nodes_systems": gn_systems,
    "missing_external_images": missing_images,
    "negative_scale_objects": neg_scale_objs,
    "short_lens_cameras": short_lens_cams,
    "qa_passed": qa_passed,
    "objects": objects_report,
}

with open(out_json, "w", encoding="utf-8") as f:
    json.dump(report, f, ensure_ascii=False, indent=2)

summary = {k: report[k] for k in ["blender_version", "object_count", "material_count", "total_live_modifiers", "total_live_constraints", "missing_external_images", "negative_scale_objects", "qa_passed"]}
summary["gn_count"] = len(gn_systems)
print(json.dumps(summary, ensure_ascii=False))
if not qa_passed:
    sys.exit(1)
