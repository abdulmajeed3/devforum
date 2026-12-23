import pytest
from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APIClient

User = get_user_model()


@pytest.fixture
def api_client():
    return APIClient()


@pytest.fixture
def create_user(db):
    def make_user(**kwargs):
        defaults = {
            "email": "test@example.com",
            "username": "testuser",
            "password": "testpass123",
        }
        defaults.update(kwargs)
        return User.objects.create_user(**defaults)
    return make_user


@pytest.fixture
def auth_client(api_client, create_user):
    user = create_user()
    api_client.force_authenticate(user=user)
    return api_client, user


@pytest.mark.django_db
class TestRegistration:
    def test_register_success(self, api_client):
        url = reverse('register')
        data = {
            "email": "newuser@example.com",
            "username": "newuser",
            "password": "StrongPass123!",
            "password_confirm": "StrongPass123!",
        }
        response = api_client.post(url, data)
        assert response.status_code == status.HTTP_201_CREATED
        assert 'access' in response.data
        assert 'user' in response.data

    def test_register_duplicate_email(self, api_client, create_user):
        create_user(email="existing@example.com")
        url = reverse('register')
        data = {
            "email": "existing@example.com",
            "username": "different",
            "password": "StrongPass123!",
            "password_confirm": "StrongPass123!",
        }
        response = api_client.post(url, data)
        assert response.status_code == status.HTTP_400_BAD_REQUEST

    def test_register_password_mismatch(self, api_client):
        url = reverse('register')
        data = {
            "email": "user@example.com",
            "username": "user123",
            "password": "StrongPass123!",
            "password_confirm": "Different123!",
        }
        response = api_client.post(url, data)
        assert response.status_code == status.HTTP_400_BAD_REQUEST


@pytest.mark.django_db
class TestAuthentication:
    def test_login_success(self, api_client, create_user):
        create_user(email="login@example.com", password="testpass123")
        url = reverse('login')
        response = api_client.post(url, {"email": "login@example.com", "password": "testpass123"})
        assert response.status_code == status.HTTP_200_OK
        assert 'access' in response.data
        assert 'refresh' in response.data

    def test_login_wrong_password(self, api_client, create_user):
        create_user(email="login@example.com", password="testpass123")
        url = reverse('login')
        response = api_client.post(url, {"email": "login@example.com", "password": "wrongpassword"})
        assert response.status_code == status.HTTP_401_UNAUTHORIZED

    def test_current_user_requires_auth(self, api_client):
        url = reverse('current_user')
        response = api_client.get(url)
        assert response.status_code == status.HTTP_401_UNAUTHORIZED

    def test_current_user_returns_user(self, auth_client):
        client, user = auth_client
        url = reverse('current_user')
        response = client.get(url)
        assert response.status_code == status.HTTP_200_OK
        assert response.data['email'] == user.email

    def test_public_profile_not_expose_email(self, api_client, create_user):
        create_user(username="publicuser", email="publicuser@example.com")
        url = reverse('public_profile', kwargs={'username': 'publicuser'})
        response = api_client.get(url)
        assert response.status_code == status.HTTP_200_OK
        assert 'email' not in response.data


def _user(create_user, name, **kwargs):
    return create_user(email=f"{name}@example.com", username=name, **kwargs)


def _question(author, title="How do I structure a large Django project?"):
    from apps.questions.models import Question
    return Question.objects.create(
        author=author, title=title,
        body="Looking for advice on organising apps, settings and tests in a big codebase.",
    )


def _answer(question, author, accepted=False):
    from apps.questions.models import Answer
    return Answer.objects.create(
        question=question, author=author, is_accepted=accepted,
        body="Split it into small apps with clear boundaries and keep settings per environment.",
    )


def _upvote(voter, question=None, answer=None):
    from apps.votes.models import Vote
    return Vote.objects.create(author=voter, question=question, answer=answer, value=Vote.UPVOTE)


@pytest.mark.django_db
class TestUserList:
    def test_default_order_is_reputation_descending(self, api_client, create_user):
        asker = _user(create_user, "asker")
        expert = _user(create_user, "expert")
        voter = _user(create_user, "voter")
        question = _question(asker)
        answer = _answer(question, expert, accepted=True)
        _upvote(voter, answer=answer)
        _upvote(voter, question=question)

        response = api_client.get(reverse('user_list'))

        assert response.status_code == status.HTTP_200_OK
        rows = response.data['results']
        assert [u['username'] for u in rows] == ['expert', 'asker', 'voter']
        assert [u['reputation'] for u in rows] == [15, 2, 0]

    def test_annotated_reputation_matches_model_property(self, api_client, create_user):
        # Two voters on two questions and two answers: guards against join fan-out.
        author = _user(create_user, "author")
        other = _user(create_user, "other")
        voters = [_user(create_user, f"voter{i}") for i in range(2)]
        q1 = _question(author, "First question about Django signals")
        q2 = _question(author, "Second question about Django signals")
        a1 = _answer(_question(other, "Third question about Django ORM"), author, accepted=True)
        a2 = _answer(_question(other, "Fourth question about Django ORM"), author)
        for voter in voters:
            for target in (q1, q2):
                _upvote(voter, question=target)
            for target in (a1, a2):
                _upvote(voter, answer=target)

        response = api_client.get(reverse('user_list'), {'search': 'author'})

        row = response.data['results'][0]
        author.refresh_from_db()
        assert row['reputation'] == author.reputation == 10 + 4 * 5 + 4 * 2
        assert row['question_count'] == 2
        assert row['answer_count'] == 2

    def test_ordering_by_newest_and_username(self, api_client, create_user):
        from datetime import timedelta

        from django.utils import timezone
        now = timezone.now()
        _user(create_user, "zed", date_joined=now - timedelta(days=2))
        _user(create_user, "amy", date_joined=now)

        newest = api_client.get(reverse('user_list'), {'ordering': '-date_joined'})
        by_name = api_client.get(reverse('user_list'), {'ordering': 'username'})

        assert [u['username'] for u in newest.data['results']] == ['amy', 'zed']
        assert [u['username'] for u in by_name.data['results']] == ['amy', 'zed']

    def test_search_and_inactive_users_hidden(self, api_client, create_user):
        _user(create_user, "alice", display_name="Alice Chen")
        _user(create_user, "bob")
        _user(create_user, "alicia", is_active=False)

        response = api_client.get(reverse('user_list'), {'search': 'ali'})

        assert [u['username'] for u in response.data['results']] == ['alice']

    def test_list_does_not_expose_email(self, api_client, create_user):
        _user(create_user, "private")
        response = api_client.get(reverse('user_list'))
        assert 'email' not in response.data['results'][0]
