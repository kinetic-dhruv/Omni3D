"""Segmented block figure. Local -Y is forward, Z is up."""

from math import sin, cos, pi, hypot, atan2, acos


def create_avatar(params):
    import bpy
    import bmesh

    scene = bpy.context.scene
    name = params.get("name", "Pip")
    col = bpy.data.collections.new(name)
    scene.collection.children.link(col)
    parts = {}
    mats = {}
    for label, rgb in dict(
        skin=(0.69, 0.31, 0.15),
        blush=(0.62, 0.17, 0.09),
        ink=(0.023, 0.012, 0.024),
        hair=(0.065, 0.026, 0.021),
        teal=(0.012, 0.33, 0.33),
        dark=(0.009, 0.16, 0.19),
        navy=(0.032, 0.056, 0.115),
        cream=(0.97, 0.89, 0.69),
        gold=(1, 0.43, 0.032),
    ).items():
        mat = bpy.data.materials.new(name + "." + label)
        mat.diffuse_color = (*rgb, 1)
        mats[label] = mat

    def add(key, parent, pos, size=None, color=None, r=0.035):
        mesh = None
        if size:
            mesh = bpy.data.meshes.new(key)
            bm = bmesh.new()
            bmesh.ops.create_cube(bm, size=1)
            bmesh.ops.scale(bm, vec=size, verts=list(bm.verts))
            bm.to_mesh(mesh)
            bm.free()
            mesh.materials.append(mats[color])
        obj = bpy.data.objects.new(col.name + "." + key, mesh)
        col.objects.link(obj)
        parts[key] = obj
        obj.parent = parent
        obj.location = pos
        if mesh:
            bevel = obj.modifiers.new("Soft edges", "BEVEL")
            bevel.width = min(r, min(size) * 0.48)
            bevel.segments = 4
            bevel.harden_normals = True
        else:
            obj.empty_display_size = 0.055
        return obj

    def garment(key, upper, lower, width, depth, top, end, taper, color):
        """Loft one rounded rectangular tube, blending across the joint in bind space."""
        from mathutils import Matrix

        verts, faces = [], []
        mesh = bpy.data.meshes.new(key)
        obj = bpy.data.objects.new(col.name + "." + key, mesh)
        parts[key] = obj
        col.objects.link(obj)
        obj.parent = upper
        mesh.materials.append(mats[color])
        joint = -lower.location.z
        rings = [
            (-top, 0.52),
            (-top + 0.018, 0.78),
            (-top + 0.051, 0.94),
            (-top + 0.095, 1),
        ]
        rings += [(joint + i * 0.045, 1) for i in range(-5, 6)]
        rings += [(end - 0.022, 1), (end, 0.9)]
        count = 24
        for row, (length, cap) in enumerate(rings):
            scale = cap * (1 - taper * max(0, length) / end)
            for j in range(count):
                a = 2 * pi * j / count
                x, y = cos(a), sin(a)
                # A superellipse retains flat sides and rounded corners.
                factor = 0.5 * scale / (x**6 + y**6) ** (1 / 6)
                verts.append((width * x * factor, depth * y * factor, -length))
                if row:
                    k = row * count + j
                    nxt = row * count + (j + 1) % count
                    faces.append((k - count, k, nxt, nxt - count))
        faces += [
            tuple(range(count)),
            tuple(reversed(range(len(verts) - count, len(verts)))),
        ]
        mesh.from_pydata(verts, [], faces)
        mesh.update()
        for poly in mesh.polygons:
            poly.use_smooth = len(poly.vertices) == 4
        group = obj.vertex_groups.new(name="Bend")
        for row, (length, _) in enumerate(rings):
            weight = min(1, max(0, 0.5 + (length - joint) / 0.45))
            group.add(list(range(row * count, (row + 1) * count)), weight, "REPLACE")
        hook = obj.modifiers.new("Joint blend", "HOOK")
        hook.object = lower
        hook.vertex_group = group.name
        hook.matrix_inverse = Matrix.Translation(-lower.location)

    root = add("Root", None, params.get("location") or (0, 0, 0))
    hips = add("Hips", root, (0, 0, 1.02))
    add("Pelvis", hips, (0, 0, 0.035), (0.71, 0.4, 0.24), "navy", 0.08)
    body = add("Spine", hips, (0, 0, 0.11))
    add("Sweater", body, (0, 0, 0.35), (0.78, 0.48, 0.78), "teal", 0.09)
    add("Hem", body, (0, 0, 0), (0.76, 0.47, 0.095), "dark")
    add("Pocket", body, (0, -0.237, 0.18), (0.48, 0.05, 0.2), "dark")
    add(
        "Patch", body, (0.2, -0.245, 0.5), (0.16, 0.034, 0.16), "gold"
    ).rotation_euler.y = 0.785
    add("Collar", body, (0, 0, 0.734), (0.46, 0.4, 0.105), "dark")
    add("Neck", body, (0, 0, 0.8), (0.29, 0.29, 0.31), "skin")
    head = add("Head", body, (0, 0, 0.89))
    add("Face", head, (0, 0, 0.385), (0.91, 0.74, 0.8), "skin", 0.15)
    add("Hair", head, (0, 0.025, 0.74), (0.96, 0.81, 0.29), "hair", 0.12)
    add("Nape", head, (0, 0.295, 0.48), (0.92, 0.21, 0.54), "hair", 0.09)
    for i, (x, z, a) in enumerate(
        [
            (-0.32, 0.61, -0.2),
            (-0.12, 0.67, -0.26),
            (0.1, 0.72, -0.28),
            (0.32, 0.69, 0.28),
        ]
    ):
        add(
            "Curl" + str(i), head, (x, -0.34, z), (0.27, 0.17, 0.2), "hair", 0.076
        ).rotation_euler.y = a
    add("Nose", head, (0, -0.38, 0.30), (0.085, 0.076, 0.08), "skin")
    add("Smile", head, (0, -0.374, 0.183), (0.15, 0.026, 0.028), "ink")
    for s, side in [(-1, ".R"), (1, ".L")]:

        def piece(key, *args):
            return add(key + side, *args)

        piece("Ear", head, (s * 0.46, 0, 0.33), (0.14, 0.17, 0.21), "skin", 0.062)
        piece(
            "InnerEar", head, (s * 0.477, -0.082, 0.33), (0.066, 0.024, 0.105), "blush"
        )
        piece("Temple", head, (s * 0.428, -0.08, 0.54), (0.1, 0.41, 0.31), "hair")
        eye = piece(
            "Eye", head, (s * 0.188, -0.376, 0.371), (0.081, 0.045, 0.127), "ink"
        )
        piece("Glint", eye, (-0.013, -0.024, 0.028), (0.025, 0.014, 0.028), "cream")
        piece(
            "Brow", head, (s * 0.19, -0.377, 0.48), (0.135, 0.029, 0.033), "hair"
        ).rotation_euler.y = s * 0.1
        piece("Cheek", head, (s * 0.286, -0.37, 0.272), (0.096, 0.019, 0.039), "blush")
        piece(
            "Dimple", head, (s * 0.083, -0.374, 0.197), (0.045, 0.025, 0.027), "ink"
        ).rotation_euler.y = -s * 0.65
        arm = piece("Shoulder", body, (s * 0.515, 0, 0.568))
        elbow = piece("Elbow", arm, (0, 0, -0.35))
        garment("Sleeve" + side, arm, elbow, 0.305, 0.403, 0.16, 0.664, 0.137, "teal")
        piece("Cuff", elbow, (0, 0, -0.312), (0.271, 0.356, 0.105), "gold")
        wrist = piece("Wrist", elbow, (0, 0, -0.361))
        piece("Palm", wrist, (0, 0, -0.073), (0.232, 0.147, 0.194), "skin", 0.045)
        piece(
            "Thumb", wrist, (-s * 0.124, -0.038, -0.122), (0.083, 0.097, 0.15), "skin"
        ).rotation_euler.y = s * 0.48
        for i, (digit, length) in enumerate(
            zip(("Index", "Middle", "Ring", "Pinky"), (0.139, 0.155, 0.143, 0.113))
        ):
            finger = piece(digit, wrist, (s * (i - 1.5) * 0.057, 0, -0.15))
            piece(
                digit + "Tip",
                finger,
                (0, 0, -length * 0.43),
                (0.052, 0.099, length),
                "skin",
            )
        thigh = piece("Hip", hips, (s * 0.197, 0, 0))
        shin = piece("Knee", thigh, (0, 0, -0.43))
        garment("Trousers" + side, thigh, shin, 0.351, 0.394, 0.14, 0.87, 0.08, "navy")
        foot = piece("Ankle", shin, (0, 0, -0.43))
        piece("Sneaker", foot, (0, -0.069, -0.024), (0.352, 0.55, 0.21), "gold", 0.075)
        piece("Sole", foot, (0, -0.07, -0.123), (0.36, 0.565, 0.074), "cream")
        piece("Toe", foot, (0, -0.255, -0.051), (0.351, 0.19, 0.135), "cream", 0.052)

    if params.get("animate", True):
        animate(parts)
        scene.frame_end = max(scene.frame_end, 144)
        scene.frame_set(scene.frame_current)
    return {"collection": col.name, "parts": {k: v.name for k, v in parts.items()}}


def animate(p):
    """24 fps. Solve equal-length legs from the desired ankle positions."""
    for f in range(1, 146):

        def pose(key, x=0, y=0, z=0):
            obj = p[key]
            obj.rotation_euler = (x, y, z)
            obj.keyframe_insert("rotation_euler", frame=f)

        t = (f - 1) / 24
        phase = 2 * pi * t
        wave = sin(pi * min(1, max(0, (t - 1.5) / 0.7), max(0, (4 - t) / 0.7)) / 2) ** 2
        walk = min(1, max(0, (t - 4) * 4), max(0, (6 - t) * 4))
        height = (
            0.996 + 0.009 * sin(phase / 2) - walk * (0.042 + 0.018 * cos(2 * phase))
        )
        p["Hips"].location = (0, 0, height)
        p["Hips"].keyframe_insert("location", frame=f)
        pose(
            "Spine",
            0.045 * walk,
            0.06 * wave + 0.055 * walk * sin(phase),
            0.09 * walk * cos(phase),
        )
        pose("Head", 0.035 * sin(phase / 2), -0.15 * wave, 0.12 * sin(phase / 3))
        for s, side in [(-1, ".R"), (1, ".L")]:
            eye = p["Eye" + side]
            eye.scale.z = min(1, 0.09 + min(abs(f - b) for b in (26, 85, 129)) * 0.47)
            eye.keyframe_insert("scale", frame=f)
            a = wave if s == 1 else 0
            swing = s * walk * cos(phase)
            pose("Shoulder" + side, 0.06 + 0.41 * swing, -s * (0.105 + 1.46 * a))
            pose(
                "Elbow" + side, -0.17 - 0.14 * walk, -a * (1.27 + 0.39 * sin(phase * 2))
            )
            pose("Wrist" + side, 0, -0.26 * a * sin(phase * 2 - 0.55))
            for i, d in enumerate(("Index", "Middle", "Ring", "Pinky")):
                pose(d + side, (0.22 + i * 0.048) * (1 - a), -s * (i - 1.5) * 0.11 * a)
            forward = -0.237 * swing
            down = height - 0.16 - 0.136 * walk * max(0, -s * sin(phase)) ** 2
            bend = acos(min(1, hypot(forward, down) / 0.86))
            angle = atan2(forward, down) - bend
            pose("Hip" + side, angle)
            pose("Knee" + side, 2 * bend)
            pose("Ankle" + side, -angle - 2 * bend)
