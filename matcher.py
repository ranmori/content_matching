"""
Content matching + QA scoring for K12 math remediation content.

Given a student's error description, find the closest-matching piece of
remediation content from the content bank using TF-IDF + cosine similarity,
and attach a confidence score. Low-confidence matches are flagged for human
review rather than silently served to a student — this is the "automate
quality assurance and content scoring" behavior.

Deliberately simple: TF-IDF is fast, has no model download, and is easy to
reason about and test. A production version could swap in sentence
embeddings without changing anything downstream of `match()`.
"""
from dataclasses import dataclass
from typing import List, Optional

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

# Below this similarity score, a match is flagged for human review instead
# of being trusted automatically. Tuned empirically against the sample
# dataset in data/: legitimate matches on this content bank score >=0.34,
# a genuinely vague/off-topic response scored 0.26. 0.30 separates them.
# This is a starting point, not a settled number — it should be re-tuned
# whenever the content bank grows, and a production version should track
# false-flag / missed-flag rates over time rather than trust a static cutoff.
CONFIDENCE_THRESHOLD = 0.30


@dataclass
class MatchResult:
    response_id: int
    matched_content_id: Optional[int]
    confidence_score: float
    flagged_for_review: bool


class ContentMatcher:
    def __init__(self, content_items: List[dict]):
        """
        content_items: list of dicts with at least 'id' and 'body' keys
        (title is folded in for extra signal since it's often more direct
        than the body text).
        """
        if not content_items:
            raise ValueError("content_items must be non-empty")

        self.content_items = content_items
        self._corpus = [f"{c['title']}. {c['body']}" for c in content_items]
        # Default token_pattern (\b\w\w+\b) silently drops single-character
        # tokens — which matters a lot here, since "x" and single-digit
        # numbers ("5", "x + 5 = 12") are exactly the tokens that
        # distinguish algebra content from everything else. Widened to
        # \b\w+\b to keep them.
        self._vectorizer = TfidfVectorizer(stop_words="english", token_pattern=r"(?u)\b\w+\b")
        self._content_matrix = self._vectorizer.fit_transform(self._corpus)

    def match(self, response_id: int, error_description: str) -> MatchResult:
        if not error_description or not error_description.strip():
            return MatchResult(
                response_id=response_id,
                matched_content_id=None,
                confidence_score=0.0,
                flagged_for_review=True,
            )

        query_vec = self._vectorizer.transform([error_description])
        similarities = cosine_similarity(query_vec, self._content_matrix)[0]

        best_idx = int(similarities.argmax())
        best_score = float(similarities[best_idx])
        best_content_id = self.content_items[best_idx]["id"]

        flagged = best_score < CONFIDENCE_THRESHOLD

        return MatchResult(
            response_id=response_id,
            matched_content_id=best_content_id,
            confidence_score=round(best_score, 4),
            flagged_for_review=flagged,
        )

    def match_batch(self, responses: List[dict]) -> List[MatchResult]:
        """responses: list of dicts with 'id' and 'error_description' keys."""
        if not responses:
            return []

        results: List[Optional[MatchResult]] = [None] * len(responses)
        valid_entries = []
        for idx, response in enumerate(responses):
            if not response.get("error_description", "").strip():
                results[idx] = MatchResult(
                    response_id=response["id"],
                    matched_content_id=None,
                    confidence_score=0.0,
                    flagged_for_review=True,
                )
            else:
                valid_entries.append((idx, response))

        if valid_entries:
            query_texts = [response["error_description"] for _, response in valid_entries]
            query_matrix = self._vectorizer.transform(query_texts)
            similarity_matrix = cosine_similarity(query_matrix, self._content_matrix)

            for (idx, response), similarities in zip(valid_entries, similarity_matrix):
                best_idx = int(similarities.argmax())
                best_score = float(similarities[best_idx])
                best_content_id = self.content_items[best_idx]["id"]
                results[idx] = MatchResult(
                    response_id=response["id"],
                    matched_content_id=best_content_id,
                    confidence_score=round(best_score, 4),
                    flagged_for_review=best_score < CONFIDENCE_THRESHOLD,
                )

        return [result for result in results if result is not None]
