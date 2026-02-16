# utils.py
import math

def find_target_by_id(targets, target_id):
    """Найти цель по ID"""
    for t in targets:
        if t.id == target_id:
            return t
    return None