import math
import random

from .utils import angle_wrap, clamp


class Brain:
    mode = "rule"

    def decide(self, inputs):
        raise NotImplementedError

    def clone(self):
        return self.__class__()

    def mutate(self, rate=0.1, strength=0.25):
        return self

    def to_dict(self):
        return {"mode": self.mode}

    @classmethod
    def from_dict(cls, data):
        if data.get("mode") == "neural":
            return NeuralBrain(data.get("weights"), data.get("biases"))
        return RuleBasedBrain()


class RuleBasedBrain(Brain):
    mode = "rule"

    def decide(self, inputs):
        dist = inputs["enemy_dist"]
        angle = inputs["enemy_angle"]
        health = inputs["health"]
        energy = inputs["energy"]
        projectile = inputs["projectile_danger"]
        turn = clamp(angle * 1.8, -1, 1)
        forward = 1.0 if dist > 82 else 0.2
        retreat = 1.0 if health < 0.32 or projectile > 0.45 else 0.0
        attack = 1.0 if dist < 210 and abs(angle) < 0.55 and energy > 0.12 else 0.0
        strafe = -1.0 if projectile > 0.2 else 0.0
        return {
            "forward": forward,
            "turn": turn,
            "attack": attack,
            "retreat": retreat,
            "strafe": strafe,
        }


class NeuralBrain(Brain):
    mode = "neural"

    def __init__(self, weights=None, biases=None):
        self.inputs = 5
        self.outputs = 5
        self.weights = weights or [
            [random.uniform(-1.2, 1.2) for _ in range(self.inputs)]
            for _ in range(self.outputs)
        ]
        self.biases = biases or [random.uniform(-0.4, 0.4) for _ in range(self.outputs)]

    def decide(self, inputs):
        values = [
            inputs["enemy_dist"],
            inputs["enemy_angle"] / math.pi,
            inputs["health"],
            inputs["energy"],
            inputs["projectile_danger"],
        ]
        raw = []
        for row, bias in zip(self.weights, self.biases):
            raw.append(math.tanh(sum(w * v for w, v in zip(row, values)) + bias))
        return {
            "forward": (raw[0] + 1) * 0.5,
            "turn": raw[1],
            "attack": (raw[2] + 1) * 0.5,
            "retreat": (raw[3] + 1) * 0.5,
            "strafe": raw[4],
        }

    def clone(self):
        return NeuralBrain([row[:] for row in self.weights], self.biases[:])

    def mutate(self, rate=0.12, strength=0.28):
        for y, row in enumerate(self.weights):
            for x, value in enumerate(row):
                if random.random() < rate:
                    self.weights[y][x] = clamp(value + random.gauss(0, strength), -3, 3)
        for i, value in enumerate(self.biases):
            if random.random() < rate:
                self.biases[i] = clamp(value + random.gauss(0, strength), -2, 2)
        return self

    def crossover(self, other):
        child = self.clone()
        for y in range(self.outputs):
            for x in range(self.inputs):
                if random.random() < 0.5:
                    child.weights[y][x] = other.weights[y][x]
            if random.random() < 0.5:
                child.biases[y] = other.biases[y]
        return child

    def to_dict(self):
        return {"mode": self.mode, "weights": self.weights, "biases": self.biases}
