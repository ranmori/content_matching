"""
End-to-end runner: seeds the content bank and student responses into the
database, runs the content matcher, writes results to content_matches, and
prints a QA summary of what got flagged for human review.

Usage:
    DATABASE_URL=mysql+pymysql://user:pass@host:port/db python run_pipeline.py
    python run_pipeline.py                      # defaults to local SQLite
"""
import json
import os

from db.models import init_db, get_session, ContentItem, StudentResponse, ContentMatch
from matcher import ContentMatcher

DATA_DIR = os.path.join(os.path.dirname(__file__), "data")


def load_json(filename):
    with open(os.path.join(DATA_DIR, filename)) as f:
        return json.load(f)


def seed(session, content_items, student_responses):
    if session.query(ContentItem).count() == 0:
        session.bulk_insert_mappings(ContentItem, content_items)
    if session.query(StudentResponse).count() == 0:
        session.bulk_insert_mappings(
            StudentResponse,
            [
                {
                    "id": r["id"],
                    "student_ref": r["student_ref"],
                    "error_description": r["error_description"],
                }
                for r in student_responses
            ],
        )
    session.commit()


def run():
    init_db()
    session = get_session()

    content_items = load_json("content_bank.json")
    student_responses = load_json("student_responses.json")

    seed(session, content_items, student_responses)

    matcher = ContentMatcher(content_items)
    results = matcher.match_batch(student_responses)

    # Clear old match results so this script is safely re-runnable.
    session.query(ContentMatch).delete()
    session.bulk_insert_mappings(
        ContentMatch,
        [
            {
                "response_id": r.response_id,
                "matched_content_id": r.matched_content_id,
                "confidence_score": r.confidence_score,
                "flagged_for_review": r.flagged_for_review,
            }
            for r in results
            if r.matched_content_id is not None
        ],
    )
    session.commit()

    content_by_id = {c["id"]: c for c in content_items}
    responses_by_id = {r["id"]: r for r in student_responses}

    print(f"\n{'='*70}\nCONTENT MATCH RESULTS ({len(results)} responses)\n{'='*70}")
    flagged_count = 0
    for r in results:
        response = responses_by_id[r.response_id]
        status = "FLAGGED FOR REVIEW" if r.flagged_for_review else "auto-matched"
        if r.flagged_for_review:
            flagged_count += 1
        matched_title = content_by_id[r.matched_content_id]["title"] if r.matched_content_id else "—"
        print(f"\n[{response['student_ref']}] {status}  (confidence={r.confidence_score})")
        print(f"  error: {response['error_description'][:90]}...")
        print(f"  matched -> {matched_title}")

    print(f"\n{'='*70}")
    print(f"QA SUMMARY: {flagged_count}/{len(results)} matches flagged for human review "
          f"({flagged_count/len(results)*100:.0f}%)")
    print(f"{'='*70}\n")

    session.close()


if __name__ == "__main__":
    run()
