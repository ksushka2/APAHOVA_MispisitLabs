from smtplib import SMTPException
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core import mail
from django.test import Client, TestCase, override_settings
from django.urls import reverse

from .course_catalog import ensure_course_catalog
from .models import Course, Notification, StudentRequest
from .notifications import send_next_notification


@override_settings(PASSWORD_HASHERS=["django.contrib.auth.hashers.MD5PasswordHasher"])
class RoleWorkflowTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        ensure_course_catalog()
        User = get_user_model()
        cls.parent = User.objects.create_user('parent-a', email='a@example.test', password='School-test-2026!')
        cls.other = User.objects.create_user('parent-b', email='b@example.test', password='School-test-2026!')
        cls.staff = User.objects.create_user('school-admin', is_staff=True, password='School-test-2026!')
        cls.course = Course.objects.get(name='Scratch')

    def setUp(self):
        self.client.force_login(self.parent)

    def data(self, **changes):
        return dict(child_full_name='Анна Смирнова', child_age='8', parent_full_name='Мария Смирнова',
                    parent_phone='+79001234567', parent_email='a@example.test', course=str(self.course.pk),
                    comment='После 17:00', **changes)

    def create_request(self, **changes):
        data = self.data()
        data.update(changes)
        response = self.client.post(reverse('request_create'), data)
        self.assertEqual(response.status_code, 302)
        return StudentRequest.objects.latest('pk')

    def test_guest_can_open_catalog_and_health_but_not_personal_data(self):
        guest = Client()
        self.assertContains(guest.get('/'), 'Версия 0.0.7')
        self.assertEqual(guest.get('/health/').json(), {'status': 'ok', 'version': '0.0.7'})
        for url in ['/requests/', '/requests/new/', '/requests/1/', '/notifications/', '/requests/1/review/']:
            response = guest.get(url)
            self.assertEqual(response.status_code, 302)
            self.assertTrue(response.url.startswith('/accounts/login/?next='))

    def test_registration_creates_parent_and_ignores_privileged_fields(self):
        guest = Client()
        response = guest.post('/accounts/register/', dict(
            username='new-parent', email='new@example.test', password1='Fresh-school-2026!',
            password2='Fresh-school-2026!', is_staff='1', is_superuser='1'), follow=True)
        self.assertContains(response, 'Мои заявки')
        user = get_user_model().objects.get(username='new-parent')
        self.assertFalse(user.is_staff)
        self.assertFalse(user.is_superuser)
        self.assertTrue(user.check_password('Fresh-school-2026!'))
        self.assertEqual(int(guest.session['_auth_user_id']), user.pk)

    def test_registration_validates_duplicate_name_and_password(self):
        response = Client().post('/accounts/register/', dict(
            username='parent-a', email='x@example.test', password1='123', password2='456'))
        self.assertEqual(response.status_code, 400)
        self.assertEqual(get_user_model().objects.count(), 3)
        self.assertEqual(Client().post('/accounts/register/', {}).status_code, 400)

    def test_registration_preserves_course_destination_and_rejects_external_redirect(self):
        guest = Client()
        target = f'/requests/new/?course={self.course.pk}'
        response = guest.post('/accounts/register/', dict(username='course-parent', email='c@example.test',
            password1='Fresh-school-2026!', password2='Fresh-school-2026!', next=target))
        self.assertEqual(response.url, target)
        guest.logout()
        response = guest.post('/accounts/register/', dict(username='safe-parent', email='s@example.test',
            password1='Fresh-school-2026!', password2='Fresh-school-2026!', next='https://attacker.invalid/'))
        self.assertEqual(response.url, '/requests/')

    def test_login_rejects_bad_password_and_external_redirect(self):
        guest = Client()
        self.assertContains(guest.post('/accounts/login/', {'username': 'parent-a', 'password': 'bad'}), 'Неверный логин или пароль')
        response = guest.post('/accounts/login/', dict(username='parent-a', password='School-test-2026!', next='https://attacker.invalid/'))
        self.assertEqual(response.url, '/requests/')

    def test_new_request_has_owner_number_default_status_and_single_event(self):
        record = self.create_request()
        self.assertEqual(record.owner_id, self.parent.pk)
        self.assertEqual(record.public_number, f'{record.pk:03d}')
        self.assertEqual(record.review_status, StudentRequest.ReviewStatus.NEW)
        self.assertEqual(Notification.objects.filter(request=record).count(), 1)

    def test_parent_cannot_forge_owner_reply_or_status_at_creation(self):
        record = self.create_request(owner=self.other.pk, review_status='reviewed', staff_reply='Forged')
        self.assertEqual(record.owner_id, self.parent.pk)
        self.assertEqual(record.review_status, 'new')
        self.assertEqual(record.staff_reply, '')

    def test_parent_lists_and_notifications_are_scoped_to_owner(self):
        record = self.create_request()
        self.client.force_login(self.other)
        self.assertNotContains(self.client.get('/requests/'), record.public_number)
        self.assertNotContains(self.client.get('/notifications/'), record.public_number)
        response = self.client.get(f'/requests/{record.pk}/', follow=True)
        self.assertEqual(response.status_code, 403)
        self.assertNotContains(response, record.child_full_name, status_code=403)

    def test_owner_cannot_modify_review_by_get_or_post(self):
        record = self.create_request()
        for method in [self.client.get, self.client.post]:
            response = method(f'/requests/{record.pk}/review/', {'review_status': 'reviewed', 'staff_reply': 'Forged'})
            self.assertEqual(response.status_code, 403)
        record.refresh_from_db()
        self.assertEqual(record.review_status, 'new')
        self.assertEqual(record.staff_reply, '')

    def test_staff_reply_becomes_visible_to_parent_without_changing_original_comment(self):
        record = self.create_request()
        self.client.force_login(self.staff)
        response = self.client.post(f'/requests/{record.pk}/review/', {
            'review_status': 'reviewed', 'staff_reply': '  Позвоним для согласования времени.  ',
            'owner': self.other.pk, 'comment': 'Tampered'}, follow=True)
        self.assertContains(response, 'Статус и ответ сохранены')
        record.refresh_from_db()
        self.assertEqual(record.staff_reply, 'Позвоним для согласования времени.')
        self.assertEqual(record.comment, 'После 17:00')
        self.assertEqual(record.owner_id, self.parent.pk)
        self.assertEqual(record.reviewed_by_id, self.staff.pk)
        self.assertIsNotNone(record.reviewed_at)
        self.client.force_login(self.parent)
        self.assertContains(self.client.get(f'/requests/{record.pk}/'), 'Позвоним для согласования времени.')
        self.assertContains(self.client.get('/requests/'), 'Рассмотрена')

    def test_review_requires_reply_for_completed_status_and_validates_length_and_choices(self):
        record = self.create_request()
        self.client.force_login(self.staff)
        for payload in [dict(review_status='reviewed', staff_reply='   '),
                        dict(review_status='in_review', staff_reply='A' * 2001),
                        dict(review_status='enrolled', staff_reply='Ответ')]:
            self.assertEqual(self.client.post(f'/requests/{record.pk}/review/', payload).status_code, 400)
        record.refresh_from_db()
        self.assertEqual(record.review_status, 'new')

    def test_review_text_is_escaped_and_get_does_not_change_request(self):
        record = self.create_request()
        self.client.force_login(self.staff)
        self.client.get(f'/requests/{record.pk}/review/', {'review_status': 'reviewed', 'staff_reply': 'Injected'})
        record.refresh_from_db()
        self.assertEqual(record.staff_reply, '')
        self.client.post(f'/requests/{record.pk}/review/', {'review_status': 'reviewed', 'staff_reply': '<script>alert(1)</script>'})
        response = self.client.get(f'/requests/{record.pk}/')
        self.assertContains(response, '&lt;script&gt;')
        self.assertNotContains(response, '<script>')

    def test_legacy_request_is_staff_only_and_not_claimed_by_matching_email(self):
        record = StudentRequest.objects.create(public_number='REQ-LEGACY', course=self.course,
            child_full_name='Историческая запись', child_age=8, parent_full_name='Прежний родитель',
            parent_phone='+79001234567', parent_email=self.parent.email, comment='Старый комментарий')
        self.assertIsNone(record.owner_id)
        self.assertNotContains(self.client.get('/requests/'), 'REQ-LEGACY')
        self.assertEqual(self.client.get(f'/requests/{record.pk}/', follow=True).status_code, 403)
        self.client.force_login(self.staff)
        self.assertContains(self.client.get('/requests/'), 'REQ-LEGACY')
        self.assertContains(self.client.get(f'/requests/{record.pk}/'), 'Старый комментарий')
        record.refresh_from_db()
        self.assertIsNone(record.owner_id)

    def test_invalid_age_or_form_produces_neither_record_nor_event(self):
        age_data = self.data()
        age_data['child_age'] = 12
        self.assertEqual(self.client.post('/requests/new/', age_data, follow=True).status_code, 422)
        for changes in [{'parent_email': 'broken'}, {'child_full_name': '   '},
                        {'course': '999999'}, {'parent_phone': '123'}, {'child_age': 'abc'}]:
            bad_data = self.data()
            bad_data.update(changes)
            self.assertEqual(self.client.post('/requests/new/', bad_data).status_code, 400)
        self.assertFalse(StudentRequest.objects.exists())
        self.assertFalse(Notification.objects.exists())

    def test_missing_request_returns_not_found_without_untrusted_text(self):
        self.assertEqual(self.client.get('/requests/999999/', follow=True).status_code, 404)
        self.assertNotContains(self.client.get('/access-denied/', {'detail': '<script>alert(1)</script>'}), '<script>')

    def test_csrf_protection_on_registration_review_and_logout(self):
        csrf = Client(enforce_csrf_checks=True)
        self.assertEqual(csrf.post('/accounts/register/', {}).status_code, 403)
        csrf.force_login(self.staff)
        record = self.create_request()
        self.assertEqual(csrf.post(f'/requests/{record.pk}/review/', {}).status_code, 403)
        self.assertEqual(csrf.post('/accounts/logout/').status_code, 403)
        self.assertEqual(self.client.get('/accounts/logout/').status_code, 405)
        self.assertEqual(self.client.post('/accounts/logout/').status_code, 302)
        self.assertNotIn('_auth_user_id', self.client.session)

    @override_settings(EMAIL_BACKEND='django.core.mail.backends.locmem.EmailBackend')
    def test_worker_preserves_one_time_delivery_and_pending_status_after_failure(self):
        record = self.create_request()
        event = Notification.objects.get(request=record)
        with patch('core.notifications.EmailMessage.send', side_effect=SMTPException('offline')):
            with self.assertRaises(SMTPException):
                send_next_notification()
        event.refresh_from_db()
        self.assertEqual(event.status, 'new')
        self.assertEqual(send_next_notification(), event.pk)
        self.assertIsNone(send_next_notification())
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn(record.public_number, mail.outbox[0].subject)
