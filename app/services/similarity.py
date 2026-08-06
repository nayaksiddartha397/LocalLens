import re

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from app.models import SimilarityMatch, SourceFile


def _normalize(content: str) -> str:
    content = re.sub(r"(?m)^\s*(#|//).*?$", " ", content)
    content = re.sub(r"(['\"]).*?\1", " STRING ", content)
    content = re.sub(r"\b\d+(?:\.\d+)?\b", " NUMBER ", content)
    return re.sub(r"\s+", " ", content).strip()


def find_similar_files(sources: list[SourceFile], threshold: float = 0.55) -> list[SimilarityMatch]:
    if len(sources) < 2:
        return []

    normalized = [_normalize(source.content) for source in sources]
    if not any(normalized):
        return []

    try:
        vectors = TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5), min_df=1).fit_transform(
            normalized
        )
    except ValueError:
        return []

    matrix = cosine_similarity(vectors)
    matches = []
    for left in range(len(sources)):
        for right in range(left + 1, len(sources)):
            score = float(matrix[left, right])
            if score >= threshold:
                matches.append(
                    SimilarityMatch(
                        file_a=sources[left].path,
                        file_b=sources[right].path,
                        score=round(score, 3),
                    )
                )
    return sorted(matches, key=lambda match: match.score, reverse=True)
