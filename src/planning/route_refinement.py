"""Bounded daily route search over the stops selected by the planner."""
from itertools import permutations


def neighbours(route):
    """Relocate a stop, swap two stops or reverse a segment."""
    for gap in range(1, len(route)):
        for i in range(len(route) - gap):
            j = i + gap
            block = route[i:j + 1]
            variants = (
                block[::-1],
                block[1:] + block[:1],
                block[-1:] + block[:-1],
                block[-1:] + block[1:-1] + block[:1],
            )
            for replacement in variants:
                yield route[:i] + replacement + route[j + 1:]


def refine_day(route, day_index, evaluate, limit=750):
    """Prefer less travel, then less waiting, then shorter distance.

    Re-evaluate the entire directed route, including the start and time
    windows. For up to six stops the default budget covers every order.
    For longer days explore several promising alternatives, including
    intermediate detours, but only return improvements over the original.
    """
    original = tuple(route)
    if len(original) < 2 or limit <= 0:
        return original

    def cost(order):
        metrics = evaluate(order, day_index)
        if metrics is None:
            return None
        _, travel, distance, waiting, _ = metrics
        return round(travel, 7), round(waiting, 7), round(distance, 7)

    baseline = cost(original)
    if baseline is None:
        return original
    best, best_cost = original, baseline
    seen = {original}
    frontier = [original]
    small = len(original) <= 6
    while frontier:
        choices = []
        for seed in frontier:
            orders = permutations(seed) if small else neighbours(seed)
            for order in orders:
                if order in seen:
                    continue
                seen.add(order)
                score = cost(order)
                if score is not None:
                    if score < best_cost and all(x <= y for x, y in zip(score, baseline)):
                        best, best_cost = order, score
                    if not small:
                        choices.append((score, order))
                if len(seen) - 1 >= limit:
                    return best
        frontier = [order for _, order in sorted(choices)[:5]]
    return best
