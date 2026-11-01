
import glm

from core.picking import ray_aabb, ray_plane_y
from core.collision import CollisionGrid


class ObjectDragger:

    def __init__(self, room_half):
        self.room_half = room_half
        self.selected = None
        self.plane_y = 0.0
        self.offset = glm.vec2(0.0)
        self.objects = []
        self.riders = []
        self.group_members = []
        self.moving_objects = []
        self.collision = CollisionGrid(room_half * 2, cell_size=1.0)

    @property
    def active(self):
        return self.selected is not None

    def pick(self, origin, direction, objects):
        best, best_t = None, None

        for obj in reversed(objects):
            bmin, bmax = obj.world_aabb()
            t = ray_aabb(origin, direction, bmin, bmax)

            if t is not None and (best_t is None or t < best_t):
                best, best_t = obj, t

        return best, best_t

    def begin(self, origin, direction, objects):
        best, best_t = self.pick(origin, direction, objects)

        if best is None:
            return

        self.collision.rebuild(objects)

        hit = origin + direction * best_t
        self.selected = best
        self.objects = objects

        # Objetos do mesmo grupo (ex.: todas as peças do reator) movem juntos.
        self.group_members = (
            [o for o in objects if best.group_id is not None and o.group_id == best.group_id]
            if best.group_id is not None else [best]
        )

        self.riders = [
            o for o in objects
            if best.is_surface
            and o.rests_on_surface
            and self.surface_under(o, objects)[0] is best
        ]

        self.moving_objects = list(dict.fromkeys(self.group_members + self.riders))
        for obj in self.moving_objects:
            self.collision.release(obj)

        self.plane_y = hit.y
        self.offset = glm.vec2(
            best.position.x - hit.x,
            best.position.z - hit.z
        )

    def drag(self, origin, direction):
        if not self.active:
            return

        hit = ray_plane_y(origin, direction, self.plane_y)

        if hit is None:
            return

        moving = getattr(self, "moving_objects", [self.selected] + self.riders)

        old_positions = {
            obj: (obj.position.x, obj.position.y, obj.position.z)
            for obj in moving
        }

        for obj in moving:
            self.collision.release(obj)

        old_x = self.selected.position.x
        old_z = self.selected.position.z

        self.selected.position.x = hit.x + self.offset.x
        self.selected.position.z = hit.z + self.offset.y

        self.clamp_to_room(self.selected)

        dx = self.selected.position.x - old_x
        dz = self.selected.position.z - old_z

        # Desloca todas as peças do grupo mantendo suas posições relativas.
        for obj in moving:
            if obj is not self.selected:
                obj.position.x += dx
                obj.position.z += dz

        self.settle(self.selected, self.objects)

        valid = True

        for obj in moving:
            if not self.collision.occupy(obj):
                valid = False
                break

        if not valid:
            for obj in moving:
                self.collision.release(obj)

            for obj, position in old_positions.items():
                obj.position.x = position[0]
                obj.position.y = position[1]
                obj.position.z = position[2]

            for obj in moving:
                self.collision.occupy(obj)

    def end(self):
        if self.objects:
            self.collision.rebuild(self.objects)

        self.selected = None
        self.riders = []
        self.group_members = []
        self.moving_objects = []

    def surface_under(self, obj, objects):
        best, best_top = None, 0.0

        for s in objects:
            if s is obj or not s.is_surface:
                continue

            lo, hi = s.world_aabb()

            if (
                lo.x <= obj.position.x <= hi.x
                and lo.z <= obj.position.z <= hi.z
                and hi.y > best_top
            ):
                best, best_top = s, hi.y

        return best, best_top

    def settle(self, obj, objects):
        if obj.rests_on_surface:
            obj.position.y = self.surface_under(obj, objects)[1]

    def settle_all(self, objects):
        for obj in objects:
            self.settle(obj, objects)

        self.collision.rebuild(objects)

    def clamp_to_room(self, obj):
        lim = self.room_half
        bmin, bmax = obj.world_aabb()

        if bmin.x < -lim:
            obj.position.x += -lim - bmin.x

        if bmax.x > lim:
            obj.position.x -= bmax.x - lim

        if bmin.z < -lim:
            obj.position.z += -lim - bmin.z

        if bmax.z > lim:
            obj.position.z -= bmax.z - lim
