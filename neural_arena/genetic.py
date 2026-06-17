import random

from .agent import Agent
from .brain import NeuralBrain


class GeneticAlgorithm:
    def __init__(self, mutation_rate=0.16, mutation_strength=0.22, elite_ratio=0.25):
        self.mutation_rate = mutation_rate
        self.mutation_strength = mutation_strength
        self.elite_ratio = elite_ratio

    def evolve_team(self, team, count):
        ranked = sorted(team.agents, key=lambda agent: agent.score, reverse=True)
        if not ranked:
            return []
        elite_count = max(1, int(len(ranked) * self.elite_ratio))
        elites = ranked[:elite_count]
        genomes = []
        for i in range(count):
            parent_a = random.choice(elites)
            parent_b = random.choice(ranked[:max(elite_count + 1, len(ranked) // 2)])
            brain_a = parent_a.brain if isinstance(parent_a.brain, NeuralBrain) else NeuralBrain()
            brain_b = parent_b.brain if isinstance(parent_b.brain, NeuralBrain) else NeuralBrain()
            brain = brain_a.crossover(brain_b).mutate(self.mutation_rate, self.mutation_strength)
            genes = dict(parent_a.genes)
            for key, value in genes.items():
                if random.random() < self.mutation_rate:
                    genes[key] = max(0.2, value + random.gauss(0, value * 0.06))
            genomes.append({"brain": brain, "genes": genes})
        return genomes
