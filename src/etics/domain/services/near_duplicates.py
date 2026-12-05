"""Quasi-doublons de documents : Jaccard sur les n-grammes de mots, groupes connexes."""

from collections.abc import Mapping

from etics.domain.errors import InvalidValueError


def shingles(text: str, size: int) -> frozenset[str]:
    """Ensemble des suites de `size` mots consécutifs (casse ignorée)."""
    words = text.casefold().split()
    if not words:
        return frozenset()
    if len(words) < size:
        return frozenset({" ".join(words)})
    return frozenset(" ".join(words[i : i + size]) for i in range(len(words) - size + 1))


def jaccard(left: frozenset[str], right: frozenset[str]) -> float:
    if not left or not right:
        return 0.0
    return len(left & right) / len(left | right)


def group_near_duplicates(
    texts: Mapping[int, str], *, threshold: float, ngram: int
) -> list[tuple[int, ...]]:
    """Groupes (≥ 2 documents) liés par une similarité ≥ `threshold`, transitivement."""
    if not 0 < threshold <= 1 or ngram < 1:
        raise InvalidValueError(f"Paramètres de quasi-doublon invalides : {threshold}, {ngram}")
    sets = {doc_id: shingles(text, ngram) for doc_id, text in texts.items()}
    parent = {doc_id: doc_id for doc_id in sets}

    def find(node: int) -> int:
        while parent[node] != node:
            parent[node] = parent[parent[node]]
            node = parent[node]
        return node

    ids = sorted(sets)
    for index, left in enumerate(ids):
        for right in ids[index + 1 :]:
            if _may_reach(sets[left], sets[right], threshold) and (
                jaccard(sets[left], sets[right]) >= threshold
            ):
                parent[find(right)] = find(left)
    members: dict[int, list[int]] = {}
    for doc_id in ids:
        members.setdefault(find(doc_id), []).append(doc_id)
    return [tuple(group) for group in members.values() if len(group) > 1]


def _may_reach(left: frozenset[str], right: frozenset[str], threshold: float) -> bool:
    """Borne rapide : Jaccard ≤ petit/grand ensemble, inutile de calculer en dessous du seuil."""
    small, large = sorted((len(left), len(right)))
    return large > 0 and small / large >= threshold
