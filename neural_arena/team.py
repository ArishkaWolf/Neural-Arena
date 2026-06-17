from dataclasses import dataclass, field


@dataclass
class Team:
    name: str
    color: tuple
    agents: list = field(default_factory=list)
    wins: int = 0

    def alive_agents(self):
        return [agent for agent in self.agents if agent.alive]

    def reset(self):
        self.agents.clear()
