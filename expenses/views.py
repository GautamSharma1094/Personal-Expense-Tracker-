from django.shortcuts import get_object_or_404, render, redirect
from django.contrib.auth import login
from django.contrib import messages

from .models import Expense
from .forms import SignUpForm, ExpenseForm
from django.contrib.auth.decorators import login_required
import json
from .analytics import total_spent, this_month_total, category_totals, monthly_totals
from datetime import datetime
from .forms import SignUpForm, ExpenseForm, CategoryForm
from .models import Expense, Category
from datetime import date
from urllib.parse import urlencode
from django.urls import reverse
from django.views.decorators.http import require_POST
from .ai import parse_expense_text, AIError


def home(request):
    return render(request, 'home.html', {'message': 'Hello, Expense Tracker!'})


def register(request):
    if request.method == 'POST':
        form = SignUpForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, 'Account created successfully!')
            return redirect('home')
    else:
        form = SignUpForm()
    return render(request, 'register.html', {'form': form})


def parse_date(value):
    try:
        return datetime.strptime(value, '%Y-%m-%d').date()
    except (ValueError, TypeError):
        return None


@login_required
def dashboard(request):
    expenses = request.user.expenses.select_related('category')

    category = request.GET.get('category', '')
    start = request.GET.get('start', '')
    end = request.GET.get('end', '')
    sort = request.GET.get('sort', '-date')

    if category.isdigit():
        expenses = expenses.filter(category_id=int(category))

    start_date = parse_date(start)
    end_date = parse_date(end)
    if start_date:
        expenses = expenses.filter(date__gte=start_date)
    if end_date:
        expenses = expenses.filter(date__lte=end_date)

    allowed_sorts = ['date', '-date', 'amount', '-amount']
    if sort not in allowed_sorts:
        sort = '-date'
    expenses = expenses.order_by(sort, '-created_at')

    sort_options = [
        ('-date', 'Date (newest first)'),
        ('date', 'Date (oldest first)'),
        ('-amount', 'Amount (high to low)'),
        ('amount', 'Amount (low to high)'),
    ]

    category_options = [
        {'id': str(c.id), 'name': c.name, 'selected': str(c.id) == category}
        for c in request.user.categories.all()
    ]

    filtered_total = total_spent(expenses)
    month_total = this_month_total(request.user)
    by_category = category_totals(expenses)

    monthly = monthly_totals(request.user)
    chart_data = {
        'monthly_labels': [m['label'] for m in monthly],
        'monthly_values': [float(m['total']) for m in monthly],
        'category_labels': [c['name'] for c in by_category],
        'category_values': [float(c['total']) for c in by_category],
    }

    context = {
        'expenses': expenses,
        'category_options': category_options,
        'start': start,
        'end': end,
        'sort': sort,
        'sort_options': sort_options,
        'filtered_total': filtered_total,
        'month_total': month_total,
        'by_category': by_category,
        'chart_data': chart_data,
    }
    return render(request, 'dashboard.html', context)


@login_required
def add_expense(request):
    if request.method == 'POST':
        form = ExpenseForm(request.POST, user=request.user)
        if form.is_valid():
            expense = form.save(commit=False)
            expense.user = request.user
            expense.save()
            messages.success(request, 'Expense added successfully!')
            return redirect('dashboard')
    else:
        initial = {
            key: request.GET[key]
            for key in ('title', 'amount', 'date', 'category')
            if key in request.GET
        }
        form = ExpenseForm(user=request.user, initial=initial)
    return render(request, 'expense_form.html', {'form': form})


@login_required
def edit_expense(request, pk):
    expense = get_object_or_404(Expense, pk=pk, user=request.user)
    if request.method == 'POST':
        form = ExpenseForm(request.POST, instance=expense, user=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, 'Expense updated successfully!')
            return redirect('dashboard')
    else:
        form = ExpenseForm(instance=expense, user=request.user)
    return render(request, 'expense_form.html', {'form': form, 'title': 'Edit Expense'})


@login_required
def delete_expense(request, pk):
    expense = get_object_or_404(Expense, pk=pk, user=request.user)
    if request.method == 'POST':
        expense.delete()
        messages.success(request, 'Expense deleted.')
        return redirect('dashboard')
    return render(request, 'expense_confirm_delete.html', {'expense': expense})


@login_required
def categories(request):
    if request.method == 'POST':
        form = CategoryForm(request.POST, user=request.user)
        if form.is_valid():
            category = form.save(commit=False)
            category.user = request.user
            category.save()
            messages.success(request, 'Category added.')
            return redirect('categories')
    else:
        form = CategoryForm(user=request.user)
    return render(request, 'categories.html', {
        'form': form,
        'categories': request.user.categories.all(),
    })


@login_required
def delete_category(request, pk):
    category = get_object_or_404(Category, pk=pk, user=request.user)
    if request.method == 'POST':
        category.delete()
        messages.success(request, 'Category deleted.')
    return redirect('categories')


@login_required
@require_POST
def ai_parse_expense(request):
    text = request.POST.get('text', '').strip()
    if not text or len(text) > 300:
        messages.error(request, 'Enter a sentence of up to 300 characters.')
        return redirect('dashboard')

    user_categories = list(request.user.categories.all())
    try:
        data = parse_expense_text(
            text, [c.name for c in user_categories], date.today())
    except AIError as exc:
        messages.error(request, str(exc))
        return redirect('dashboard')

    params = {
        'title': data['title'],
        'amount': str(data['amount']),
        'date': data['date'].isoformat(),
    }
    for c in user_categories:
        if c.name == data['category']:
            params['category'] = c.id
    messages.info(request, 'Review the details below, then click Save.')
    return redirect(f"{reverse('add_expense')}?{urlencode(params)}")
