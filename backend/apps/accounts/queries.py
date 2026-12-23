"""Query helpers that compute user statistics in SQL so lists can sort by them."""

from typing import Any

from django.db.models import Count, F, IntegerField, OuterRef, QuerySet, Subquery, Value
from django.db.models.functions import Coalesce

from apps.questions.models import Answer, Question
from apps.votes.models import Vote

# Points per event; must stay in step with User.reputation.
ACCEPTED_ANSWER_POINTS = 10
ANSWER_UPVOTE_POINTS = 5
QUESTION_UPVOTE_POINTS = 2


def _count(queryset: QuerySet, user_field: str):
    """A correlated COUNT(*) subquery of `queryset` rows belonging to the outer user.

    Separate subqueries (rather than joins) keep each count independent: joining
    questions, answers and votes at once would multiply the row counts.
    """
    subquery = (
        queryset.filter(**{user_field: OuterRef('pk')})
        .order_by()
        .values(user_field)
        .annotate(n=Count('pk'))
        .values('n')
    )
    return Coalesce(Subquery(subquery, output_field=IntegerField()), Value(0))


def with_stats(queryset: QuerySet) -> Any:
    """Annotate users with reputation_score, num_questions and num_answers."""
    return queryset.annotate(
        num_questions=_count(Question.objects.all(), 'author'),
        num_answers=_count(Answer.objects.all(), 'author'),
        num_accepted=_count(Answer.objects.filter(is_accepted=True), 'author'),
        answer_upvotes=_count(Vote.objects.filter(value=Vote.UPVOTE), 'answer__author'),
        question_upvotes=_count(Vote.objects.filter(value=Vote.UPVOTE), 'question__author'),
    ).annotate(
        reputation_score=(
            F('num_accepted') * ACCEPTED_ANSWER_POINTS
            + F('answer_upvotes') * ANSWER_UPVOTE_POINTS
            + F('question_upvotes') * QUESTION_UPVOTE_POINTS
        ),
    )
