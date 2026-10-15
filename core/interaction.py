import glm

from core.picking import ray_aabb, ray_plane_y


class ObjectDragger:
    """Seleciona um objeto com o raio do mouse e o arrasta pelo chão (plano XZ),
    mantendo-o dentro da sala."""

    def __init__(self, room_half):
        self.room_half = room_half
        self.selected = None
        self.plane_y = 0.0
        self.offset = glm.vec2(0.0)
        self.objects = []   # objetos movíveis da cena (para achar superfícies)
        self.riders = []    # objetos apoiados na superfície que está sendo arrastada

    @property
    def active(self):
        return self.selected is not None

    def pick(self, origin, direction, objects):
        """Objeto mais próximo atingido pelo raio: devolve (objeto, t) ou (None, None).
        Em empate, vence o mais recente (o último da lista)."""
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

        hit = origin + direction * best_t   # ponto agarrado no objeto
        self.selected = best
        self.objects = objects
        self.riders = [o for o in objects if best.is_surface and o.rests_on_surface
                       and self.surface_under(o, objects)[0] is best]
        self.plane_y = hit.y                # arrasta no plano horizontal desse ponto
        self.offset = glm.vec2(best.position.x - hit.x, best.position.z - hit.z)

    def drag(self, origin, direction):
        if not self.active:
            return
        hit = ray_plane_y(origin, direction, self.plane_y)
        if hit is None:
            return
        old_x, old_z = self.selected.position.x, self.selected.position.z
        self.selected.position.x = hit.x + self.offset.x
        self.selected.position.z = hit.z + self.offset.y
        self.clamp_to_room(self.selected)

        for r in self.riders:  # quem está em cima da superfície anda junto com ela
            r.position.x += self.selected.position.x - old_x
            r.position.z += self.selected.position.z - old_z
        self.settle(self.selected, self.objects)

    def end(self):
        self.selected = None
        self.riders = []

    def surface_under(self, obj, objects):
        """Superfície sob o centro do objeto e a altura do topo dela: (superfície, y).
        (None, 0.0) significa chão."""
        best, best_top = None, 0.0
        for s in objects:
            if s is obj or not s.is_surface:
                continue
            lo, hi = s.world_aabb()
            if lo.x <= obj.position.x <= hi.x and lo.z <= obj.position.z <= hi.z and hi.y > best_top:
                best, best_top = s, hi.y
        return best, best_top

    def settle(self, obj, objects):
        """Objeto que se apoia em superfícies fica na altura do topo delas (ou no chão)."""
        if obj.rests_on_surface:
            obj.position.y = self.surface_under(obj, objects)[1]

    def settle_all(self, objects):
        for o in objects:
            self.settle(o, objects)

    def clamp_to_room(self, obj):
        """Empurra o objeto para dentro da sala se a caixa dele passar das paredes."""
        lim = self.room_half
        bmin, bmax = obj.world_aabb()
        if bmin.x < -lim: obj.position.x += -lim - bmin.x
        if bmax.x > lim:  obj.position.x -= bmax.x - lim
        if bmin.z < -lim: obj.position.z += -lim - bmin.z
        if bmax.z > lim:  obj.position.z -= bmax.z - lim
