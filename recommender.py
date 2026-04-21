from collections import Counter
from data import Film, FILMS


def recommend(ratings: dict[int, int], n: int = 10) -> list[tuple[Film, float]]:
    liked_ids = {fid for fid, score in ratings.items() if score == 1}
    seen_ids = set(ratings.keys())

    if not liked_ids:
        return []

    liked_genres = Counter(
        f.genre for f in FILMS if f.id in liked_ids
    )
    liked_directors = Counter(
        f.director for f in FILMS if f.id in liked_ids
    )

    total_liked = len(liked_ids)

    scores: list[tuple[Film, float]] = []
    for film in FILMS:
        if film.id in seen_ids:
            continue
        genre_score = liked_genres.get(film.genre, 0) / total_liked
        director_score = liked_directors.get(film.director, 0) / total_liked * 0.5
        score = genre_score + director_score
        if score > 0:
            scores.append((film, round(score, 3)))

    scores.sort(key=lambda x: x[1], reverse=True)
    return scores[:n]
