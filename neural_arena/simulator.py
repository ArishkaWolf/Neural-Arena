import pygame

from .agent import Agent
from .brain import NeuralBrain, RuleBasedBrain
from .particles import ParticleSystem
from .statistics import Statistics
from .team import Team


class BattleSimulator:
    def __init__(self, arena, settings, teams, statistics=None):
        self.arena = arena
        self.settings = settings
        self.teams = teams
        self.projectiles = []
        self.particles = ParticleSystem()
        self.elapsed = 0
        self.finished = False
        self.winner = None
        self.statistics = statistics or Statistics()
        self.best_agent = None
        self.spawn()

    def spawn(self, genomes=None):
        left, right = self.arena.spawn_points(self.settings["agent_count"])
        for team in self.teams:
            team.reset()
        for i, pos in enumerate(left):
            genome = (genomes or {}).get(self.teams[0].name, [None] * len(left))[i] if genomes else None
            self.teams[0].agents.append(self.make_agent(self.teams[0], pos, genome))
        for i, pos in enumerate(right):
            genome = (genomes or {}).get(self.teams[1].name, [None] * len(right))[i] if genomes else None
            self.teams[1].agents.append(self.make_agent(self.teams[1], pos, genome))

    def make_agent(self, team, pos, genome=None):
        if genome:
            return Agent(team, pos, genome["brain"].clone(), dict(genome["genes"]))
        brain = NeuralBrain() if self.settings["ai_mode"] == "neural" else RuleBasedBrain()
        return Agent(team, pos, brain)

    def update(self, dt):
        if self.finished:
            self.particles.update(dt)
            return
        self.elapsed += dt
        for _ in range(self.settings["speed"]):
            step = dt / max(1, self.settings["speed"])
            for team in self.teams:
                for agent in team.alive_agents():
                    agent.update(step, self.arena, self.teams, self.projectiles, self.particles)
            for team in self.teams:
                for a in team.alive_agents():
                    for other_team in self.teams:
                        if other_team is team:
                            continue
                        for b in other_team.alive_agents():
                            delta = a.pos - b.pos
                            dist = delta.length()
                            if 0 < dist < a.radius + b.radius:
                                push = delta.normalize() * ((a.radius + b.radius - dist) * 0.5)
                                a.pos += push
                                b.pos -= push
            self.arena.apply_hazards(self.teams, step, self.particles)
            for projectile in self.projectiles:
                projectile.update(step, self.arena, self.teams)
            self.projectiles = [p for p in self.projectiles if p.alive]
            self.particles.update(step)
            self.check_finish()
            if self.finished:
                break

    def check_finish(self):
        alive = [team for team in self.teams if team.alive_agents()]
        if len(alive) <= 1 or self.elapsed >= self.settings["round_time"]:
            self.finished = True
            if len(alive) == 1:
                self.winner = alive[0]
            else:
                self.winner = max(self.teams, key=lambda t: sum(a.health for a in t.alive_agents()))
                if not self.winner.alive_agents():
                    self.winner = None
            if self.winner:
                self.winner.wins += 1
            self.statistics.collect_round(self.teams, self.winner, self.elapsed)
            self.best_agent = self.statistics.best_agent

    def draw(self, surface, show_vision=False):
        self.arena.draw(surface)
        best = self.best_live_agent()
        for projectile in self.projectiles:
            projectile.draw(surface)
        for team in self.teams:
            for agent in team.agents:
                agent.draw(surface, best=agent is best, show_vision=show_vision and agent is best)
        self.particles.draw(surface)

    def best_live_agent(self):
        alive = [agent for team in self.teams for agent in team.alive_agents()]
        return max(alive, key=lambda a: a.score, default=self.best_agent)
