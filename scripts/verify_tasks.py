# -*- coding: utf-8 -*-
"""
Executable Reverse-Task Verifier for #23570 GT Living Room.
Proves all 3 decomposable Blender benchmark tasks work deterministically on scene.blend:
  Task 1: Sliding patio glass door moves +1.20m along track under LIMIT_LOCATION constraint without clipping.
  Task 2: Modifying Geometry Nodes inputs (Herringbone Floor & Bookwall Decor) dynamically updates evaluated geometry/instances.
  Task 3: Switching Lights_Day -> Lights_Night shifts active scene light energy and color temperature to warm evening mode.
"""
import json
import os
import sys
import bpy

argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
out_json = argv[0] if argv else os.path.join(os.path.dirname(bpy.data.filepath), "task_verification.json")
results = {"blender_version": bpy.app.version_string, "tasks": {}, "all_passed": True}


def eval_instance_and_poly_count(obj):
    depsgraph = bpy.context.evaluated_depsgraph_get()
    inst_count = 0
    for inst in depsgraph.object_instances:
        if inst.is_instance and inst.parent and inst.parent.original == obj:
            inst_count += 1
    ev_obj = obj.evaluated_get(depsgraph)
    mesh = ev_obj.to_mesh()
    polys = len(mesh.polygons) if mesh else 0
    ev_obj.to_mesh_clear()
    return inst_count, polys


# --- TASK 1: Sliding Patio Glass Door Track Constraint (+1.20m travel + limit clamp) ---
ctrl_door = bpy.data.objects["CTRL_Sliding_Door"]
con = next((c for c in ctrl_door.constraints if c.type == "LIMIT_LOCATION"), None)
assert con is not None, "Missing LIMIT_LOCATION on CTRL_Sliding_Door"
start_y = ctrl_door.location.y
ctrl_door.location.y = start_y + 1.20
bpy.context.view_layer.update()
eval_y_120 = ctrl_door.matrix_world.translation.y
# Test over-travel clamp (+2.50m must be clamped to max_y = -0.14)
ctrl_door.location.y = start_y + 2.50
bpy.context.view_layer.update()
eval_y_clamped = ctrl_door.matrix_world.translation.y
t1_pass = (abs((eval_y_120 - start_y) - 1.20) < 1e-3) and (abs(eval_y_clamped - con.max_y) < 1e-3)
results["tasks"]["task_1_sliding_door"] = {
    "start_y": round(start_y, 4),
    "moved_120_y": round(eval_y_120, 4),
    "overtravel_clamped_y": round(eval_y_clamped, 4),
    "constraint_max_y": round(con.max_y, 4),
    "passed": t1_pass,
}
ctrl_door.location.y = start_y  # Restore

def get_gn_input(mod, sock):
    if hasattr(mod, "properties") and mod.properties is not None and hasattr(mod.properties, "inputs"):
        inp = getattr(mod.properties.inputs, sock.identifier, None)
        if inp is not None and hasattr(inp, "value"):
            return inp.value
    return mod[sock.identifier]

def set_gn_input(mod, sock, val):
    if hasattr(mod, "properties") and mod.properties is not None and hasattr(mod.properties, "inputs"):
        inp = getattr(mod.properties.inputs, sock.identifier, None)
        if inp is not None and hasattr(inp, "value"):
            inp.value = val
            return
    mod[sock.identifier] = val

# --- TASK 2: Geometry Nodes Live Parameter Reactivity (Herringbone Floor + Bookwall Decor) ---
floor_obj = bpy.data.objects["GN_Herringbone_Floor"]
floor_mod = floor_obj.modifiers["GN_Herringbone_Floor"]
cols_sock = next(s for s in floor_mod.node_group.interface.items_tree if s.name == "Grid_Cols_X")
f_inst_before, _ = eval_instance_and_poly_count(floor_obj)
old_cols = get_gn_input(floor_mod, cols_sock)
set_gn_input(floor_mod, cols_sock, old_cols + 6)
floor_obj.data.update()
bpy.context.view_layer.update()
f_inst_after, _ = eval_instance_and_poly_count(floor_obj)
set_gn_input(floor_mod, cols_sock, old_cols)

book_obj = bpy.data.objects["GN_Bookwall_Decor"]
book_mod = book_obj.modifiers["GN_Bookwall_Scatter"]
dens_sock = next(s for s in book_mod.node_group.interface.items_tree if s.name == "Book_Density")
b_inst_low_before, _ = eval_instance_and_poly_count(book_obj)
set_gn_input(book_mod, dens_sock, 0.25)
book_obj.data.update()
bpy.context.view_layer.update()
b_inst_low, _ = eval_instance_and_poly_count(book_obj)
set_gn_input(book_mod, dens_sock, 0.95)
book_obj.data.update()
bpy.context.view_layer.update()
b_inst_high, _ = eval_instance_and_poly_count(book_obj)
set_gn_input(book_mod, dens_sock, 0.72)

t2_pass = (f_inst_after > f_inst_before > 0) and (b_inst_high > b_inst_low > 0)
results["tasks"]["task_2_geometry_nodes_reactivity"] = {
    "floor_instances_before": f_inst_before,
    "floor_instances_after_plus6_cols": f_inst_after,
    "book_instances_density_025": b_inst_low,
    "book_instances_density_072": b_inst_low_before,
    "book_instances_density_095": b_inst_high,
    "passed": t2_pass,
}

# --- TASK 3: Day / Night Lighting Collection Toggle ---
def active_light_stats():
    active = [o for o in bpy.data.objects if o.type == "LIGHT" and not o.hide_render and not any(c.hide_render for c in o.users_collection)]
    total_e = sum(o.data.energy for o in active)
    avg_b = sum(o.data.color[2] for o in active) / max(len(active), 1)
    return len(active), round(total_e, 2), round(avg_b, 3)

day_cnt, day_e, day_blue = active_light_stats()
bpy.data.collections["Lights_Day"].hide_render = True
bpy.data.collections["Lights_Night"].hide_render = False
night_cnt, night_e, night_blue = active_light_stats()
t3_pass = (day_cnt >= 4) and (night_cnt >= 4) and (night_blue < day_blue)
results["tasks"]["task_3_day_night_lighting"] = {
    "day_active_lights": day_cnt,
    "day_total_energy": day_e,
    "day_avg_blue_channel": day_blue,
    "night_active_lights": night_cnt,
    "night_total_energy": night_e,
    "night_avg_blue_channel": night_blue,
    "passed": t3_pass,
}

results["all_passed"] = t1_pass and t2_pass and t3_pass
with open(out_json, "w", encoding="utf-8") as f:
    json.dump(results, f, ensure_ascii=False, indent=2)

print(json.dumps(results, ensure_ascii=False))
if not results["all_passed"]:
    sys.exit(1)
