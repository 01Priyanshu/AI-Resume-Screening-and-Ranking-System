"""Synthetic candidate retrieval and ranking evaluation."""

import re

import numpy as np
from rank_bm25 import BM25Okapi
from sklearn.decomposition import TruncatedSVD
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.preprocessing import normalize

from talent_v2.skill_extractor import find_skills
from talent_v2.taxonomy import SKILL_ALIASES

METHODS = (
    "keyword",
    "tfidf",
    "bm25",
    "lsa",
    "evidence",
    "hybrid",
)


def tokenize(text: str) -> list[str]:
    """Tokenize text for lexical retrieval."""

    return re.findall(
        r"\b\w+\b",
        text.lower(),
    )


class RetrievalIndex:
    """Evaluate matching methods on synthetic profiles."""

    def __init__(
        self,
        candidate_ids: list[str],
        texts: list[str],
        mentioned_skills: list[list[str]],
        demonstrated_skills: list[list[str]],
    ):
        size = len(candidate_ids)

        if size < 2:
            raise ValueError(
                "At least two profiles are required."
            )

        if not (
            size
            == len(texts)
            == len(mentioned_skills)
            == len(demonstrated_skills)
        ):
            raise ValueError(
                "Profile feature lengths do not match."
            )

        if len(set(candidate_ids)) != size:
            raise ValueError(
                "Candidate identifiers must be unique."
            )

        self.candidate_ids = candidate_ids
        self.size = size

        self.skill_lookup = {
            skill: index
            for index, skill in enumerate(
                SKILL_ALIASES
            )
        }

        self.keyword_matrix = self._skill_matrix(
            mentioned_skills
        )

        self.evidence_matrix = self._skill_matrix(
            demonstrated_skills
        )

        self.vectorizer = TfidfVectorizer(
            ngram_range=(1, 2),
            sublinear_tf=True,
            dtype=np.float32,
        )

        self.tfidf_matrix = (
            self.vectorizer.fit_transform(texts)
        )

        tokenized = [
            tokenize(text)
            for text in texts
        ]

        self.bm25 = BM25Okapi(tokenized)

        components = min(
            64,
            self.tfidf_matrix.shape[1] - 1,
            self.size - 1,
        )

        if components < 1:
            raise ValueError(
                "Insufficient vocabulary for LSA."
            )

        self.svd = TruncatedSVD(
            n_components=components,
            random_state=42,
            n_iter=5,
        )

        semantic_matrix = self.svd.fit_transform(
            self.tfidf_matrix
        )

        self.semantic_matrix = normalize(
            semantic_matrix
        )

    def _skill_matrix(
        self,
        profiles: list[list[str]],
    ):
        matrix = np.zeros(
            (
                self.size,
                len(self.skill_lookup),
            ),
            dtype=np.uint8,
        )

        for row, skills in enumerate(profiles):
            for skill in skills:
                column = self.skill_lookup.get(
                    skill
                )

                if column is not None:
                    matrix[row, column] = 1

        return matrix

    def _skill_scores(
        self,
        query: str,
        matrix,
    ):
        required = find_skills(query)

        columns = [
            self.skill_lookup[skill]
            for skill in required
        ]

        if not columns:
            return np.zeros(
                self.size,
                dtype=np.float32,
            )

        return matrix[:, columns].mean(axis=1)

    def _tfidf_scores(self, query: str):
        vector = self.vectorizer.transform(
            [query]
        )

        return (
            self.tfidf_matrix @ vector.T
        ).toarray().ravel()

    def score(
        self,
        query: str,
        method: str,
    ):
        """Calculate relevance scores for a query."""

        if not query.strip():
            raise ValueError(
                "Query cannot be empty."
            )

        if method not in METHODS:
            raise ValueError(
                f"Unsupported retrieval method: {method}"
            )

        if method == "keyword":
            return self._skill_scores(
                query,
                self.keyword_matrix,
            )

        if method == "evidence":
            return self._skill_scores(
                query,
                self.evidence_matrix,
            )

        if method == "tfidf":
            return self._tfidf_scores(query)

        if method == "bm25":
            return self.bm25.get_scores(
                tokenize(query)
            )

        if method == "lsa":
            query_vector = (
                self.vectorizer.transform(
                    [query]
                )
            )

            embedding = normalize(
                self.svd.transform(
                    query_vector
                )
            )

            return (
                self.semantic_matrix
                @ embedding.T
            ).ravel()

        evidence = self._skill_scores(
            query,
            self.evidence_matrix,
        )

        lexical = self._tfidf_scores(query)

        # Fixed weights established before evaluation.
        return (
            0.8 * evidence
            + 0.2 * lexical
        )

    def rank(
        self,
        query: str,
        method: str = "hybrid",
        top_k: int = 10,
    ):
        """Return deterministic document retrieval results."""

        if top_k < 1:
            raise ValueError(
                "top_k must be positive."
            )

        scores = self.score(
            query,
            method,
        )

        indices = np.argsort(
            -scores,
            kind="stable",
        )[: min(top_k, self.size)]

        return [
            {
                "candidate_id": (
                    self.candidate_ids[index]
                ),
                "score": round(
                    float(scores[index]),
                    8,
                ),
            }
            for index in indices
        ]