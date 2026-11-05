from dataclasses import dataclass

YELLOW = (1.0, 0.82, 0.10, 1.0)
WHITE = (1.0, 1.0, 1.0, 1.0)
GRAY = (0.65, 0.65, 0.70, 1.0)


@dataclass
class CatalogItem:
    name: str
    model: object              # Model ou Mesh que será instanciado na cena
    color: tuple = (1, 1, 1)   # cor base do objeto (multiplica a textura)
    is_surface: bool = False        # outros itens podem ser apoiados em cima dele (ex.: bancada)
    rests_on_surface: bool = False  # ao passar sobre uma superfície, fica apoiado nela (ex.: boneco)
    pickup_kind: str = None         # se não for None, pode ser pego na câmera 2 (chave da mochila)
    opens_minigame: bool = False    # clicar no objeto (sem arrastar) abre o minigame dos trajes
    spawn_factory: object = None   # função que cria um grupo de objetos (ex.: reator)


class CatalogMenu:
    """Painel do catálogo: lista de itens clicáveis, desenhado em 2D (HUD)."""

    X, Y, W = 16, 16, 300
    HEADER, ROW, FOOTER = 64, 40, 78

    def __init__(self, items):
        self.items = items
        self.hover = None  # índice do item sob o cursor

    @property
    def height(self):
        return self.HEADER + len(self.items) * self.ROW + self.FOOTER

    def contains(self, x, y):
        return self.X <= x <= self.X + self.W and self.Y <= y <= self.Y + self.height

    def item_at(self, x, y):
        if not self.contains(x, y):
            return None
        i = int((y - (self.Y + self.HEADER)) // self.ROW)
        return i if 0 <= i < len(self.items) else None

    def update_hover(self, x, y):
        self.hover = self.item_at(x, y)

    def draw(self, ui):
        x, y, w, h = self.X, self.Y, self.W, self.height

        ui.rect(x, y, w, h, YELLOW)                                 # borda amarela
        ui.rect(x + 2, y + 2, w - 4, h - 4, (0.04, 0.04, 0.07, 0.88))

        ui.text("CATÁLOGO", x + 16, y + 10, 22, YELLOW)
        ui.text("clique para adicionar na batcaverna", x + 16, y + 38, 13, GRAY)

        for i, item in enumerate(self.items):
            row_y = y + self.HEADER + i * self.ROW
            if i == self.hover:
                ui.rect(x + 2, row_y, w - 4, self.ROW, (1.0, 0.82, 0.10, 0.16))
                ui.rect(x + 2, row_y, 4, self.ROW, YELLOW)
            ui.text(item.name, x + 20, row_y + 10, 18, WHITE)

        foot_y = y + self.HEADER + len(self.items) * self.ROW
        ui.rect(x + 16, foot_y + 4, w - 32, 1, (1.0, 1.0, 1.0, 0.2))
        ui.text("arraste um objeto para movê-lo", x + 16, foot_y + 12, 13, GRAY)
        ui.text("scroll: girar  |  delete: remover", x + 16, foot_y + 32, 13, GRAY)
        ui.text("F2: explorar  |  F1: organizar", x + 16, foot_y + 52, 13, GRAY)
