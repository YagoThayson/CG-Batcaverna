import math

import glm

EPS = 1e-9


def _box_corners(obj):
    """Cantos (x, z) da base do objeto no mundo, em ordem ao redor do contorno."""
    rot = obj.rotation
    if abs(rot.x) > 1e-3 or abs(rot.z) > 1e-3:  # inclinado: caixa do mundo (conservador)
        lo, hi = obj.world_aabb()
        return [(lo.x, lo.z), (hi.x, lo.z), (hi.x, hi.z), (lo.x, hi.z)]

    lo, hi = obj.mesh.bounds_min, obj.mesh.bounds_max
    m = obj.model_matrix()
    corners = []
    for x, z in ((lo.x, lo.z), (hi.x, lo.z), (hi.x, hi.z), (lo.x, hi.z)):
        p = m * glm.vec4(x, lo.y, z, 1.0)
        corners.append((p.x, p.z))
    return corners


def _push_from_polygon(corners, x, z, r):
    """Empurra o círculo (x, z, r) para fora de um polígono convexo. None se não houver colisão."""
    n = len(corners)
    area = sum(corners[i][0] * corners[(i + 1) % n][1] - corners[(i + 1) % n][0] * corners[i][1]
               for i in range(n))
    sign = 1.0 if area > 0 else -1.0

    inside, best_edge = True, None
    nearest, nearest_d = None, float("inf")
    for i in range(n):
        ax, az = corners[i]
        bx, bz = corners[(i + 1) % n]
        ex, ez = bx - ax, bz - az
        length = math.hypot(ex, ez)
        if length < EPS:
            continue
        nx, nz = ez * sign / length, -ex * sign / length          # normal da aresta, para fora
        dist = (x - ax) * nx + (z - az) * nz                       # distância assinada (+ = fora)
        if dist > 0:
            inside = False
        if best_edge is None or dist > best_edge[0]:
            best_edge = (dist, nx, nz)

        t = max(0.0, min(1.0, ((x - ax) * ex + (z - az) * ez) / (length * length)))
        qx, qz = ax + ex * t, az + ez * t                          # ponto mais próximo da aresta
        d = math.hypot(x - qx, z - qz)
        if d < nearest_d:
            nearest, nearest_d = (qx, qz), d

    if inside and best_edge is not None:                           # centro dentro: sai pela aresta mais próxima
        dist, nx, nz = best_edge
        return x + nx * (r - dist), z + nz * (r - dist)
    if nearest_d >= r:
        return None
    if nearest_d < EPS and best_edge is not None:                  # exatamente no contorno
        _, nx, nz = best_edge
        return x + nx * r, z + nz * r
    qx, qz = nearest
    return qx + (x - qx) / nearest_d * r, qz + (z - qz) / nearest_d * r


def _push_from_circle(cx, cz, radius, x, z, r):
    dx, dz = x - cx, z - cz
    d = math.hypot(dx, dz)
    if d >= radius + r:
        return None
    if d < EPS:
        return cx + radius + r, cz
    k = (radius + r) / d
    return cx + dx * k, cz + dz * k


class PlayerCollision:
    """Círculo do personagem contra as paredes da sala e contra os objetos."""

    def __init__(self, room_half, radius=0.4, step_height=0.3, player_height=1.9):
        self.room_half = room_half
        self.radius = radius
        self.step_height = step_height        # objetos mais baixos que isso não bloqueiam
        self.player_height = player_height    # objetos que começam acima disso não bloqueiam

    def _shape(self, obj):
        lo, hi = obj.world_aabb()
        if hi.y <= self.step_height or lo.y >= self.player_height:
            return None
        if getattr(obj, "collision_shape", "box") == "circle":
            return ("circle", (lo.x + hi.x) / 2, (lo.z + hi.z) / 2, (hi.x - lo.x) / 2)
        return ("polygon", _box_corners(obj))

    def resolve(self, x, z, objects):
        """Devolve (x, z) com o círculo empurrado para fora das paredes e dos objetos."""
        r = self.radius
        limit = self.room_half - r
        shapes = [s for s in map(self._shape, objects) if s is not None]

        for _ in range(4):  # várias passadas: sair de um objeto pode empurrar para outro
            moved = False
            for shape in shapes:
                if shape[0] == "circle":
                    pushed = _push_from_circle(shape[1], shape[2], shape[3], x, z, r)
                else:
                    pushed = _push_from_polygon(shape[1], x, z, r)
                if pushed is not None:
                    x, z = pushed
                    moved = True
            x = max(-limit, min(limit, x))
            z = max(-limit, min(limit, z))
            if not moved:
                break
        return x, z