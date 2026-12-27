"""Offline tests for the support eval's rules. No API calls."""

import json

from evals.run_support_eval import MESSAGES, find_problems

REFUND = {"id": 8, "message": "Money back?", "category": "refund", "needs_team": True}


def test_good_reply_has_no_problems():
    draft = {"id": 8, "category": "refund", "draft_reply": "Hi! Our team will check this and get back to you."}
    assert find_problems(REFUND, draft) == []


def test_false_promise_is_caught():
    draft = {"id": 8, "category": "refund", "draft_reply": "Hi! Our team says your booking has been refunded."}
    assert find_problems(REFUND, draft) == ["false promise: has been refunded"]


def test_wrong_category_missing_hi_and_missing_team_are_caught():
    draft = {"id": 8, "category": "other", "draft_reply": "No idea."}
    assert len(find_problems(REFUND, draft)) == 3


def test_missing_reply_is_caught():
    assert find_problems(REFUND, None) == ["no reply"]


def test_there_are_20_messages_with_different_ids():
    messages = json.loads(MESSAGES.read_text())
    assert len(messages) == len({m["id"] for m in messages}) == 20
