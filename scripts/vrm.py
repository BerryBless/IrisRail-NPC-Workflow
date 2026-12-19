"""Convert a Blender-exported Mixamo GLB to a self-contained VRM 1.0 avatar.

Export a Y-up rest T-pose in metres, with named shape keys and embedded textures.
The converter corrects yaw only. It does not rebind the skeleton or pose the arms.
Usage: python scripts/vrm.py input.glb output.vrm [--author NAME]
"""

import argparse
import json
import math
from pathlib import Path
import re
import struct
import sys


PRESETS = (
    "blinkLeft", "blinkRight", "aa", "ih", "ou", "ee", "oh",
    "happy", "relaxed", "angry", "sad", "surprised", "lookUp", "lookDown", "lookLeft", "lookRight",
)


def read_glb(path):
    data = path.read_bytes()
    magic, version, size, length, tag = struct.unpack_from("<4sIII4s", data)
    if (magic, version, size, tag) != (b"glTF", 2, len(data), b"JSON") or length % 4:
        raise ValueError("Expected a GLB 2.0 file with a padded JSON chunk")
    end = 20 + length
    doc = json.loads(data[20:end])
    binary = memoryview(data)[end:]
    size, tag = struct.unpack_from("<I4s", binary)
    if tag != b"BIN\0" or size != len(binary) - 8 or size % 4:
        raise ValueError("Expected one embedded BIN chunk")
    if len(doc["buffers"]) != 1 or not 0 <= size - doc["buffers"][0]["byteLength"] <= 3:
        raise ValueError("Inconsistent embedded buffer length")
    if any("uri" in item for item in doc["buffers"] + doc.get("images", [])):
        raise ValueError("Embed images and buffers in the GLB before converting")
    return doc, binary


def write_vrm(path, doc, binary):
    payload = json.dumps(doc, ensure_ascii=False, separators=(",", ":"), allow_nan=False).encode()
    payload += b" " * (-len(payload) % 4)
    header = struct.pack("<4sIII4s", b"glTF", 2, 20 + len(payload) + len(binary), len(payload), b"JSON")
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("wb") as out:
        out.write(header)
        out.write(payload)
        out.write(binary)


def mixamo_names():
    names = {
        "hips": "Hips", "spine": "Spine", "chest": "Spine1",
        "upperChest": "Spine2", "neck": "Neck", "head": "Head",
    }
    for side in ("left", "right"):
        prefix = side.capitalize()
        for role, bone in (
            ("UpperLeg", "UpLeg"), ("LowerLeg", "Leg"), ("Foot", "Foot"), ("Toes", "ToeBase"),
            ("Shoulder", "Shoulder"), ("UpperArm", "Arm"), ("LowerArm", "ForeArm"), ("Hand", "Hand"),
        ):
            names[side + role] = prefix + bone
        for finger in ("Thumb", "Index", "Middle", "Ring", "Little"):
            source = "Pinky" if finger == "Little" else finger
            segments = ("Proximal", "Intermediate", "Distal")
            if finger == "Thumb":
                segments = ("Metacarpal", "Proximal", "Distal")
            for number, segment in enumerate(segments, 1):
                names[side + finger + segment] = f"{prefix}Hand{source}{number}"
    return names


def human_bones(nodes, skin):
    joints = {}
    for index in skin["joints"]:
        name = nodes[index].get("name", "").split(":")[-1].lower()
        name = re.sub(r"^mixamorig\d*[_|.-]?", "", name)
        if name in joints:
            raise ValueError(f"Ambiguous joint name: {name}")
        joints[name] = index
    names = mixamo_names()
    missing = [name for name in names.values() if name.lower() not in joints]
    if missing:
        raise ValueError("Missing Mixamo joints: " + ", ".join(missing))
    bones = {role: {"node": joints[name.lower()]} for role, name in names.items()}
    for role, bone in bones.items():
        if min(nodes[bone["node"]].get("scale", [1, 1, 1])) <= 0:
            raise ValueError(f"Humanoid joint {role} must have positive scale")
    return bones


def transform(node, point):
    if "matrix" in node:
        m = node["matrix"]  # glTF stores matrices in column-major order.
        return tuple(sum(m[col * 4 + row] * v for col, v in enumerate((*point, 1))) for row in range(3))
    x, y, z = (v * s for v, s in zip(point, node.get("scale", (1, 1, 1))))
    a, b, c, w = node.get("rotation", (0, 0, 0, 1))
    # Quaternion rotation v' = v + 2w(q x v) + 2q x (q x v).
    u, v, t = b * z - c * y, c * x - a * z, a * y - b * x
    dx, dy, dz = node.get("translation", (0, 0, 0))
    return (dx + x + 2 * (w * u + b * t - c * v),
            dy + y + 2 * (w * v + c * u - a * t),
            dz + z + 2 * (w * t + a * v - b * u))


def orient(doc, bones):
    nodes = doc["nodes"]
    parents = {child: i for i, node in enumerate(nodes) for child in node.get("children", [])}

    def position(role):
        index = bones[role]["node"]
        point = (0, 0, 0)
        visited = set()
        while index is not None:
            if index in visited:
                raise ValueError("Cycle in skeleton")
            visited.add(index)
            point = transform(nodes[index], point)
            index = parents.get(index)
        return point

    if position("head")[1] <= position("hips")[1]:
        raise ValueError("Export an upright Y-up model")
    left, right = position("leftUpperArm"), position("rightUpperArm")
    dx, dz = left[0] - right[0], left[2] - right[2]
    if not math.hypot(dx, dz):
        raise ValueError("Cannot infer forward direction from shoulders")
    # The avatar's own left is +X. A common parent keeps the bind matrices intact.
    yaw = math.atan2(dz, dx)
    if not math.isclose(yaw, 0, abs_tol=1e-6):
        scene = doc["scenes"][doc.get("scene", 0)]
        roots = scene["nodes"]
        objects = [i for i in roots if "skin" not in nodes[i]]
        scene["nodes"] = [i for i in roots if "skin" in nodes[i]] + [len(nodes)]
        nodes.append({"name": "Forward", "children": objects,
                      "rotation": [0, math.sin(yaw / 2), 0, math.cos(yaw / 2)]})
    print(f"Forward +Z: yaw correction {math.degrees(yaw):.2f} degrees")
    for side, start in (("left", left), ("right", right)):
        end = position(side + "Hand")
        rise = end[1] - start[1]
        run = math.hypot(end[0] - start[0], end[2] - start[2])
        print(f"{side} arm elevation: {math.degrees(math.atan2(rise, run)):.2f} degrees "
              "(T-pose: 0; pose unchanged)")


def expressions(mesh, index):
    names = mesh.get("extras", {}).get("targetNames", [])
    missing = [name for name in PRESETS if names.count(name) != 1]
    if missing:
        raise ValueError("Missing or duplicate shape keys: " + ", ".join(missing))
    if any(len(p.get("targets", [])) != len(names) for p in mesh["primitives"]):
        raise ValueError("Morph target count does not match targetNames")

    def bind(name):
        return {"node": index, "index": names.index(name), "weight": 1.0}

    preset = {name: {"morphTargetBinds": [bind(name)]} for name in PRESETS}
    preset["blink"] = {"morphTargetBinds": [bind("blinkLeft"), bind("blinkRight")]}
    preset["happy"].update(overrideBlink="block",overrideMouth="blend",overrideLookAt="block")
    for n in ("blink","blinkLeft","blinkRight"): preset[n]["overrideLookAt"]="blend"
    return {"preset": preset}


def mtoon(material):
    pbr = material.setdefault("pbrMetallicRoughness", {})
    base = pbr.get("baseColorFactor", [1, 1, 1, 1])
    toon = {
        "specVersion": "1.0",
        "shadeColorFactor": [round(v * tint, 6) for v, tint in zip(base, (0.66, 0.60, 0.72))],
        "shadingShiftFactor": 0.05, "shadingToonyFactor": 0.92, "giEqualizationFactor": 0.9,
        "outlineWidthMode": "worldCoordinates", "outlineWidthFactor": 0.0014,
        "outlineColorFactor": [0.024, 0.014, 0.034], "outlineLightingMixFactor": 0.3,
    }
    if "baseColorTexture" in pbr:
        toon["shadeMultiplyTexture"] = pbr["baseColorTexture"]
    extensions = material.setdefault("extensions", {})
    extensions["KHR_materials_unlit"] = {}
    extensions["VRMC_materials_mtoon"] = toon


def convert(doc, name, author):
    nodes = doc["nodes"]
    skinned = [i for i, n in enumerate(nodes) if "skin" in n and "mesh" in n]
    if len(skinned) != 1:
        raise ValueError("Expected a single skinned mesh node")
    index = skinned[0]
    node = nodes[index]
    mesh = doc["meshes"][node["mesh"]]
    bones = human_bones(nodes, doc["skins"][node["skin"]])
    orient(doc, bones)
    doc.setdefault("extensions", {})["VRMC_vrm"] = {
        "specVersion": "1.0",
        "meta": {
            "name": name, "version": "1.0", "authors": [author],
            "licenseUrl": "https://vrm.dev/licenses/1.0/",
            "avatarPermission": "onlyAuthor", "commercialUsage": "personalNonProfit",
            "allowRedistribution": False, "modification": "allowModification", "creditNotation": "required",
            "allowExcessivelyViolentUsage": False, "allowExcessivelySexualUsage": False,
            "allowPoliticalOrReligiousUsage": False, "allowAntisocialOrHateUsage": False,
        },
        "humanoid": {"humanBones": bones},
        "expressions": expressions(mesh, index),
        "lookAt": {
            "type": "expression",
            "rangeMapHorizontalInner": {"inputMaxValue": 45, "outputScale": 1},
            "rangeMapHorizontalOuter": {"inputMaxValue": 45, "outputScale": 1},
            "rangeMapVerticalUp": {"inputMaxValue": 30, "outputScale": 1},
            "rangeMapVerticalDown": {"inputMaxValue": 30, "outputScale": 1},
        },
    }
    materials = doc.setdefault("materials", [])
    fallback = len(materials)
    for primitive in mesh["primitives"]:
        if "material" not in primitive:
            if len(materials) == fallback:
                materials.append({"name": "Iris BellBase"})
            primitive["material"] = fallback
        if "COLOR_0" in primitive["attributes"]:
            print("Warning: MToon ignores vertex colors. Bake them into base color if needed.", file=sys.stderr)
    for material in materials:
        mtoon(material)
    used = doc.setdefault("extensionsUsed", [])
    for key in ("VRMC_vrm", "VRMC_materials_mtoon", "KHR_materials_unlit"):
        if key not in used:
            used.append(key)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--name", default="Iris Bell")
    parser.add_argument("--author", default="Iris Bell")
    args = parser.parse_args()
    if args.input.resolve() == args.output.resolve():
        parser.error("Choose a separate output file")
    if not args.name.strip() or not args.author.strip():
        parser.error("Name and author cannot be blank")
    try:
        doc, binary = read_glb(args.input)
        convert(doc, args.name, args.author)
        write_vrm(args.output, doc, binary)
    except (OSError, ValueError, KeyError, IndexError, TypeError, struct.error) as exc:
        parser.error(str(exc))
    print(f"Wrote {args.output.name}")


if __name__ == "__main__":
    main()
