# Vou fazer aqui uma grade de colisão para a sala, que vai me ajudar a saber se um objeto pode ser colocado em determinada posição sem colidir com outro objeto.
# Qualquer coisa vc corrige ai viu Gustavo.
import math


class CollisionGrid:
    def __init__(self, room_size, cell_size=1.0, origin=None):

        if isinstance(room_size, (int, float)):
            self.width = float(room_size)
            self.depth = float(room_size)
        else:
            self.width = float(room_size[0])
            self.depth = float(room_size[1])

        if cell_size <= 0:
            raise ValueError("O tamanho da célula deve ser maior que zero.")

        self.cell_size = float(cell_size)

        if origin is None:
            self.origin_x = -self.width / 2
            self.origin_z = -self.depth / 2
        else:
            self.origin_x = float(origin[0])
            self.origin_z = float(origin[1])

        self.columns = math.ceil(self.width / self.cell_size)
        self.rows = math.ceil(self.depth / self.cell_size)

        # Cada posição guarda os objetos que ocupam aquela célula.
        self._occupancy = {}

        # Guarda as células ocupadas por cada objeto.
        self._object_cells = {}

    @property
    def matrix(self):
        result = []

        for z in range(self.rows):
            row = []

            for x in range(self.columns):
                occupied = bool(self._occupancy.get((x, z)))
                row.append(1 if occupied else 0)

            result.append(row)

        return result

    def _cells_for_object(self, obj):
        bounds_min, bounds_max = obj.world_aabb()

        min_x = math.floor(
            (bounds_min.x - self.origin_x) / self.cell_size
        )

        min_z = math.floor(
            (bounds_min.z - self.origin_z) / self.cell_size
        )

        epsilon = 1e-9

        max_x = math.ceil(
            (bounds_max.x - self.origin_x) / self.cell_size - epsilon
        ) - 1

        max_z = math.ceil(
            (bounds_max.z - self.origin_z) / self.cell_size - epsilon
        ) - 1

        # Verifica se o objeto está dentro da sala.
        if (
            min_x < 0
            or min_z < 0
            or max_x >= self.columns
            or max_z >= self.rows
        ):
            return None

        cells = set()

        for z in range(min_z, max_z + 1):
            for x in range(min_x, max_x + 1):
                cells.add((x, z))

        return cells

    @staticmethod
    def _can_share_cell(obj, other):

        if obj.group_id is not None and obj.group_id == other.group_id:
            return True

        return (
            (obj.rests_on_surface and other.is_surface)
            or (obj.is_surface and other.rests_on_surface)
        )

    def can_place(self, obj):

        cells = self._cells_for_object(obj)

        if cells is None:
            return False

        for cell in cells:
            occupants = self._occupancy.get(cell, set())

            for other in occupants:
                if other is obj:
                    continue

                if not self._can_share_cell(obj, other):
                    return False

        return True
# Ver se o objeto pode ocupar as células sem colidir com outros objetos. Se puder, registra a ocupação e retorna True. Caso contrário, retorna False.
    def occupy(self, obj):

        if not self.can_place(obj):
            return False

        cells = self._cells_for_object(obj)

        # Remove a ocupação anterior, caso o objeto já esteja registrado.
        self.release(obj)

        for cell in cells:
            self._occupancy.setdefault(cell, set()).add(obj)

        self._object_cells[obj] = cells

        return True

    def release(self, obj):
        cells = self._object_cells.pop(obj, None)

        if cells is None:
            return False

        for cell in cells:
            occupants = self._occupancy.get(cell)

            if occupants is None:
                continue

            occupants.discard(obj)

            if not occupants:
                del self._occupancy[cell]

        return True
# Só serve para reconstruir a grade de colisão a partir de uma lista de objetos. Não é eficiente, mas se der ruim a gente vê outro jeito.
    def rebuild(self, objects):
        self.clear()

        rejected = []

        for obj in objects:
            if not self.occupy(obj):
                rejected.append(obj)

        return rejected

    def clear(self):
        """Limpa toda a matriz de ocupação."""

        self._occupancy.clear()
        self._object_cells.clear()

    def get_occupied_cells(self, obj):
        """Retorna as células ocupadas por determinado objeto."""

        return set(self._object_cells.get(obj, set()))
