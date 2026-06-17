import pygame

from .constants import GREEN, MUTED, RED, TEXT, YELLOW


class Statistics:
    def __init__(self):
        self.history = []
        self.rounds = []
        self.generation = 0
        self.best_agent = None

    def collect_round(self, teams, winner, elapsed):
        data = {
            "winner": winner.name if winner else "Draw",
            "time": elapsed,
            "teams": {},
        }
        for team in teams:
            agents = team.agents
            shots = sum(a.stats["shots"] for a in agents)
            hits = sum(a.stats["shots_hit"] for a in agents)
            damage = sum(a.stats["damage"] for a in agents)
            alive = len(team.alive_agents())
            avg_life = sum(a.stats["survival"] for a in agents) / max(1, len(agents))
            data["teams"][team.name] = {
                "damage": damage,
                "alive": alive,
                "avg_life": avg_life,
                "accuracy": hits / max(1, shots),
                "wins": team.wins,
            }
        all_agents = [a for t in teams for a in t.agents]
        self.best_agent = max(all_agents, key=lambda a: a.score, default=None)
        self.rounds.append(data)
        return data

    def record_generation(self, generation, best_score, avg_score):
        self.generation = generation
        self.history.append({"generation": generation, "best": best_score, "avg": avg_score})

    def to_dict(self):
        return {"rounds": self.rounds, "history": self.history}

    def draw_graph(self, surface, rect, font):
        pygame.draw.rect(surface, (13, 21, 35), rect, border_radius=6)
        pygame.draw.rect(surface, (58, 83, 112), rect, 1, border_radius=6)
        surface.blit(font.render("Evolution progress", True, TEXT), (rect.x + 10, rect.y + 8))
        if len(self.history) < 2:
            surface.blit(font.render("Run evolution to plot scores", True, MUTED), (rect.x + 10, rect.y + 38))
            return
        values = [h["best"] for h in self.history]
        avgs = [h["avg"] for h in self.history]
        max_v = max(max(values), 1)
        min_v = min(min(avgs), min(values))
        span = max(1, max_v - min_v)

        def points(series):
            result = []
            for i, value in enumerate(series):
                px = rect.x + 12 + i * (rect.w - 24) / max(1, len(series) - 1)
                py = rect.bottom - 14 - (value - min_v) / span * (rect.h - 52)
                result.append((px, py))
            return result

        pygame.draw.lines(surface, YELLOW, False, points(values), 2)
        pygame.draw.lines(surface, GREEN, False, points(avgs), 2)
