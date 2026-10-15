import random
from pathlib import Path

from core.menu import GRAY, WHITE, YELLOW
from core.ui import ImageTexture

YEARS = [1943, 1949, 1966, 1989, 1992, 1995, 1997, 2005, 2012, 2016]  # anos dos trajes (filmes)
ASPECT = 0.7                                                          # largura/altura da imagem do traje
GREEN = (0.30, 0.90, 0.40, 1.0)
RED = (1.0, 0.40, 0.35, 1.0)


class SuitMinigame:
    """Minigame 2D do armário: arrastar cada traje (imagem) para o cabide do ano em que
    ele foi lançado. Enter confere; os certos ficam travados e os errados voltam à bandeja.

    Imagens (troque pelos seus arquivos, mantendo os nomes):
      minigame/fundo.png, minigame/cabide.png, minigame/trajes/traje_<ano>.png"""

    MARGIN = 40

    def __init__(self, folder):
        folder = Path(folder)
        self.bg = ImageTexture(folder / "fundo.png")
        self.hanger = ImageTexture(folder / "cabide.png")
        self.suits = {y: ImageTexture(folder / "trajes" / f"traje_{y}.png") for y in YEARS}
        self.active = False
        self.mouse = (0.0, 0.0)
        self.restart()

    # ---------- estado ----------
    def restart(self):
        self.order = YEARS[:]              # posição na bandeja -> ano do traje
        random.shuffle(self.order)
        self.placed = {}                   # ano do cabide -> ano do traje pendurado nele
        self.locked = set()                # cabides já conferidos e corretos
        self.drag = None                   # {"suit": ano, "dx": ..., "dy": ...}
        self.attempts = 0
        self.completed = False
        self.message, self.message_color = "Arraste cada traje para o cabide do ano certo.", GRAY

    def open(self):
        self.active = True
        self.drag = None

    def close(self):
        self.active = False
        self.drag = None

    def check(self):
        """Confere os trajes pendurados: os certos travam, os errados voltam para a bandeja."""
        pending = [h for h in self.placed if h not in self.locked]
        if not pending:
            self.message, self.message_color = "Pendure pelo menos um traje antes de conferir.", YELLOW
            return
        self.attempts += 1
        wrong = 0
        for hanger in pending:
            if self.placed[hanger] == hanger:
                self.locked.add(hanger)
            else:
                del self.placed[hanger]
                wrong += 1
        if len(self.locked) == len(YEARS):
            self.completed = True
            self.message = f"Parabéns! Todos os trajes estão no cabide certo (tentativas: {self.attempts})."
            self.message_color = GREEN
        elif wrong:
            self.message = f"{len(self.locked)}/{len(YEARS)} certos. {wrong} traje(s) errado(s) voltaram para a bandeja."
            self.message_color = RED
        else:
            self.message = f"{len(self.locked)}/{len(YEARS)} certos. Continue!"
            self.message_color = GREEN

    # ---------- layout (em pixels da janela) ----------
    def layout(self, win_w, win_h):
        n = len(YEARS)
        slot_w = (win_w - 2 * self.MARGIN) / n
        suit_w = min(slot_w * 0.86, 150.0)
        suit_h = suit_w / ASPECT
        hanger_w = suit_w
        hanger_h = hanger_w * 90 / 200
        hanger_y = 104
        suit_y = hanger_y + hanger_h * 0.78
        zone_top, zone_bottom = 70, suit_y + suit_h + 12
        tray_y = win_h - suit_h - 100
        return dict(n=n, slot_w=slot_w, suit_w=suit_w, suit_h=suit_h, hanger_w=hanger_w, hanger_h=hanger_h,
                    hanger_y=hanger_y, suit_y=suit_y, zone_top=zone_top, zone_bottom=zone_bottom, tray_y=tray_y,
                    win_w=win_w, win_h=win_h)

    def _slot_x(self, L, i):
        return self.MARGIN + i * L["slot_w"]

    def _hanger_suit_rect(self, L, i):
        x = self._slot_x(L, i) + (L["slot_w"] - L["suit_w"]) / 2
        return (x, L["suit_y"], L["suit_w"], L["suit_h"])

    def _tray_rect(self, L, i):
        x = self._slot_x(L, i) + (L["slot_w"] - L["suit_w"]) / 2
        return (x, L["tray_y"], L["suit_w"], L["suit_h"])

    def _zone_at(self, L, x, y):
        """Índice do cabide cuja área contém (x, y), ou None."""
        if not (L["zone_top"] <= y <= L["zone_bottom"]):
            return None
        i = int((x - self.MARGIN) // L["slot_w"])
        return i if 0 <= i < L["n"] else None

    def _buttons(self, L):
        y = L["win_h"] - 52
        right = L["win_w"] - self.MARGIN
        return {"check": (right - 110 - 12 - 190, y, 190, 34, "Conferir (Enter)"),
                "exit": (right - 110, y, 110, 34, "Sair (Esc)"),
                "restart": (self.MARGIN, y, 150, 34, "Recomeçar (R)")}

    @staticmethod
    def _inside(rect, x, y):
        return rect[0] <= x <= rect[0] + rect[2] and rect[1] <= y <= rect[1] + rect[3]

    # ---------- entrada do mouse ----------
    def mouse_move(self, x, y):
        self.mouse = (x, y)

    def mouse_press(self, x, y, win_size):
        L = self.layout(*win_size)
        self.mouse = (x, y)

        for name, b in self._buttons(L).items():
            if self._inside(b, x, y):
                {"check": self.check, "exit": self.close, "restart": self.restart}[name]()
                return

        for i, year in enumerate(self.order):                     # trajes soltos na bandeja
            if year not in self.placed.values():
                rect = self._tray_rect(L, i)
                if self._inside(rect, x, y):
                    self.drag = {"suit": year, "dx": x - rect[0], "dy": y - rect[1]}
                    return
        for i, hanger in enumerate(YEARS):                        # trajes pendurados (e ainda não travados)
            if hanger in self.placed and hanger not in self.locked:
                rect = self._hanger_suit_rect(L, i)
                if self._inside(rect, x, y):
                    self.drag = {"suit": self.placed.pop(hanger), "dx": x - rect[0], "dy": y - rect[1]}
                    return

    def mouse_release(self, x, y, win_size):
        if self.drag is None:
            return
        L = self.layout(*win_size)
        i = self._zone_at(L, x, y)
        if i is not None and YEARS[i] not in self.locked:
            self.placed[YEARS[i]] = self.drag["suit"]             # se já havia outro, ele volta à bandeja
        self.drag = None                                          # solto fora de um cabide: volta à bandeja

    # ---------- desenho ----------
    def draw(self, ui, win_w, win_h):
        L = self.layout(win_w, win_h)
        mx, my = self.mouse
        ui.image(self.bg, 0, 0, win_w, win_h)

        ui.rect(0, 0, win_w, 62, (0.05, 0.04, 0.05, 0.95))                    # título
        ui.rect(0, 62, win_w, 3, YELLOW)
        ui.text("ARMÁRIO DO BATMAN", 24, 8, 24, YELLOW)
        ui.text("Arraste cada traje para o cabide do ano em que ele apareceu nos filmes", 24, 38, 14, GRAY)

        ui.rect(self.MARGIN - 10, L["hanger_y"] + L["hanger_h"] * 0.28, win_w - 2 * self.MARGIN + 20, 6,
                (0.84, 0.70, 0.27, 1.0))                                      # barra dos cabides

        hover = self._zone_at(L, mx, my) if self.drag else None
        for i, year in enumerate(YEARS):
            sx = self._slot_x(L, i)
            cx = sx + L["slot_w"] / 2
            if i == hover and year not in self.locked:                        # área de soltar destacada
                ui.rect(sx + 2, L["zone_top"], L["slot_w"] - 4, L["zone_bottom"] - L["zone_top"], (1.0, 0.82, 0.10, 0.20))
            label = str(year)
            ui.text(label, cx - ui.text_width(label, 22) / 2, 76, 22, YELLOW)
            ui.image(self.hanger, cx - L["hanger_w"] / 2, L["hanger_y"], L["hanger_w"], L["hanger_h"])

            x, y, w, h = self._hanger_suit_rect(L, i)                         # vaga onde o traje pendura
            ui.rect(x, y, w, h, (1.0, 1.0, 1.0, 0.05))
            if year in self.placed:
                x, y, w, h = self._hanger_suit_rect(L, i)
                ui.rect(x - 3, y - 3, w + 6, h + 6, GREEN if year in self.locked else (0.85, 0.85, 0.85, 1.0))
                ui.image(self.suits[self.placed[year]], x, y, w, h)

        ui.text("Trajes", self.MARGIN, L["tray_y"] - 30, 18, WHITE)
        ui.rect(self.MARGIN - 10, L["tray_y"] - 8, win_w - 2 * self.MARGIN + 20, L["suit_h"] + 16, (0.0, 0.0, 0.0, 0.35))
        for i, year in enumerate(self.order):
            x, y, w, h = self._tray_rect(L, i)
            if year in self.placed.values() or (self.drag and self.drag["suit"] == year):
                ui.rect(x, y, w, h, (1, 1, 1, 0.06))                          # vaga vazia
            else:
                ui.rect(x - 2, y - 2, w + 4, h + 4, (0.45, 0.45, 0.48, 1.0))
                ui.image(self.suits[year], x, y, w, h)

        for rect in self._buttons(L).values():
            x, y, w, h, text = rect
            hot = self._inside(rect[:4], mx, my)
            ui.rect(x, y, w, h, YELLOW if hot else (0.55, 0.55, 0.58, 1.0))
            ui.rect(x + 2, y + 2, w - 4, h - 4, (0.10, 0.10, 0.12, 0.95))
            ui.text(text, x + (w - ui.text_width(text, 15)) / 2, y + 8, 15, YELLOW if hot else WHITE)

        ui.text(self.message, self.MARGIN, win_h - 92, 16, self.message_color)

        if self.drag:                                                         # traje sendo arrastado
            x, y = mx - self.drag["dx"], my - self.drag["dy"]
            ui.rect(x + 6, y + 6, L["suit_w"], L["suit_h"], (0, 0, 0, 0.45))
            ui.rect(x - 3, y - 3, L["suit_w"] + 6, L["suit_h"] + 6, YELLOW)
            ui.image(self.suits[self.drag["suit"]], x, y, L["suit_w"], L["suit_h"])
