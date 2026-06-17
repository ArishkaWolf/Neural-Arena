import pygame

from .constants import CYAN, GREEN, MUTED, PANEL, PANEL_2, RED, TEXT, YELLOW


class Button:
    def __init__(self, rect, text, action):
        self.rect = pygame.Rect(rect)
        self.text = text
        self.action = action

    def draw(self, surface, font, mouse):
        hover = self.rect.collidepoint(mouse)
        color = (33, 55, 82) if hover else PANEL_2
        pygame.draw.rect(surface, color, self.rect, border_radius=6)
        pygame.draw.rect(surface, CYAN if hover else (63, 88, 120), self.rect, 1, border_radius=6)
        label = font.render(self.text, True, TEXT)
        surface.blit(label, label.get_rect(center=self.rect.center))


class UI:
    def __init__(self):
        self.buttons = []
        self.font = None
        self.big = None
        self.small = None

    def set_fonts(self):
        self.font = pygame.font.Font(None, 26)
        self.big = pygame.font.Font(None, 54)
        self.small = pygame.font.Font(None, 20)

    def title(self, surface, text, subtitle=None):
        label = self.big.render(text, True, TEXT)
        surface.blit(label, (44, 28))
        if subtitle:
            surface.blit(self.font.render(subtitle, True, MUTED), (48, 76))

    def panel(self, surface, rect, title=None):
        pygame.draw.rect(surface, PANEL, rect, border_radius=8)
        pygame.draw.rect(surface, (55, 79, 107), rect, 1, border_radius=8)
        if title:
            surface.blit(self.font.render(title, True, TEXT), (rect.x + 16, rect.y + 12))

    def draw_buttons(self, surface):
        mouse = pygame.mouse.get_pos()
        for button in self.buttons:
            button.draw(surface, self.font, mouse)

    def handle_event(self, event):
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            for button in self.buttons:
                if button.rect.collidepoint(event.pos):
                    return button.action
        return None

    def stat_line(self, surface, x, y, name, value, color=TEXT):
        surface.blit(self.small.render(name, True, MUTED), (x, y))
        value_label = self.small.render(str(value), True, color)
        surface.blit(value_label, (x + 170, y))
