import pygame

from .utils import circle_rect_overlap


class Projectile:
    def __init__(self, pos, vel, team, damage, owner, color):
        self.pos = pygame.Vector2(pos)
        self.vel = pygame.Vector2(vel)
        self.team = team
        self.damage = damage
        self.owner = owner
        self.color = color
        self.radius = 4
        self.life = 1.45
        self.alive = True
        self.hit = False

    def update(self, dt, arena, teams):
        if not self.alive:
            return
        self.life -= dt
        previous = self.pos.copy()
        self.pos += self.vel * dt
        if self.life <= 0 or not arena.bounds.collidepoint(self.pos):
            self.alive = False
            return
        for wall in arena.walls:
            if circle_rect_overlap(self.pos, self.radius, wall):
                self.alive = False
                return
        for team in teams:
            if team is self.team:
                continue
            for agent in team.alive_agents():
                if agent.pos.distance_squared_to(self.pos) <= (agent.radius + self.radius) ** 2:
                    agent.take_damage(self.damage, self.owner)
                    self.owner.stats["shots_hit"] += 1
                    self.hit = True
                    self.alive = False
                    return
        if previous.distance_squared_to(self.pos) < 0.01:
            self.alive = False

    def draw(self, surface):
        pygame.draw.circle(surface, self.color, self.pos, self.radius)
        pygame.draw.circle(surface, (255, 255, 255), self.pos, 2)
