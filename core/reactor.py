import math

import glm

from core.mesh import Mesh
from core.scene_object import SceneObject


def _cylinder(radius, height, segments=48):
    vertices = []
    indices = []

    for i in range(segments + 1):
        angle = 2.0 * math.pi * i / segments
        x = math.cos(angle)
        z = math.sin(angle)

        vertices.extend([
            radius * x, 0.0, radius * z, x, 0.0, z, i / segments, 0.0,
            radius * x, height, radius * z, x, 0.0, z, i / segments, 1.0,
        ])

    for i in range(segments):
        b = i * 2
        t = b + 1
        bn = b + 2
        tn = b + 3
        indices.extend([b, t, bn, bn, t, tn])

    bottom_center = len(vertices) // 8
    vertices.extend([0.0, 0.0, 0.0, 0.0, -1.0, 0.0, 0.5, 0.5])
    top_center = len(vertices) // 8
    vertices.extend([0.0, height, 0.0, 0.0, 1.0, 0.0, 0.5, 0.5])

    for i in range(segments):
        angle = 2.0 * math.pi * i / segments
        next_angle = 2.0 * math.pi * (i + 1) / segments
        current = len(vertices) // 8
        vertices.extend([
            radius * math.cos(angle), 0.0, radius * math.sin(angle),
            0.0, -1.0, 0.0, 0.5 + 0.5 * math.cos(angle), 0.5 + 0.5 * math.sin(angle),
            radius * math.cos(next_angle), 0.0, radius * math.sin(next_angle),
            0.0, -1.0, 0.0, 0.5 + 0.5 * math.cos(next_angle), 0.5 + 0.5 * math.sin(next_angle),
        ])
        indices.extend([bottom_center, current, current + 1])

        current_top = len(vertices) // 8
        vertices.extend([
            radius * math.cos(angle), height, radius * math.sin(angle),
            0.0, 1.0, 0.0, 0.5 + 0.5 * math.cos(angle), 0.5 + 0.5 * math.sin(angle),
            radius * math.cos(next_angle), height, radius * math.sin(next_angle),
            0.0, 1.0, 0.0, 0.5 + 0.5 * math.cos(next_angle), 0.5 + 0.5 * math.sin(next_angle),
        ])
        indices.extend([top_center, current_top + 1, current_top])

    return Mesh(vertices, indices)


def _torus(major_radius, minor_radius, major_segments=48, minor_segments=12):
    vertices = []
    indices = []

    for i in range(major_segments + 1):
        u = 2.0 * math.pi * i / major_segments
        cu, su = math.cos(u), math.sin(u)

        for j in range(minor_segments + 1):
            v = 2.0 * math.pi * j / minor_segments
            cv, sv = math.cos(v), math.sin(v)

            normal = (cu * cv, sv, su * cv)
            radius = major_radius + minor_radius * cv
            position = (radius * cu, minor_radius * sv, radius * su)

            vertices.extend([
                *position, *normal,
                i / major_segments, j / minor_segments,
            ])

    stride = minor_segments + 1

    for i in range(major_segments):
        for j in range(minor_segments):
            a = i * stride + j
            b = a + stride
            indices.extend([a, a + 1, b, b, a + 1, b + 1])

    return Mesh(vertices, indices)


def build_reactor(position=(0.0, 0.0, -3.5)):
    x, y, z = position
    objects = []
    group_id = "reator"

    base = _cylinder(1.35, 0.30)
    platform = _cylinder(1.15, 0.18)
    support = _cylinder(0.11, 2.25)
    core = _cylinder(0.48, 2.25)
    ring = _torus(0.88, 0.075)

    # Volume invisível de colisão: impede que outros objetos ocupem o espaço do reator.
    collider = SceneObject(
        _cylinder(1.35, 2.60), position=(x, y, z), color=(0, 0, 0)
    )
    collider.visible = False
    collider.group_id = group_id
    objects.append(collider)

    base_obj = SceneObject(
        base, position=(x, y, z), color=(0.16, 0.19, 0.23)
    )
    base_obj.group_id = group_id
    objects.append(base_obj)

    platform_obj = SceneObject(
        platform, position=(x, y + 2.42, z), color=(0.25, 0.29, 0.34)
    )
    platform_obj.group_id = group_id
    objects.append(platform_obj)

    for dx, dz in ((0.92, 0), (-0.92, 0), (0, 0.92), (0, -0.92)):
        support_obj = SceneObject(
            support, position=(x + dx, y + 0.30, z + dz),
            color=(0.28, 0.33, 0.39)
        )
        support_obj.group_id = group_id
        objects.append(support_obj)

    core_obj = SceneObject(
        core, position=(x, y + 0.30, z),
        color=(0.08, 0.55, 0.82), emissive=(0.04, 0.55, 0.95)
    )
    core_obj.group_id = group_id
    objects.append(core_obj)

    for ring_y in (0.65, 1.38, 2.10):
        ring_obj = SceneObject(
            ring, position=(x, y + ring_y, z),
            color=(0.10, 0.72, 1.0), emissive=(0.02, 0.12, 0.22)
        )
        ring_obj.group_id = group_id
        objects.append(ring_obj)

    return objects, glm.vec3(x, y + 1.55, z)
