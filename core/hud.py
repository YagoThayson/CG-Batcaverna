from core.menu import GRAY, WHITE, YELLOW
from core.ui import ImageTexture

LABELS = {"carta": "Cartas do Coringa", "batarangue": "Batarangues", "boneco": "Boneco Batman"}
ITEM_NAMES = {"carta": "Carta do Coringa", "batarangue": "Batarangue", "boneco": "Boneco Batman"}


class FirstPersonHUD:
    """HUD da câmera 2: mira, aviso de item ao alcance, hotbar estilo Minecraft e
    progresso das cartas."""

    SLOT, GAP, ICON = 52, 4, 40

    def __init__(self, icons_dir):
        self.icons = {kind: ImageTexture(icons_dir / f"{kind}.png") for kind in LABELS}

    def draw(self, ui, win_w, win_h, inventory, total_cards, prompt=None):
        cx, cy = win_w / 2, win_h / 2

        # mira
        ui.rect(cx - 1, cy - 8, 2, 16, (1, 1, 1, 0.85))
        ui.rect(cx - 8, cy - 1, 16, 2, (1, 1, 1, 0.85))

        # aviso do que está sendo mirado (ex.: "[E] pegar: ..." ou "[Clique] abrir ...")
        if prompt:
            w = ui.text_width(prompt, 16)
            ui.rect(cx - w / 2 - 10, cy + 20, w + 20, 30, (0.0, 0.0, 0.0, 0.6))
            ui.text(prompt, cx - w / 2, cy + 25, 16, YELLOW)

        self._draw_hotbar(ui, win_w, win_h, inventory)
        self._draw_progress(ui, inventory, total_cards)

    def _draw_hotbar(self, ui, win_w, win_h, inventory):
        s, n = self.SLOT, inventory.SLOTS
        x0 = (win_w - (n * s + (n - 1) * self.GAP)) / 2
        y0 = win_h - s - 18

        for i, slot in enumerate(inventory.slots):
            x = x0 + i * (s + self.GAP)
            if i == inventory.selected:
                ui.rect(x - 2, y0 - 2, s + 4, s + 4, WHITE)                  # moldura branca
                ui.rect(x + 1, y0 + 1, s - 2, s - 2, (0.16, 0.16, 0.20, 0.92))
            else:
                ui.rect(x, y0, s, s, (0.45, 0.45, 0.48, 1.0))                # moldura cinza
                ui.rect(x + 2, y0 + 2, s - 4, s - 4, (0.08, 0.08, 0.10, 0.80))
            if slot is None:
                continue

            kind, count = slot
            pad = (s - self.ICON) / 2
            ui.image(self.icons[kind], x + pad, y0 + pad, self.ICON, self.ICON)
            if count > 1:                                                   # quantidade (canto inferior direito)
                label = str(count)
                tx = x + s - 5 - ui.text_width(label, 15)
                ui.text(label, tx + 1, y0 + s - 20 + 1, 15, (0, 0, 0, 1))   # sombra
                ui.text(label, tx, y0 + s - 20, 15, WHITE)

        kind = inventory.selected_kind()                                    # nome do item na mão
        if kind is not None:
            name = ITEM_NAMES[kind]
            nx = (win_w - ui.text_width(name, 16)) / 2
            ui.text(name, nx + 1, y0 - 30 + 1, 16, (0, 0, 0, 1))
            ui.text(name, nx, y0 - 30, 16, WHITE)

    def _draw_progress(self, ui, inventory, total_cards):
        got = inventory.count("carta")
        ui.rect(16, 16, 470, 56, YELLOW)
        ui.rect(18, 18, 466, 52, (0.04, 0.04, 0.07, 0.85))
        ui.text(f"Cartas do Coringa: {got}/{total_cards}", 30, 24, 16, YELLOW if got >= total_cards else WHITE)
        ui.text("1-9 ou scroll: trocar item  |  E: pegar  |  clique: arremessar  |  F1: organizar", 30, 50, 11, GRAY)
