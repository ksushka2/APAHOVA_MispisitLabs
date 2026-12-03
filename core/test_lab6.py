from smtplib import SMTPException
from unittest.mock import patch

from django.core import mail
from django.contrib.auth import get_user_model
from django.db import connection
from django.db.migrations.executor import MigrationExecutor
from django.test import TestCase, TransactionTestCase, override_settings

from .forms import StudentRequestForm
from .models import Course, Notification, StudentRequest
from .notifications import send_next_notification


@override_settings(EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend")
class RequestCommentTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user("comment-parent", password="test-password-only")
        self.client.force_login(self.user)
        self.course, _ = Course.objects.get_or_create(
            name="Scratch", defaults={"min_age": 7, "max_age": 9},
        )
        self.data = {
            "child_full_name": "Иванов Артём", "child_age": "8",
            "parent_full_name": "Иванова Мария", "parent_phone": "+79001234567",
            "parent_email": "parent@example.test", "course": str(self.course.pk),
        }

    def test_omitted_and_blank_comment_have_default(self):
        for comment in (None, "", "   "):
            with self.subTest(comment=comment):
                data = dict(self.data)
                if comment is not None:
                    data["comment"] = comment
                form = StudentRequestForm(data)
                self.assertTrue(form.is_valid(), form.errors)
                self.assertEqual(form.cleaned_data["comment"], "Не указан")

    def test_comment_limit(self):
        form = StudentRequestForm({**self.data, "comment": "А" * 500})
        self.assertTrue(form.is_valid(), form.errors)
        form = StudentRequestForm({**self.data, "comment": "А" * 501})
        self.assertFalse(form.is_valid())
        self.assertIn("comment", form.errors)

    def test_comment_saved_and_shown_with_html_escaped(self):
        text = '<script>alert("test")</script>'
        response = self.client.post("/requests/new/", {**self.data, "comment": text})
        self.assertEqual(response.status_code, 302)
        record = StudentRequest.objects.get()
        self.assertEqual(record.comment, text)
        self.assertEqual(Notification.objects.filter(request=record).count(), 1)
        for url in ("/requests/", response.url):
            response = self.client.get(url)
            self.assertContains(response, "Комментарий")
            self.assertContains(response, "&lt;script&gt;")
            self.assertNotContains(response, text)

    def test_invalid_age_creates_neither_request_nor_event(self):
        response = self.client.post("/requests/new/", {**self.data, "child_age": "12"}, follow=True)
        self.assertEqual(response.status_code, 422)
        self.assertFalse(StudentRequest.objects.exists())
        self.assertFalse(Notification.objects.exists())

    def test_invalid_form_creates_neither_request_nor_event(self):
        response = self.client.post("/requests/new/", {**self.data, "parent_email": "wrong"})
        self.assertEqual(response.status_code, 400)
        self.assertFalse(StudentRequest.objects.exists())
        self.assertFalse(Notification.objects.exists())

    def test_foreign_account_refusal_and_missing_record(self):
        self.client.post("/requests/new/", self.data)
        record = StudentRequest.objects.get()
        other = get_user_model().objects.create_user("other-comment-parent")
        self.client.force_login(other)
        response = self.client.get(f"/requests/{record.pk}/", follow=True)
        self.assertEqual(response.status_code, 403)
        response = self.client.get("/requests/999999/", follow=True)
        self.assertEqual(response.status_code, 404)

    def test_worker_sends_new_event_only_once(self):
        self.client.post("/requests/new/", {**self.data, "comment": "После 17:00"})
        item = Notification.objects.get()
        self.assertEqual(send_next_notification(), item.pk)
        item.refresh_from_db()
        self.assertEqual(item.status, Notification.Status.SENT)
        self.assertEqual(len(mail.outbox), 1)
        self.assertIsNone(send_next_notification())
        self.assertEqual(len(mail.outbox), 1)

    def test_smtp_error_keeps_event_pending(self):
        self.client.post("/requests/new/", self.data)
        with patch("core.notifications.EmailMessage.send", side_effect=SMTPException("unavailable")):
            with self.assertRaises(SMTPException):
                send_next_notification()
        self.assertEqual(Notification.objects.get().status, Notification.Status.NEW)


class CommentMigrationTests(TransactionTestCase):
    def test_upgrade_keeps_old_request_and_event_and_sets_default(self):
        executor = MigrationExecutor(connection)
        baseline = [("core", "0001_lab5_baseline")]
        release = [("core", "0002_studentrequest_comment")]
        executor.migrate(baseline)
        apps = executor.loader.project_state(baseline).apps
        course, _ = apps.get_model("core", "Course").objects.get_or_create(
            name="Scratch для начинающих", defaults={"min_age": 7, "max_age": 9},
        )
        request = apps.get_model("core", "StudentRequest").objects.create(
            public_number="REQ-MIGRATION", child_full_name="Старая заявка", child_age=8,
            parent_full_name="Родитель", parent_phone="+79001234567", parent_email="old@example.test", course_id=course.pk,
        )
        event = apps.get_model("core", "Notification").objects.create(
            request_id=request.pk, event_type="request_created", message="До обновления", status="sent",
        )
        try:
            executor = MigrationExecutor(connection)
            executor.migrate(release)
            apps = executor.loader.project_state(release).apps
            restored = apps.get_model("core", "StudentRequest").objects.get(pk=request.pk)
            self.assertEqual(restored.public_number, "REQ-MIGRATION")
            self.assertEqual(restored.comment, "Не указан")
            restored_event = apps.get_model("core", "Notification").objects.get(pk=event.pk)
            self.assertEqual(restored_event.request_id, request.pk)
            self.assertEqual(restored_event.status, "sent")
        finally:
            executor = MigrationExecutor(connection)
            executor.migrate(executor.loader.graph.leaf_nodes())
