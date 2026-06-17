import pygame

from .arena import Arena
from .constants import BG, CYAN, HEIGHT, MAGENTA, MUTED, PANEL_RECT, TEXT, WIDTH
from .genetic import GeneticAlgorithm
from .save_manager import SaveManager
from .simulator import BattleSimulator
from .statistics import Statistics
from .team import Team
from .ui import Button, UI


class Game:
    def __init__(self):
        pygame.init()
        pygame.display.set_caption("Neural Arena")
        self.screen = pygame.display.set_mode((WIDTH, HEIGHT))
        self.clock = pygame.time.Clock()
        self.ui = UI()
        self.ui.set_fonts()
        self.save = SaveManager()
        self.default_settings = {
            "agent_count": 6,
            "ai_mode": "rule",
            "round_time": 90,
            "speed": 1,
            "generations": 8,
        }
        self.settings = self.save.load_settings(self.default_settings)
        self.statistics = Statistics()
        self.arenas = Arena.presets()
        self.arena_index = 0
        self.teams = [Team("Cyan", CYAN), Team("Magenta", MAGENTA)]
        self.simulator = None
        self.ga = GeneticAlgorithm()
        self.state = "menu"
        self.paused = False
        self.show_vision = True
        self.evolution_running = False
        self.current_generation = 0
        self.genomes = None
        self.running = True

    def run(self):
        while self.running:
            dt = self.clock.tick(60) / 1000
            self.handle_events()
            self.update(dt)
            self.draw()
        self.save.save_settings(self.settings)
        pygame.quit()

    def handle_events(self):
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False
            if event.type == pygame.KEYDOWN:
                self.handle_key(event.key)
            action = self.ui.handle_event(event)
            if action:
                self.dispatch(action)

    def handle_key(self, key):
        if key == pygame.K_ESCAPE:
            if self.state == "simulation":
                self.paused = not self.paused
            else:
                self.state = "menu"
        if key == pygame.K_SPACE and self.state == "simulation":
            self.paused = not self.paused
        if key == pygame.K_TAB and self.state == "simulation":
            self.show_vision = not self.show_vision
        if key == pygame.K_f and self.state == "simulation":
            self.settings["speed"] = 1 if self.settings["speed"] >= 4 else self.settings["speed"] * 2

    def dispatch(self, action):
        if action == "quit":
            self.running = False
        elif action == "setup":
            self.state = "setup"
        elif action == "arena":
            self.state = "arena"
        elif action == "start":
            self.start_battle()
        elif action == "results":
            self.state = "results"
        elif action == "evolution":
            self.start_evolution()
        elif action == "menu":
            self.state = "menu"
        elif action == "agents_minus":
            self.settings["agent_count"] = max(2, self.settings["agent_count"] - 1)
        elif action == "agents_plus":
            self.settings["agent_count"] = min(14, self.settings["agent_count"] + 1)
        elif action == "mode":
            self.settings["ai_mode"] = "neural" if self.settings["ai_mode"] == "rule" else "rule"
        elif action == "speed":
            self.settings["speed"] = 1 if self.settings["speed"] >= 4 else self.settings["speed"] * 2
        elif action == "gen_minus":
            self.settings["generations"] = max(1, self.settings["generations"] - 1)
        elif action == "gen_plus":
            self.settings["generations"] = min(40, self.settings["generations"] + 1)
        elif action == "arena_prev":
            self.arena_index = (self.arena_index - 1) % len(self.arenas)
        elif action == "arena_next":
            self.arena_index = (self.arena_index + 1) % len(self.arenas)

    def start_battle(self):
        self.paused = False
        self.evolution_running = False
        self.simulator = BattleSimulator(self.arenas[self.arena_index], self.settings, self.teams, self.statistics)
        self.state = "simulation"

    def start_evolution(self):
        self.settings["ai_mode"] = "neural"
        self.current_generation = 1
        self.evolution_running = True
        self.genomes = None
        self.simulator = BattleSimulator(self.arenas[self.arena_index], self.settings, self.teams, self.statistics)
        self.state = "evolution"

    def update(self, dt):
        if self.state in ("simulation", "evolution") and self.simulator and not self.paused:
            self.simulator.update(dt)
            if self.simulator.finished:
                if self.evolution_running:
                    self.advance_evolution()
                else:
                    self.save.save_statistics(self.statistics)
                    self.save.save_best_agents(self.teams)
                    self.state = "results"

    def advance_evolution(self):
        all_agents = [agent for team in self.teams for agent in team.agents]
        best = max((a.score for a in all_agents), default=0)
        avg = sum(a.score for a in all_agents) / max(1, len(all_agents))
        self.statistics.record_generation(self.current_generation, best, avg)
        self.save.save_statistics(self.statistics)
        self.save.save_best_agents(self.teams)
        if self.current_generation >= self.settings["generations"]:
            self.evolution_running = False
            self.state = "results"
            return
        self.genomes = {
            team.name: self.ga.evolve_team(team, self.settings["agent_count"])
            for team in self.teams
        }
        self.current_generation += 1
        self.simulator = BattleSimulator(self.arenas[self.arena_index], self.settings, self.teams, self.statistics)
        self.simulator.spawn(self.genomes)

    def draw(self):
        self.screen.fill(BG)
        if self.state == "menu":
            self.draw_menu()
        elif self.state == "setup":
            self.draw_setup()
        elif self.state == "arena":
            self.draw_arena_select()
        elif self.state in ("simulation", "evolution"):
            self.draw_simulation()
        elif self.state == "results":
            self.draw_results()
        pygame.display.flip()

    def draw_menu(self):
        self.ui.title(self.screen, "Neural Arena", "AI battle simulator / sandbox / auto-battler")
        self.ui.buttons = [
            Button((64, 160, 280, 48), "Team setup", "setup"),
            Button((64, 222, 280, 48), "Select arena", "arena"),
            Button((64, 284, 280, 48), "Start battle", "start"),
            Button((64, 346, 280, 48), "Run evolution", "evolution"),
            Button((64, 408, 280, 48), "Quit", "quit"),
        ]
        self.ui.panel(self.screen, pygame.Rect(430, 152, 690, 350), "Current sandbox")
        lines = [
            f"Agents per team: {self.settings['agent_count']}",
            f"AI mode: {self.settings['ai_mode']}",
            f"Arena: {self.arenas[self.arena_index].name}",
            f"Evolution generations: {self.settings['generations']}",
            "Controls: Esc/Space pause, F speed, Tab vision",
        ]
        for i, line in enumerate(lines):
            self.screen.blit(self.ui.font.render(line, True, TEXT if i < 4 else MUTED), (462, 210 + i * 38))
        self.ui.draw_buttons(self.screen)

    def draw_setup(self):
        self.ui.title(self.screen, "Team Setup", "Configure bots before the fight")
        self.ui.buttons = [
            Button((96, 180, 64, 42), "-", "agents_minus"),
            Button((276, 180, 64, 42), "+", "agents_plus"),
            Button((96, 250, 244, 42), "Toggle AI mode", "mode"),
            Button((96, 320, 64, 42), "-", "gen_minus"),
            Button((276, 320, 64, 42), "+", "gen_plus"),
            Button((96, 430, 244, 44), "Back", "menu"),
        ]
        self.screen.blit(self.ui.font.render(f"Agents: {self.settings['agent_count']}", True, TEXT), (178, 190))
        self.screen.blit(self.ui.font.render(f"AI: {self.settings['ai_mode']}", True, TEXT), (380, 260))
        self.screen.blit(self.ui.font.render(f"Generations: {self.settings['generations']}", True, TEXT), (174, 330))
        self.ui.panel(self.screen, pygame.Rect(520, 155, 540, 390), "Teams")
        pygame.draw.circle(self.screen, CYAN, (610, 278), 42)
        pygame.draw.circle(self.screen, MAGENTA, (790, 278), 42)
        self.screen.blit(self.ui.font.render("Cyan", True, TEXT), (590, 340))
        self.screen.blit(self.ui.font.render("Magenta", True, TEXT), (758, 340))
        self.ui.draw_buttons(self.screen)

    def draw_arena_select(self):
        arena = self.arenas[self.arena_index]
        self.ui.title(self.screen, "Arena Select", arena.name)
        self.ui.buttons = [
            Button((72, 660, 170, 42), "Previous", "arena_prev"),
            Button((260, 660, 170, 42), "Next", "arena_next"),
            Button((990, 660, 170, 42), "Back", "menu"),
        ]
        arena.draw(self.screen)
        self.ui.draw_buttons(self.screen)

    def draw_simulation(self):
        self.ui.title(self.screen, "Neural Arena", self.arenas[self.arena_index].name)
        self.simulator.draw(self.screen, self.show_vision)
        self.draw_side_panel()
        if self.paused:
            label = self.ui.big.render("PAUSED", True, TEXT)
            self.screen.blit(label, label.get_rect(center=(466, 404)))

    def draw_side_panel(self):
        self.ui.panel(self.screen, pygame.Rect(PANEL_RECT), "Telemetry")
        x, y = PANEL_RECT[0] + 18, PANEL_RECT[1] + 58
        self.ui.stat_line(self.screen, x, y, "Mode", self.settings["ai_mode"])
        self.ui.stat_line(self.screen, x, y + 28, "Speed", f"x{self.settings['speed']}")
        self.ui.stat_line(self.screen, x, y + 56, "Time", f"{self.simulator.elapsed:0.1f}s")
        if self.state == "evolution":
            self.ui.stat_line(self.screen, x, y + 84, "Generation", f"{self.current_generation}/{self.settings['generations']}")
        offset = y + 130
        for team in self.teams:
            alive = len(team.alive_agents())
            damage = int(sum(a.stats["damage"] for a in team.agents))
            acc = sum(a.stats["shots_hit"] for a in team.agents) / max(1, sum(a.stats["shots"] for a in team.agents))
            self.screen.blit(self.ui.font.render(team.name, True, team.color), (x, offset))
            self.ui.stat_line(self.screen, x, offset + 32, "Alive", alive)
            self.ui.stat_line(self.screen, x, offset + 58, "Damage", damage)
            self.ui.stat_line(self.screen, x, offset + 84, "Accuracy", f"{acc * 100:0.0f}%")
            offset += 138
        self.statistics.draw_graph(self.screen, pygame.Rect(x, PANEL_RECT[1] + 454, 286, 150), self.ui.small)

    def draw_results(self):
        self.ui.title(self.screen, "Results", "Round and evolution statistics")
        self.ui.buttons = [
            Button((64, 650, 190, 44), "Start battle", "start"),
            Button((276, 650, 190, 44), "Run evolution", "evolution"),
            Button((1030, 650, 150, 44), "Menu", "menu"),
        ]
        self.ui.panel(self.screen, pygame.Rect(60, 130, 520, 460), "Last round")
        last = self.statistics.rounds[-1] if self.statistics.rounds else None
        if last:
            self.screen.blit(self.ui.font.render(f"Winner: {last['winner']}", True, TEXT), (92, 188))
            self.screen.blit(self.ui.font.render(f"Time: {last['time']:0.1f}s", True, TEXT), (92, 226))
            y = 290
            for name, data in last["teams"].items():
                color = CYAN if name == "Cyan" else MAGENTA
                self.screen.blit(self.ui.font.render(name, True, color), (92, y))
                self.ui.stat_line(self.screen, 92, y + 34, "Damage", int(data["damage"]))
                self.ui.stat_line(self.screen, 92, y + 60, "Survivors", data["alive"])
                self.ui.stat_line(self.screen, 92, y + 86, "Avg life", f"{data['avg_life']:0.1f}s")
                self.ui.stat_line(self.screen, 92, y + 112, "Accuracy", f"{data['accuracy'] * 100:0.0f}%")
                y += 152
        self.statistics.draw_graph(self.screen, pygame.Rect(650, 130, 500, 260), self.ui.font)
        self.ui.panel(self.screen, pygame.Rect(650, 420, 500, 170), "Best agent")
        best = self.statistics.best_agent
        if best:
            self.screen.blit(self.ui.font.render(f"Team: {best.team.name}", True, best.team.color), (684, 476))
            self.screen.blit(self.ui.font.render(f"Score: {best.score:0.1f}", True, TEXT), (684, 512))
            self.screen.blit(self.ui.font.render(f"Damage: {best.stats['damage']:0.1f}  Kills: {best.stats['kills']}", True, TEXT), (684, 548))
        self.ui.draw_buttons(self.screen)
