import math
import random

import pygame


def clamp(value, low, high):
    return max(low, min(high, value))


def angle_wrap(angle):
    while angle > math.pi:
        angle -= math.tau
    while angle < -math.pi:
        angle += math.tau
    return angle


def vec_from_angle(angle):
    return pygame.Vector2(math.cos(angle), math.sin(angle))


def rand_vec(length=1.0):
    a = random.random() * math.tau
    return pygame.Vector2(math.cos(a), math.sin(a)) * length


def circle_rect_overlap(pos, radius, rect):
    closest_x = clamp(pos.x, rect.left, rect.right)
    closest_y = clamp(pos.y, rect.top, rect.bottom)
    return pygame.Vector2(closest_x, closest_y).distance_squared_to(pos) <= radius * radius


def line_intersects_rect(a, b, rect):
    if rect.collidepoint(a) or rect.collidepoint(b):
        return True
    lines = [
        (rect.topleft, rect.topright),
        (rect.topright, rect.bottomright),
        (rect.bottomright, rect.bottomleft),
        (rect.bottomleft, rect.topleft),
    ]
    return any(line_intersection(a, b, p, q) for p, q in lines)


def line_intersection(a, b, c, d):
    ax, ay = a
    bx, by = b
    cx, cy = c
    dx, dy = d
    denom = (ax - bx) * (cy - dy) - (ay - by) * (cx - dx)
    if abs(denom) < 0.00001:
        return False
    t = ((ax - cx) * (cy - dy) - (ay - cy) * (cx - dx)) / denom
    u = -((ax - bx) * (ay - cy) - (ay - by) * (ax - cx)) / denom
    return 0 <= t <= 1 and 0 <= u <= 1
