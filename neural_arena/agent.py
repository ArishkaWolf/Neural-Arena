import math
import random

import pygame

from .brain import NeuralBrain, RuleBasedBrain
from .projectile import Projectile
from .utils import angle_wrap, circle_rect_overlap, clamp, line_intersects_rect, rand_vec, vec_from_angle


class Agent:
    next_id = 1

    def __init__(self, team, pos, brain=None, genes=None):
        self.id = Agent.next_id
        Agent.next_id += 1
        self.team = team
        self.pos = pygame.Vector2(pos)
        self.vel = pygame.Vector2()
        self.angle = random.random() * math.tau
        self.radius = 12
        self.max_health = 100
        self.health = self.max_health
        self.max_energy = 100
        self.energy = self.max_energy
        self.age = 0
        self.alive = True
        self.score = 0
        self.trail = []
        self.cooldown = random.random() * 0.35
        self.melee_cooldown = 0
        self.brain = brain or RuleBasedBrain()
        self.genes = genes or self.random_genes()
        self.stats = {
            "damage": 0,
            "kills": 0,
            "shots": 0,
            "shots_hit": 0,
            "survival": 0,
        }

    @staticmethod
    def random_genes():
        return {
            "speed": random.uniform(78, 122),
            "vision": random.uniform(210, 330),
            "damage": random.uniform(11, 18),
            "reload": random.uniform(0.55, 0.95),
            "range": random.uniform(150, 235),
        }

    def clone_genome(self):
        return {
            "brain": self.brain.clone(),
            "genes": dict(self.genes),
        }

    def inputs(self, arena, enemies, projectiles):
        nearest = None
        nearest_dist = 99999
        for enemy in enemies:
            if not enemy.alive:
                continue
            distance = self.pos.distance_to(enemy.pos)
            if distance < nearest_dist and arena.has_line_of_sight(self.pos, enemy.pos):
                nearest = enemy
                nearest_dist = distance
        if nearest is None:
            enemy_angle = 0
            enemy_dist = 1
        else:
            target_vec = nearest.pos - self.pos
            enemy_angle = angle_wrap(math.atan2(target_vec.y, target_vec.x) - self.angle)
            enemy_dist = clamp(nearest_dist / self.genes["vision"], 0, 1)
        danger = 0
        for projectile in projectiles:
            if projectile.team is not self.team and projectile.pos.distance_to(self.pos) < 84:
                danger = max(danger, 1 - projectile.pos.distance_to(self.pos) / 84)
        return {
            "enemy": nearest,
            "enemy_dist_raw": nearest_dist,
            "enemy_dist": enemy_dist,
            "enemy_angle": enemy_angle,
            "health": self.health / self.max_health,
            "energy": self.energy / self.max_energy,
            "projectile_danger": danger,
        }

    def update(self, dt, arena, teams, projectiles, particles):
        if not self.alive:
            return
        self.age += dt
        self.stats["survival"] = self.age
        self.cooldown = max(0, self.cooldown - dt)
        self.melee_cooldown = max(0, self.melee_cooldown - dt)
        self.energy = clamp(self.energy + 26 * dt, 0, self.max_energy)
        enemies = [agent for team in teams if team is not self.team for agent in team.agents]
        sensed = self.inputs(arena, enemies, projectiles)
        decision = self.brain.decide(sensed)

        self.angle += decision["turn"] * 3.0 * dt
        forward = vec_from_angle(self.angle)
        side = pygame.Vector2(-forward.y, forward.x)
        movement = forward * (decision["forward"] - decision["retreat"] * 0.85)
        movement += side * decision.get("strafe", 0) * 0.65
        if movement.length_squared() > 1:
            movement = movement.normalize()
        self.vel = movement * self.genes["speed"]
        if decision["retreat"] > 0.45 and self.energy > 8:
            self.vel += rand_vec(42)
            self.energy -= 18 * dt
        self.move(dt, arena)

        enemy = sensed["enemy"]
        if enemy is not None:
            self.try_melee(enemy, particles)
            if decision["attack"] > 0.5:
                self.try_shoot(enemy, projectiles, particles)

        self.trail.append(self.pos.copy())
        if len(self.trail) > 20:
            self.trail.pop(0)
        self.score = self.stats["damage"] + self.stats["kills"] * 80 + self.age * 2 + self.health * 0.2

    def move(self, dt, arena):
        next_pos = self.pos + self.vel * dt
        next_pos.x = clamp(next_pos.x, arena.bounds.left + self.radius, arena.bounds.right - self.radius)
        next_pos.y = clamp(next_pos.y, arena.bounds.top + self.radius, arena.bounds.bottom - self.radius)
        original = self.pos.copy()
        self.pos.x = next_pos.x
        if any(circle_rect_overlap(self.pos, self.radius, wall) for wall in arena.walls):
            self.pos.x = original.x
        self.pos.y = next_pos.y
        if any(circle_rect_overlap(self.pos, self.radius, wall) for wall in arena.walls):
            self.pos.y = original.y

    def try_melee(self, enemy, particles):
        if self.melee_cooldown > 0:
            return
        if self.pos.distance_to(enemy.pos) < self.radius + enemy.radius + 10:
            self.melee_cooldown = 0.7
            damage = self.genes["damage"] * 0.62
            enemy.take_damage(damage, self)
            particles.burst((self.pos + enemy.pos) * 0.5, self.team.color, 9)

    def try_shoot(self, enemy, projectiles, particles):
        if self.cooldown > 0 or self.energy < 18:
            return
        if self.pos.distance_to(enemy.pos) > self.genes["range"]:
            return
        target_angle = math.atan2((enemy.pos - self.pos).y, (enemy.pos - self.pos).x)
        if abs(angle_wrap(target_angle - self.angle)) > 0.58:
            return
        self.cooldown = self.genes["reload"]
        self.energy -= 18
        self.stats["shots"] += 1
        direction = vec_from_angle(self.angle)
        projectiles.append(Projectile(self.pos + direction * 18, direction * 360, self.team, self.genes["damage"], self, self.team.color))
        particles.burst(self.pos + direction * 18, self.team.color, 4)

    def take_damage(self, amount, source):
        if not self.alive:
            return
        self.health -= amount
        if source is not None:
            source.stats["damage"] += amount
        if self.health <= 0:
            self.alive = False
            if source is not None:
                source.stats["kills"] += 1

    def draw(self, surface, best=False, show_vision=False):
        if not self.alive:
            return
        if show_vision:
            vision = pygame.Surface(surface.get_size(), pygame.SRCALPHA)
            pygame.draw.circle(vision, (*self.team.color, 24), self.pos, int(self.genes["vision"]), 1)
            surface.blit(vision, (0, 0))
        for i, point in enumerate(self.trail):
            alpha = int(18 + 90 * i / max(1, len(self.trail)))
            color = tuple(int(c * 0.55) for c in self.team.color)
            pygame.draw.circle(surface, color, point, max(1, i // 4))
        direction = vec_from_angle(self.angle)
        side = pygame.Vector2(-direction.y, direction.x)
        nose = self.pos + direction * 16
        left = self.pos - direction * 10 + side * 10
        right = self.pos - direction * 10 - side * 10
        if best:
            pygame.draw.circle(surface, (255, 241, 130), self.pos, 20, 2)
        pygame.draw.polygon(surface, self.team.color, [nose, left, right])
        pygame.draw.circle(surface, (7, 11, 18), self.pos, 6)
        health_w = 28
        pygame.draw.rect(surface, (40, 55, 72), (self.pos.x - 14, self.pos.y - 23, health_w, 4))
        pygame.draw.rect(surface, (106, 255, 164), (self.pos.x - 14, self.pos.y - 23, health_w * max(0, self.health / self.max_health), 4))
