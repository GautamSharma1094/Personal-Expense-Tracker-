from datetime import date
from decimal import Decimal
from django.db.models import Sum


def total_spent(expenses):
    return expenses.aggregate(total=Sum('amount'))['total'] or Decimal('0')


def this_month_total(user):
    today = date.today()
    qs = user.expenses.filter(date__year=today.year, date__month=today.month)
    return total_spent(qs)


def category_totals(expenses):
    rows = (
        expenses.values('category__name')
        .annotate(total=Sum('amount'))
        .order_by('-total')
    )
    return [
        {'name': r['category__name'] or 'Uncategorized', 'total': r['total']}
        for r in rows
    ]


def monthly_totals(user):
    rows = (
        user.expenses.values('date__year', 'date__month')
        .annotate(total=Sum('amount'))
        .order_by('date__year', 'date__month')
    )
    return [
        {'label': f"{r['date__year']}-{r['date__month']:02d}",
            'total': r['total']}
        for r in rows
    ]
