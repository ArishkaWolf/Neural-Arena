import json
import os
from datetime import datetime

from .constants import SAVE_DIR


class SaveManager:
    def __init__(self, folder=SAVE_DIR):
        self.folder = folder
        os.makedirs(self.folder, exist_ok=True)

    def save_settings(self, settings):
        self._write("settings.json", settings)

    def load_settings(self, default):
        path = os.path.join(self.folder, "settings.json")
        if not os.path.exists(path):
            return dict(default)
        with open(path, "r", encoding="utf-8") as file:
            loaded = json.load(file)
        merged = dict(default)
        merged.update(loaded)
        return merged

    def save_statistics(self, statistics):
        self._write("statistics.json", statistics.to_dict())

    def save_best_agents(self, teams):
        data = {
            "saved_at": datetime.now().isoformat(timespec="seconds"),
            "teams": {},
        }
        for team in teams:
            best = max(team.agents, key=lambda a: a.score, default=None)
            if best:
                data["teams"][team.name] = {
                    "score": best.score,
                    "genes": best.genes,
                    "brain": best.brain.to_dict(),
                }
        self._write("best_agents.json", data)

    def _write(self, filename, data):
        path = os.path.join(self.folder, filename)
        with open(path, "w", encoding="utf-8") as file:
            json.dump(data, file, indent=2)
