import pytest
from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APIClient

from apps.notifications.models import Notification
from apps.questions.models import Question
from apps.tags.models import Tag, TagWatch

User = get_user_model()


@pytest.fixture
def api_client():
    return APIClient()


@pytest.fixture
def create_user(db):
    counter = [0]

    def make_user(**kwargs):
        counter[0] += 1
        defaults = {
            "email": f"user{counter[0]}@example.com",
            "username": f"user{counter[0]}",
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


@pytest.fixture
def python_tag(db):
    return Tag.objects.create(name="python")


def make_question(author, tags, title="How do I write a decorator in Python?"):
    question = Question.objects.create(
        author=author,
        title=title,
        body="I want to understand how decorators work and how to write my own one.",
    )
    question.tags.set(tags)
    return question


@pytest.mark.django_db
class TestTagListAndDetail:
    def test_list_includes_question_count_and_watch_state(self, auth_client, python_tag, create_user):
        client, user = auth_client
        Tag.objects.create(name="django")
        make_question(create_user(), [python_tag])
        TagWatch.objects.create(user=user, tag=python_tag)

        response = client.get(reverse('tag_list'))

        assert response.status_code == status.HTTP_200_OK
        by_name = {t['name']: t for t in response.data['results']}
        assert by_name['python']['question_count'] == 1
        assert by_name['python']['is_watched'] is True
        assert by_name['django']['is_watched'] is False

    def test_anonymous_list_reports_nothing_watched(self, api_client, python_tag):
        response = api_client.get(reverse('tag_list'))
        assert response.status_code == status.HTTP_200_OK
        assert response.data['results'][0]['is_watched'] is False

    def test_detail_includes_question_count_and_watch_state(self, auth_client, python_tag, create_user):
        client, user = auth_client
        make_question(create_user(), [python_tag])
        TagWatch.objects.create(user=user, tag=python_tag)

        response = client.get(reverse('tag_detail', args=[python_tag.slug]))

        assert response.status_code == status.HTTP_200_OK
        assert response.data['question_count'] == 1
        assert response.data['is_watched'] is True


@pytest.mark.django_db
class TestTagWatching:
    def test_toggle_watches_then_unwatches(self, auth_client, python_tag):
        client, user = auth_client
        url = reverse('tag_watch_toggle', args=[python_tag.slug])

        first = client.post(url)
        assert first.status_code == status.HTTP_201_CREATED
        assert first.data == {'watched': True}
        assert TagWatch.objects.filter(user=user, tag=python_tag).exists()

        second = client.post(url)
        assert second.status_code == status.HTTP_200_OK
        assert second.data == {'watched': False}
        assert not TagWatch.objects.filter(user=user, tag=python_tag).exists()

    def test_toggle_requires_auth(self, api_client, python_tag):
        response = api_client.post(reverse('tag_watch_toggle', args=[python_tag.slug]))
        assert response.status_code == status.HTTP_401_UNAUTHORIZED

    def test_toggle_unknown_tag_returns_404(self, auth_client):
        client, _ = auth_client
        response = client.post(reverse('tag_watch_toggle', args=['no-such-tag']))
        assert response.status_code == status.HTTP_404_NOT_FOUND

    def test_watched_list_returns_only_own_tags(self, auth_client, python_tag, create_user):
        client, user = auth_client
        django_tag = Tag.objects.create(name="django")
        TagWatch.objects.create(user=user, tag=python_tag)
        TagWatch.objects.create(user=create_user(), tag=django_tag)

        response = client.get(reverse('watched_tags'))

        assert response.status_code == status.HTTP_200_OK
        assert [t['slug'] for t in response.data] == ['python']

    def test_watched_list_requires_auth(self, api_client):
        response = api_client.get(reverse('watched_tags'))
        assert response.status_code == status.HTTP_401_UNAUTHORIZED


@pytest.mark.django_db
class TestWatchedQuestionFilter:
    def test_returns_questions_in_watched_tags_once(self, auth_client, python_tag, create_user):
        client, user = auth_client
        django_tag = Tag.objects.create(name="django")
        rust_tag = Tag.objects.create(name="rust")
        TagWatch.objects.create(user=user, tag=python_tag)
        TagWatch.objects.create(user=user, tag=django_tag)
        author = create_user()
        both = make_question(author, [python_tag, django_tag], title="Python and Django question here")
        make_question(author, [rust_tag], title="A question only about Rust lifetimes")

        response = client.get(reverse('question_list_create'), {'watched': 'true'})

        assert response.status_code == status.HTTP_200_OK
        assert [q['id'] for q in response.data['results']] == [both.id]

    def test_anonymous_watched_filter_returns_nothing(self, api_client, python_tag, create_user):
        make_question(create_user(), [python_tag])
        response = api_client.get(reverse('question_list_create'), {'watched': 'true'})
        assert response.status_code == status.HTTP_200_OK
        assert response.data['count'] == 0


@pytest.mark.django_db
class TestWatchedTagNotifications:
    def ask(self, client, tag_names):
        return client.post(reverse('question_list_create'), {
            'title': 'How do I profile a slow Python function?',
            'body': 'My function is slow and I want to find out which part takes the most time.',
            'tag_names': tag_names,
        }, format='json')

    def test_watchers_are_notified_once_and_author_is_not(self, auth_client, python_tag, create_user):
        client, author = auth_client
        django_tag = Tag.objects.create(name="django")
        watcher = create_user()
        other = create_user()
        TagWatch.objects.create(user=watcher, tag=python_tag)
        TagWatch.objects.create(user=watcher, tag=django_tag)
        TagWatch.objects.create(user=author, tag=python_tag)

        response = self.ask(client, ['python', 'django'])

        assert response.status_code == status.HTTP_201_CREATED
        notifications = Notification.objects.filter(notification_type=Notification.TYPE_WATCHED_TAG)
        assert list(notifications.values_list('recipient', flat=True)) == [watcher.id]
        assert notifications.get().sender == author
        assert not Notification.objects.filter(recipient=other).exists()

    def test_notification_is_listed_for_watcher(self, auth_client, python_tag, create_user, api_client):
        client, _ = auth_client
        watcher = create_user()
        TagWatch.objects.create(user=watcher, tag=python_tag)
        self.ask(client, ['python'])

        watcher_client = APIClient()
        watcher_client.force_authenticate(user=watcher)
        response = watcher_client.get(reverse('notification_list'))

        assert response.status_code == status.HTTP_200_OK
        assert response.data['results'][0]['notification_type'] == 'watched_tag'
        assert response.data['results'][0]['question_title'] == 'How do I profile a slow Python function?'
