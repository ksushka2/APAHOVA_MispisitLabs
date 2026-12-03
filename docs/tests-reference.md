# Справочник автотестов

Запуск и исходные условия — в [testing.md](testing.md). Все тесты используют отдельную тестовую базу.

## DashboardTests

| Метод | Проверяемое поведение |
|---|---|
| [test_home_shows_five_courses_without_writing_to_database](../core/test_dashboard.py#L20) | Главная показывает пять курсов и не создаёт записи. |
| [test_old_dashboard_address_redirects_to_home](../core/test_dashboard.py#L32) | Прежний маршрут дашборда направляет на главную. |
| [test_card_link_selects_the_course_in_request_form](../core/test_dashboard.py#L35) | Курс из карточки выбран в форме. |
| [test_catalog_is_idempotent_and_keeps_legacy_courses_and_custom_ages](../core/test_dashboard.py#L40) | Повторное заполнение каталога сохраняет исторические курсы и возраст. |
| [test_new_request_has_numeric_number_and_matching_notification](../core/test_dashboard.py#L52) | Номер числовой, событие связано с этим номером. |
| [test_normalization_preserves_records_links_status_and_ids](../core/test_dashboard.py#L65) | Нормализация сохраняет записи, ID, связи и статус событий. |

## ConcurrentNumberTests

| Метод | Проверяемое поведение |
|---|---|
| [test_simultaneous_requests_have_unique_numeric_numbers](../core/test_dashboard.py#L87) | Две параллельные отправки PostgreSQL получают разные номера. |

## RequestCommentTests

| Метод | Проверяемое поведение |
|---|---|
| [test_omitted_and_blank_comment_have_default](../core/test_lab6.py#L29) | Отсутствующий и пустой комментарий получают значение по умолчанию. |
| [test_comment_limit](../core/test_lab6.py#L39) | Комментарий в 500 символов принимается, в 501 отклоняется. |
| [test_comment_saved_and_shown_with_html_escaped](../core/test_lab6.py#L46) | Комментарий сохраняется и безопасно выводится в карточке/списке. |
| [test_invalid_age_creates_neither_request_nor_event](../core/test_lab6.py#L59) | Возраст вне курса не создаёт заявку и событие. |
| [test_invalid_form_creates_neither_request_nor_event](../core/test_lab6.py#L65) | Неверная форма не создаёт заявку и событие. |
| [test_foreign_account_refusal_and_missing_record](../core/test_lab6.py#L71) | Другой пользователь получает отказ, отсутствующая запись — 404. |
| [test_worker_sends_new_event_only_once](../core/test_lab6.py#L81) | Успешное событие worker не отправляет повторно. |
| [test_smtp_error_keeps_event_pending](../core/test_lab6.py#L91) | Исключение SMTP сохраняет событие в ожидании. |

## CommentMigrationTests

| Метод | Проверяемое поведение |
|---|---|
| [test_upgrade_keeps_old_request_and_event_and_sets_default](../core/test_lab6.py#L100) | Миграция комментария сохраняет старую заявку и событие. |

## AccountReviewMigrationTests

| Метод | Проверяемое поведение |
|---|---|
| [test_upgrade_from_lab6_preserves_requests_comments_and_events](../core/test_lab7_migration.py#L7) | Миграция 0.0.7 сохраняет данные 0.0.6 и добавляет безопасные начальные значения. |

## RoleWorkflowTests

| Метод | Проверяемое поведение |
|---|---|
| [test_guest_can_open_catalog_and_health_but_not_personal_data](../core/tests.py#L40) | Публичные страницы доступны, персональные требуют входа. |
| [test_registration_creates_parent_and_ignores_privileged_fields](../core/tests.py#L49) | Регистрация создаёт родителя, игнорирует подставленные служебные права. |
| [test_registration_validates_duplicate_name_and_password](../core/tests.py#L61) | Дубликат логина, неверные пароли и пустая регистрация отклоняются. |
| [test_registration_preserves_course_destination_and_rejects_external_redirect](../core/tests.py#L68) | Переход к выбранному курсу сохраняется; внешний next не выполняется. |
| [test_login_rejects_bad_password_and_external_redirect](../core/tests.py#L79) | Неверный пароль и внешний адрес после входа отклоняются. |
| [test_new_request_has_owner_number_default_status_and_single_event](../core/tests.py#L85) | Новая заявка имеет владельца, номер, начальный статус и одно событие. |
| [test_parent_cannot_forge_owner_reply_or_status_at_creation](../core/tests.py#L92) | Подмена владельца, ответа и статуса в форме подачи не проходит. |
| [test_parent_lists_and_notifications_are_scoped_to_owner](../core/tests.py#L98) | Чужие записи и события скрыты; прямая карточка не выдаёт данные. |
| [test_owner_cannot_modify_review_by_get_or_post](../core/tests.py#L107) | Даже владелец не меняет ответ сотрудника через GET/POST. |
| [test_staff_reply_becomes_visible_to_parent_without_changing_original_comment](../core/tests.py#L116) | Ответ сотрудника виден владельцу; его комментарий и владелец сохранены. |
| [test_review_requires_reply_for_completed_status_and_validates_length_and_choices](../core/tests.py#L133) | Проверяются обязательный ответ, предел 2000 и допустимые статусы. |
| [test_review_text_is_escaped_and_get_does_not_change_request](../core/tests.py#L143) | HTML ответа экранируется; GET не изменяет данные. |
| [test_legacy_request_is_staff_only_and_not_claimed_by_matching_email](../core/tests.py#L154) | Исторические записи не присваиваются по email и видны сотруднику. |
| [test_invalid_age_or_form_produces_neither_record_nor_event](../core/tests.py#L167) | Неверные возраст, email, ФИО, курс и телефон не создают данные. |
| [test_missing_request_returns_not_found_without_untrusted_text](../core/tests.py#L179) | Нет несуществующей карточки и вывода внедрённого текста ошибки. |
| [test_csrf_protection_on_registration_review_and_logout](../core/tests.py#L183) | CSRF защищает операции; выход разрешён POST, сеанс завершается. |
| [test_worker_preserves_one_time_delivery_and_pending_status_after_failure](../core/tests.py#L195) | Сбой SMTP сохраняет событие новым; успех отправляет его один раз. |
