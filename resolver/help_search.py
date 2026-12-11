"""TF-IDF search over the 25 help-center articles (one index per language)."""

from functools import lru_cache

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from resolver.db import read_only_connection


@lru_cache(maxsize=2)
def build_index(language: str) -> tuple:
    """Load the articles of one language and fit a TF-IDF model on title + body."""
    cursor = read_only_connection().cursor()
    articles = cursor.execute(
        "SELECT article_id, title, body FROM help_center WHERE language = ? ORDER BY article_id", [language]
    ).fetchall()
    # Character n-grams cope with typos and German compound words ("Einspeisevergütung").
    vectorizer = TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5), lowercase=True)
    matrix = vectorizer.fit_transform([f"{title} {title} {body}" for _, title, body in articles])
    return articles, vectorizer, matrix


def search_articles(query: str, k: int, language: str) -> list[dict]:
    """Return the k best matching articles with their similarity score."""
    articles, vectorizer, matrix = build_index(language)
    scores = cosine_similarity(vectorizer.transform([query]), matrix)[0]
    best = scores.argsort()[::-1][:k]
    return [{"article_id": articles[i][0], "title": articles[i][1], "body": articles[i][2],
             "score": round(float(scores[i]), 3)} for i in best]
