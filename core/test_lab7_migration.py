from django.db import connection
from django.db.migrations.executor import MigrationExecutor
from django.test import TransactionTestCase


class AccountReviewMigrationTests(TransactionTestCase):
    def test_upgrade_from_lab6_preserves_requests_comments_and_events(self):
        old = [('core', '0002_studentrequest_comment')]
        new = [('core', '0003_request_accounts_and_review')]
        executor = MigrationExecutor(connection)
        executor.migrate(old)
        apps = executor.loader.project_state(old).apps
        course = apps.get_model('core', 'Course').objects.create(name='Исторический курс', min_age=7, max_age=9)
        request = apps.get_model('core', 'StudentRequest').objects.create(
            public_number='REQ-BEFORE-007', child_full_name='Старая запись', child_age=8,
            parent_full_name='Прежний родитель', parent_phone='+79001234567',
            parent_email='legacy@example.test', course_id=course.pk, comment='Сохранить комментарий',
        )
        event = apps.get_model('core', 'Notification').objects.create(
            request_id=request.pk, event_type='request_created', message='Существующее событие', status='sent',
        )
        try:
            executor = MigrationExecutor(connection)
            executor.migrate(new)
            apps = executor.loader.project_state(new).apps
            saved = apps.get_model('core', 'StudentRequest').objects.get(pk=request.pk)
            self.assertEqual(saved.public_number, 'REQ-BEFORE-007')
            self.assertEqual(saved.course_id, course.pk)
            self.assertEqual(saved.comment, 'Сохранить комментарий')
            self.assertIsNone(saved.owner_id)
            self.assertEqual(saved.review_status, 'new')
            self.assertEqual(saved.staff_reply, '')
            saved_event = apps.get_model('core', 'Notification').objects.get(pk=event.pk)
            self.assertEqual(saved_event.request_id, request.pk)
            self.assertEqual(saved_event.status, 'sent')
        finally:
            executor = MigrationExecutor(connection)
            executor.migrate(executor.loader.graph.leaf_nodes())
