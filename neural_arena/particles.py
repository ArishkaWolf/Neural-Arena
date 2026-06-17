import random

import pygame

from .utils import rand_vec


class ParticleSystem:
    def __init__(self):
        self.particles = []

    def burst(self, pos, color, count=10):
        for _ in range(count):
            self.particles.append({
                "pos": pygame.Vector2(pos),
                "vel": rand_vec(random.uniform(30, 145)),
                "life": random.uniform(0.25, 0.7),
                "max": 0.7,
                "color": color,
                "size": random.uniform(2, 5),
            })

    def update(self, dt):
        for particle in self.particles:
            particle["life"] -= dt
            particle["pos"] += particle["vel"] * dt
            particle["vel"] *= 0.96
        self.particles = [p for p in self.particles if p["life"] > 0]

    def draw(self, surface):
        for particle in self.particles:
            alpha = max(0, min(255, int(255 * particle["life"] / particle["max"])))
            color = tuple(min(255, c + 35) for c in particle["color"])
            pygame.draw.circle(surface, color, particle["pos"], int(particle["size"] * alpha / 255))
