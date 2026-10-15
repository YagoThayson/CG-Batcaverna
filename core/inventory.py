class Inventory:
    """Inventário estilo Minecraft: uma hotbar de 9 slots, cada slot com um tipo de item
    e a quantidade (pilha). O slot selecionado define o item que fica na mão."""

    SLOTS = 9

    def __init__(self):
        self.slots = [None] * self.SLOTS   # cada slot: [tipo, quantidade] ou None
        self.selected = 0

    def add(self, kind, amount=1):
        """Soma na pilha que já tem esse tipo; senão usa o primeiro slot vazio.
        Devolve False se não couber (hotbar cheia)."""
        for slot in self.slots:
            if slot is not None and slot[0] == kind:
                slot[1] += amount
                return True
        for i, slot in enumerate(self.slots):
            if slot is None:
                self.slots[i] = [kind, amount]
                return True
        return False

    def remove(self, kind, amount=1):
        """Tira da pilha desse tipo (o slot esvazia ao chegar em 0). False se não houver."""
        for i, slot in enumerate(self.slots):
            if slot is not None and slot[0] == kind and slot[1] >= amount:
                slot[1] -= amount
                if slot[1] == 0:
                    self.slots[i] = None
                return True
        return False

    def count(self, kind):
        return sum(slot[1] for slot in self.slots if slot is not None and slot[0] == kind)

    def selected_kind(self):
        slot = self.slots[self.selected]
        return slot[0] if slot is not None else None

    def scroll(self, step):
        """Troca o slot selecionado (step = +1 próximo, -1 anterior), dando a volta."""
        self.selected = (self.selected + step) % self.SLOTS
