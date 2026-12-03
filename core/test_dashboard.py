from concurrent.futures import ThreadPoolExecutor

from django.core.management import call_command
from django.contrib.auth import get_user_model
from django.db import connection
from unittest import skipUnless
from django.db import close_old_connections
from django.test import Client, TestCase, TransactionTestCase

from .course_catalog import COURSE_CATALOG, ensure_course_catalog
from .models import Course, Notification, StudentRequest


class DashboardTests(TestCase):
    def setUp(self):
        ensure_course_catalog()
        self.user = get_user_model().objects.create_user("catalog-parent")
        self.client.force_login(self.user)

    def test_home_shows_five_courses_without_writing_to_database(self):
        before = (Course.objects.count(), StudentRequest.objects.count(), Notification.objects.count())
        response = self.client.get('/')
        self.assertEqual(response.status_code, 200)
        for item in COURSE_CATALOG:
            self.assertContains(response, f'data-course-name="{item["name"]}"')
        self.assertNotContains(response, 'Дашборд')
        self.assertNotContains(response, 'Ожидают отправки')
        self.assertNotContains(response, 'Заявок:')
        self.assertNotContains(response, 'Последние заявки')
        self.assertEqual(before, (Course.objects.count(), StudentRequest.objects.count(), Notification.objects.count()))

    def test_old_dashboard_address_redirects_to_home(self):
        self.assertRedirects(self.client.get('/dashboard/'), '/')

    def test_card_link_selects_the_course_in_request_form(self):
        course = Course.objects.get(name='Unity')
        response = self.client.get('/requests/new/', {'course': course.pk})
        self.assertEqual(str(response.context['form']['course'].value()), str(course.pk))

    def test_catalog_is_idempotent_and_keeps_legacy_courses_and_custom_ages(self):
        old = Course.objects.create(name='Прежний курс', min_age=10, max_age=13)
        scratch = Course.objects.get(name='Scratch')
        scratch.min_age = 6
        scratch.save(update_fields=['min_age'])
        count = Course.objects.count()
        self.assertEqual(ensure_course_catalog(), 0)
        self.assertEqual(Course.objects.count(), count)
        self.assertTrue(Course.objects.filter(pk=old.pk).exists())
        scratch.refresh_from_db()
        self.assertEqual(scratch.min_age, 6)

    def test_new_request_has_numeric_number_and_matching_notification(self):
        course = Course.objects.get(name='Python')
        response = self.client.post('/requests/new/', {
            'child_full_name': 'Тестовый ребёнок', 'child_age': 11,
            'parent_full_name': 'Тестовый родитель', 'parent_phone': '+79001234567',
            'parent_email': 'parent@example.test', 'course': course.pk, 'comment': 'После 17:00',
        })
        self.assertEqual(response.status_code, 302)
        record = StudentRequest.objects.get()
        self.assertEqual(record.public_number, f'{record.pk:03d}')
        self.assertTrue(record.public_number.isdecimal())
        self.assertIn(f'заявка {record.public_number} ', Notification.objects.get().message)

    def test_normalization_preserves_records_links_status_and_ids(self):
        course = Course.objects.get(name='Scratch')
        for pk, number in ((101, '102'), (102, '101')):
            record = StudentRequest.objects.create(
                pk=pk, public_number=number, child_full_name=f'Ребёнок {pk}', child_age=8,
                parent_full_name='Родитель', parent_phone='+79001234567',
                parent_email='parent@example.test', course=course, comment='Сохранить комментарий',
            )
            Notification.objects.create(request=record, event_type='request_created', message=f'Старый номер {number}', status='sent')
        before = list(StudentRequest.objects.order_by('pk').values('id','child_full_name','comment','course_id'))
        call_command('normalize_request_numbers', verbosity=0)
        call_command('normalize_request_numbers', verbosity=0)
        self.assertEqual(list(StudentRequest.objects.order_by('pk').values('id','child_full_name','comment','course_id')), before)
        self.assertEqual(list(StudentRequest.objects.order_by('pk').values_list('public_number', flat=True)), ['101','102'])
        self.assertEqual(Notification.objects.count(), 2)
        self.assertEqual(Notification.objects.filter(status='sent').count(), 2)
        for item in Notification.objects.select_related('request'):
            self.assertIn(item.request.public_number, item.message)


@skipUnless(connection.vendor == "postgresql", "Параллельность проверяется на PostgreSQL")
class ConcurrentNumberTests(TransactionTestCase):
    def test_simultaneous_requests_have_unique_numeric_numbers(self):
        ensure_course_catalog()
        course = Course.objects.get(name='Scratch')
        user = get_user_model().objects.create_user('parallel-parent')

        def submit(index):
            close_old_connections()
            try:
                client = Client()
                client.force_login(get_user_model().objects.get(pk=user.pk))
                response = client.post('/requests/new/', {
                    'child_full_name': f'Ребёнок {index}', 'child_age': 8,
                    'parent_full_name': 'Родитель', 'parent_phone': '+79001234567',
                    'parent_email': 'parent@example.test', 'course': course.pk,
                })
                return response.status_code
            finally:
                close_old_connections()

        with ThreadPoolExecutor(max_workers=2) as pool:
            results = list(pool.map(submit, (1,2)))
        self.assertEqual(results, [302,302])
        numbers = list(StudentRequest.objects.values_list('public_number', flat=True))
        self.assertEqual(len(set(numbers)), 2)
        self.assertTrue(all(number.isdecimal() for number in numbers))
        self.assertEqual(Notification.objects.count(), 2)
