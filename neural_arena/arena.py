import random

import pygame

from .constants import ARENA_RECT, DANGER, PANEL_2, WALL
from .utils import circle_rect_overlap, line_intersects_rect


class Arena:
    def __init__(self, name, walls=None, covers=None, hazards=None):
        self.name = name
        self.bounds = pygame.Rect(ARENA_RECT)
        self.walls = walls or []
        self.covers = covers or []
        self.hazards = hazards or []

    @classmethod
    def presets(cls):
        x, y, w, h = ARENA_RECT
        return [
            cls("Crossfire Grid", [
                pygame.Rect(x + 235, y + 120, 38, 390),
                pygame.Rect(x + 610, y + 120, 38, 390),
                pygame.Rect(x + 340, y + 282, 205, 38),
            ], hazards=[pygame.Rect(x + 415, y + 40, 70, 90), pygame.Rect(x + 405, y + 505, 90, 70)]),
            cls("Twin Bastions", [
                pygame.Rect(x + 145, y + 110, 150, 32),
                pygame.Rect(x + 145, y + 485, 150, 32),
                pygame.Rect(x + 590, y + 110, 150, 32),
                pygame.Rect(x + 590, y + 485, 150, 32),
                pygame.Rect(x + 410, y + 260, 64, 110),
            ], hazards=[pygame.Rect(x + 397, y + 178, 90, 48), pygame.Rect(x + 397, y + 405, 90, 48)]),
            cls("Hazard Rings", [
                pygame.Rect(x + 185, y + 180, 95, 34),
                pygame.Rect(x + 610, y + 180, 95, 34),
                pygame.Rect(x + 185, y + 418, 95, 34),
                pygame.Rect(x + 610, y + 418, 95, 34),
            ], hazards=[pygame.Rect(x + 365, y + 220, 150, 190)]),
            cls("Broken Labyrinth", [
                pygame.Rect(x + 145, y + 110, 36, 405),
                pygame.Rect(x + 282, y + 92, 36, 355),
                pygame.Rect(x + 445, y + 185, 36, 405),
                pygame.Rect(x + 612, y + 92, 36, 355),
                pygame.Rect(x + 740, y + 220, 36, 295),
            ], hazards=[pygame.Rect(x + 330, y + 498, 260, 50)]),
            cls("Open Reactor", [
                pygame.Rect(x + 360, y + 135, 165, 35),
                pygame.Rect(x + 360, y + 462, 165, 35),
                pygame.Rect(x + 295, y + 230, 35, 170),
                pygame.Rect(x + 555, y + 230, 35, 170),
            ], hazards=[pygame.Rect(x + 388, y + 235, 110, 160)]),
            cls.random_arena(),
        ]

    @classmethod
    def random_arena(cls):
        x, y, w, h = ARENA_RECT
        walls = []
        hazards = []
        for _ in range(9):
            rw = random.randint(32, 120)
            rh = random.randint(28, 145)
            rect = pygame.Rect(random.randint(x + 95, x + w - 170), random.randint(y + 52, y + h - 175), rw, rh)
            if not (rect.left < x + 180 or rect.right > x + w - 180):
                walls.append(rect)
        for _ in range(3):
            hazards.append(pygame.Rect(random.randint(x + 250, x + w - 350), random.randint(y + 95, y + h - 170), random.randint(70, 135), random.randint(45, 105)))
        return cls("Procedural Rift", walls, hazards=hazards)

    def spawn_points(self, count):
        left = []
        right = []
        for i in range(count):
            offset = (i - (count - 1) / 2) * 34
            left.append(pygame.Vector2(self.bounds.left + 82, self.bounds.centery + offset))
            right.append(pygame.Vector2(self.bounds.right - 82, self.bounds.centery + offset))
        return left, right

    def has_line_of_sight(self, a, b):
        return not any(line_intersects_rect(a, b, wall) for wall in self.walls)

    def apply_hazards(self, teams, dt, particles):
        for hazard in self.hazards:
            for team in teams:
                for agent in team.alive_agents():
                    if circle_rect_overlap(agent.pos, agent.radius, hazard):
                        agent.take_damage(8 * dt, None)
                        if random.random() < 0.07:
                            particles.burst(agent.pos, (255, 93, 106), 2)

    def draw(self, surface):
        pygame.draw.rect(surface, (11, 18, 32), self.bounds, border_radius=8)
        for gx in range(self.bounds.left, self.bounds.right, 36):
            pygame.draw.line(surface, (18, 29, 48), (gx, self.bounds.top), (gx, self.bounds.bottom))
        for gy in range(self.bounds.top, self.bounds.bottom, 36):
            pygame.draw.line(surface, (18, 29, 48), (self.bounds.left, gy), (self.bounds.right, gy))
        for hazard in self.hazards:
            pygame.draw.rect(surface, DANGER, hazard, border_radius=5)
            pygame.draw.rect(surface, (255, 102, 116), hazard, 1, border_radius=5)
        for wall in self.walls:
            pygame.draw.rect(surface, WALL, wall, border_radius=4)
            pygame.draw.rect(surface, (122, 162, 204), wall, 2, border_radius=4)
        pygame.draw.rect(surface, (69, 110, 154), self.bounds, 2, border_radius=8)
