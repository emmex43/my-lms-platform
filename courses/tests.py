from unittest.mock import Mock, patch

from django.test import TestCase
from django.test import override_settings
from django.core.exceptions import ImproperlyConfigured
from django.contrib.auth.models import User
from django.urls import reverse
from django.contrib.sites.models import Site
from allauth.socialaccount.models import SocialApp
from .models import Course, Lesson
from .ai_utils import generate_lesson_from_pdf


class CoursePageTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="learner", password="test-password")

    def test_dashboard_shows_enrolled_and_teaching_courses(self):
        course = Course.objects.create(
            instructor=self.user,
            title="Learning by doing",
            description="A practical course.",
        )
        course.students.add(self.user)
        self.client.force_login(self.user)

        response = self.client.get(reverse("dashboard"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Courses you’re taking")
        self.assertContains(response, "Courses you’re teaching")
        self.assertContains(response, course.title)

    def test_auth_pages_render_without_google_oauth_configuration(self):
        self.assertFalse(SocialApp.objects.exists())

        for path in ("/courses/signup/", "/accounts/login/", "/accounts/signup/"):
            with self.subTest(path=path):
                self.assertEqual(self.client.get(path).status_code, 200)

    def test_google_buttons_appear_when_provider_is_configured(self):
        app = SocialApp.objects.create(
            provider="google",
            name="Google",
            client_id="test-client-id",
            secret="test-client-secret",
        )
        app.sites.add(Site.objects.get(id=1))

        self.assertContains(self.client.get("/accounts/login/"), "Continue with Google")
        self.assertContains(self.client.get("/accounts/signup/"), "Sign up with Google")

    def test_enrollment_requires_post_and_adds_student(self):
        instructor = User.objects.create_user(username="instructor")
        course = Course.objects.create(
            instructor=instructor,
            title="Course to join",
            description="Course description.",
        )
        self.client.force_login(self.user)

        get_response = self.client.get(reverse("enroll_course", args=[course.id]))
        self.assertEqual(get_response.status_code, 405)
        self.assertFalse(course.students.filter(pk=self.user.pk).exists())

        post_response = self.client.post(reverse("enroll_course", args=[course.id]))
        self.assertRedirects(post_response, reverse("dashboard"))
        self.assertTrue(course.students.filter(pk=self.user.pk).exists())

    def test_lesson_requires_enrollment_and_must_belong_to_course(self):
        instructor = User.objects.create_user(username="course-instructor")
        course = Course.objects.create(
            instructor=instructor,
            title="First course",
            description="Course description.",
        )
        other_course = Course.objects.create(
            instructor=instructor,
            title="Another course",
            description="Another description.",
        )
        lesson = Lesson.objects.create(
            course=course,
            title="First lesson",
            video_url="https://youtu.be/0k3SE16_bnU",
        )
        other_lesson = Lesson.objects.create(course=other_course, title="Other lesson")
        self.client.force_login(self.user)

        lesson_url = reverse("lesson_detail", args=[course.id, lesson.id])
        self.assertEqual(self.client.get(lesson_url).status_code, 403)

        course.students.add(self.user)
        response = self.client.get(lesson_url)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'referrerpolicy="strict-origin-when-cross-origin"')
        self.assertContains(response, "https://www.youtube.com/embed/0k3SE16_bnU?playsinline=1")
        self.assertContains(response, 'width="560" height="315"')

        mismatched_url = reverse("lesson_detail", args=[course.id, other_lesson.id])
        self.assertEqual(self.client.get(mismatched_url).status_code, 404)

    def test_youtube_links_are_parsed_and_invalid_links_are_rejected(self):
        instructor = User.objects.create_user(username="video-instructor")
        course = Course.objects.create(
            instructor=instructor,
            title="Video course",
            description="Course description.",
        )
        cases = (
            ("https://www.youtube.com/watch?v=0k3SE16_bnU&feature=share", "0k3SE16_bnU"),
            ("https://youtu.be/UGVEtzgR0lw?si=share", "UGVEtzgR0lw"),
            ("https://youtu.be/UGVhttps://youtu.be/UGVEtzgR0lw?si=share", "UGVEtzgR0lw"),
            ("https://example.com/watch?v=0k3SE16_bnU", None),
        )

        for video_url, expected_id in cases:
            with self.subTest(video_url=video_url):
                lesson = Lesson(course=course, title="Video lesson", video_url=video_url)
                self.assertEqual(lesson.get_video_id(), expected_id)


class LessonGenerationTests(TestCase):
    @override_settings(GEMINI_API_KEY="test-api-key")
    @patch("courses.ai_utils.genai.Client")
    def test_pdf_generation_uses_configured_key_and_flash_model(self, mock_client):
        uploaded_file = object()
        client = mock_client.return_value
        client.files.upload.return_value = uploaded_file
        client.models.generate_content.return_value = Mock(
            text="<h2>Generated lesson</h2>"
        )

        result = generate_lesson_from_pdf("sample.pdf")

        mock_client.assert_called_once_with(api_key="test-api-key")
        client.files.upload.assert_called_once_with(file="sample.pdf")
        call = client.models.generate_content.call_args
        self.assertEqual(call.kwargs["model"], "gemini-2.5-flash")
        self.assertIs(call.kwargs["contents"][0], uploaded_file)
        prompt = call.kwargs["contents"][1]
        self.assertIn("Do not use dollar signs as math delimiters", prompt)
        self.assertEqual(result, "<h2>Generated lesson</h2>")

    @override_settings(GEMINI_API_KEY=None)
    @patch("courses.ai_utils.genai.Client")
    def test_pdf_generation_fails_clearly_without_api_key(self, mock_client):
        with self.assertRaisesMessage(ImproperlyConfigured, "Set GEMINI_API_KEY"):
            generate_lesson_from_pdf("sample.pdf")

        mock_client.assert_not_called()
