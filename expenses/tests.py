from datetime import date
from decimal import Decimal
from unittest.mock import patch

from django.test import TestCase
from django.urls import reverse
from django.contrib.auth.models import User

from .models import Expense, Category
from .analytics import total_spent
from .ai import validate_parsed, parse_expense_text, AIError


class ExpenseTests(TestCase):
    def setUp(self):
        self.user1 = User.objects.create_user(
            'user1', 'u1@example.com', 'Pass@12345')
        self.user2 = User.objects.create_user(
            'user2', 'u2@example.com', 'Pass@12345')
        self.cat = Category.objects.create(user=self.user1, name='Food')
        self.expense = Expense.objects.create(
            user=self.user1, category=self.cat, title='Lunch', amount=Decimal('150.00')
        )

    def test_dashboard_requires_login(self):
        response = self.client.get(reverse('dashboard'))
        self.assertEqual(response.status_code, 302)
        self.assertIn('/login/', response.url)

    def test_user_sees_own_expense(self):
        self.client.login(username='user1', password='Pass@12345')
        response = self.client.get(reverse('dashboard'))
        self.assertContains(response, 'Lunch')

    def test_user_cannot_see_others_expense(self):
        self.client.login(username='user2', password='Pass@12345')
        response = self.client.get(reverse('dashboard'))
        self.assertNotContains(response, 'Lunch')

    def test_user_cannot_edit_others_expense(self):
        self.client.login(username='user2', password='Pass@12345')
        response = self.client.get(
            reverse('edit_expense', args=[self.expense.pk]))
        self.assertEqual(response.status_code, 404)

    def test_user_cannot_delete_others_expense(self):
        self.client.login(username='user2', password='Pass@12345')
        response = self.client.post(
            reverse('delete_expense', args=[self.expense.pk]))
        self.assertEqual(response.status_code, 404)
        self.assertTrue(Expense.objects.filter(pk=self.expense.pk).exists())

    def test_negative_amount_rejected(self):
        self.client.login(username='user1', password='Pass@12345')
        response = self.client.post(reverse('add_expense'), {
            'title': 'Bad', 'amount': '-5', 'date': '2026-12-01',
        })
        self.assertEqual(response.status_code, 200)
        self.assertFalse(Expense.objects.filter(title='Bad').exists())

    def test_bad_date_filter_does_not_crash(self):
        self.client.login(username='user1', password='Pass@12345')
        response = self.client.get(
            reverse('dashboard') + '?start=abc&category=xyz')
        self.assertEqual(response.status_code, 200)

    def test_total_spent(self):
        Expense.objects.create(
            user=self.user1, title='Tea', amount=Decimal('20.00'))
        self.assertEqual(total_spent(
            self.user1.expenses.all()), Decimal('170.00'))


class AIValidationTests(TestCase):
    today = date(2026, 12, 18)

    def test_valid_output(self):
        raw = {'title': 'Dinner', 'amount': 450,
               'date': '2026-12-17', 'category': 'food'}
        result = validate_parsed(raw, ['Food', 'Travel'], self.today)
        self.assertEqual(result['amount'], Decimal('450.00'))
        self.assertEqual(result['category'], 'Food')
        self.assertEqual(result['date'], date(2026, 12, 17))

    def test_unknown_category_becomes_none(self):
        raw = {'title': 'X', 'amount': 5,
               'date': '2026-12-17', 'category': 'Crypto'}
        self.assertIsNone(validate_parsed(
            raw, ['Food'], self.today)['category'])

    def test_bad_amount_rejected(self):
        for bad in ('abc', -5, 0, None):
            raw = {'title': 'X', 'amount': bad, 'date': '2026-12-17'}
            with self.assertRaises(AIError):
                validate_parsed(raw, [], self.today)

    def test_future_date_clamped_to_today(self):
        raw = {'title': 'X', 'amount': 5, 'date': '2027-01-01'}
        self.assertEqual(validate_parsed(
            raw, [], self.today)['date'], self.today)

    def test_bad_date_falls_back_to_today(self):
        raw = {'title': 'X', 'amount': 5, 'date': 'yesterday'}
        self.assertEqual(validate_parsed(
            raw, [], self.today)['date'], self.today)

    def test_json_inside_code_fence(self):
        reply = '```json\n{"title": "Tea", "amount": 20, "date": "2026-12-18", "category": null}\n```'
        with patch('expenses.ai._call_model', return_value=reply):
            result = parse_expense_text('tea 20', [], self.today)
        self.assertEqual(result['title'], 'Tea')

    def test_non_json_reply_rejected(self):
        with patch('expenses.ai._call_model', return_value='Sorry, I cannot help'):
            with self.assertRaises(AIError):
                parse_expense_text('hello', [], self.today)


class AIViewTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            'ai1', 'ai1@example.com', 'Pass@12345')
        self.cat = Category.objects.create(user=self.user, name='Food')
        self.client.login(username='ai1', password='Pass@12345')

    def test_parse_redirects_to_prefilled_form(self):
        fake = {'title': 'Dinner', 'amount': Decimal('450.00'),
                'date': date(2026, 12, 17), 'category': 'Food'}
        with patch('expenses.views.parse_expense_text', return_value=fake):
            response = self.client.post(
                reverse('ai_parse_expense'), {'text': 'dinner 450'})
        self.assertEqual(response.status_code, 302)
        self.assertIn('title=Dinner', response.url)
        self.assertIn(f'category={self.cat.id}', response.url)
        self.assertEqual(Expense.objects.count(), 0)

    def test_ai_failure_shows_message_not_crash(self):
        with patch('expenses.views.parse_expense_text', side_effect=AIError('down')):
            response = self.client.post(reverse('ai_parse_expense'), {
                                        'text': 'x 5'}, follow=True)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'down')

    def test_requires_login(self):
        self.client.logout()
        response = self.client.post(reverse('ai_parse_expense'), {'text': 'x'})
        self.assertEqual(response.status_code, 302)
        self.assertIn('/login/', response.url)
