"""
Expense tracker routes: CRUD, search, filter, export (CSV/Excel).
"""

import csv
import io
from datetime import date, datetime
from flask import (render_template, redirect, url_for, flash, request,
                   jsonify, send_file, Response)
from flask_login import login_required, current_user
from sqlalchemy import func, extract
from app import db
from app.models import Expense
from app.blueprints.expenses import expenses_bp


def get_user_expenses(filters=None):
    """Return query for current user's expenses, optionally filtered."""
    q = Expense.query.filter_by(user_id=current_user.id)
    if filters:
        if filters.get('category') and filters['category'] != 'All':
            q = q.filter_by(category=filters['category'])
        if filters.get('date_from'):
            q = q.filter(Expense.expense_date >= filters['date_from'])
        if filters.get('date_to'):
            q = q.filter(Expense.expense_date <= filters['date_to'])
        if filters.get('search'):
            term = f"%{filters['search']}%"
            q = q.filter(Expense.title.ilike(term))
    return q.order_by(Expense.expense_date.desc(), Expense.created_at.desc())


@expenses_bp.route('/')
@login_required
def index():
    """Expense list with filters."""
    filters = {
        'category': request.args.get('category', 'All'),
        'date_from': request.args.get('date_from'),
        'date_to': request.args.get('date_to'),
        'search': request.args.get('search', ''),
    }

    # Parse date strings
    if filters['date_from']:
        try:
            filters['date_from'] = datetime.strptime(filters['date_from'], '%Y-%m-%d').date()
        except ValueError:
            filters['date_from'] = None
    if filters['date_to']:
        try:
            filters['date_to'] = datetime.strptime(filters['date_to'], '%Y-%m-%d').date()
        except ValueError:
            filters['date_to'] = None

    expenses = get_user_expenses(filters).all()
    total = sum(e.amount for e in expenses)

    # Monthly summary
    today = date.today()
    monthly = db.session.query(
        func.strftime('%Y-%m', Expense.expense_date).label('month'),
        func.sum(Expense.amount).label('total')
    ).filter_by(user_id=current_user.id)\
     .group_by('month').order_by('month').all()

    # Category breakdown
    cat_data = db.session.query(
        Expense.category, func.sum(Expense.amount)
    ).filter_by(user_id=current_user.id)\
     .group_by(Expense.category).all()

    return render_template('expenses/index.html',
        expenses=expenses,
        total=total,
        filters=filters,
        categories=Expense.CATEGORIES,
        monthly=monthly,
        cat_data=cat_data,
        today=today,
    )


@expenses_bp.route('/add', methods=['GET', 'POST'])
@login_required
def add():
    """Add a new expense."""
    if request.method == 'POST':
        title = request.form.get('title', '').strip()
        amount_str = request.form.get('amount', '0')
        category = request.form.get('category', 'Others')
        description = request.form.get('description', '').strip()
        expense_date_str = request.form.get('expense_date', '')
        payment_method = request.form.get('payment_method', 'Cash')

        # Validate
        errors = []
        if not title:
            errors.append('Title is required.')
        try:
            amount = float(amount_str)
            if amount <= 0:
                errors.append('Amount must be greater than 0.')
        except ValueError:
            errors.append('Invalid amount.')
            amount = 0

        try:
            expense_date = datetime.strptime(expense_date_str, '%Y-%m-%d').date()
        except (ValueError, TypeError):
            expense_date = date.today()

        if errors:
            for e in errors:
                flash(e, 'error')
            return redirect(url_for('expenses.add'))

        expense = Expense(
            user_id=current_user.id,
            title=title,
            amount=amount,
            category=category,
            description=description,
            expense_date=expense_date,
            payment_method=payment_method,
        )
        db.session.add(expense)
        db.session.commit()
        flash('Expense added successfully! 💰', 'success')
        return redirect(url_for('expenses.index'))

    return render_template('expenses/add.html',
                           categories=Expense.CATEGORIES,
                           today=date.today().isoformat())


@expenses_bp.route('/edit/<int:expense_id>', methods=['GET', 'POST'])
@login_required
def edit(expense_id):
    """Edit an existing expense."""
    expense = Expense.query.filter_by(id=expense_id, user_id=current_user.id).first_or_404()

    if request.method == 'POST':
        expense.title = request.form.get('title', expense.title).strip()
        expense.category = request.form.get('category', expense.category)
        expense.description = request.form.get('description', '').strip()
        expense.payment_method = request.form.get('payment_method', expense.payment_method)

        try:
            expense.amount = float(request.form.get('amount', expense.amount))
        except ValueError:
            flash('Invalid amount.', 'error')
            return redirect(url_for('expenses.edit', expense_id=expense_id))

        try:
            expense.expense_date = datetime.strptime(
                request.form.get('expense_date', ''), '%Y-%m-%d'
            ).date()
        except ValueError:
            pass

        expense.updated_at = datetime.utcnow()
        db.session.commit()
        flash('Expense updated successfully!', 'success')
        return redirect(url_for('expenses.index'))

    return render_template('expenses/edit.html',
                           expense=expense,
                           categories=Expense.CATEGORIES)


@expenses_bp.route('/delete/<int:expense_id>', methods=['POST'])
@login_required
def delete(expense_id):
    """Delete an expense."""
    expense = Expense.query.filter_by(id=expense_id, user_id=current_user.id).first_or_404()
    db.session.delete(expense)
    db.session.commit()
    flash('Expense deleted.', 'info')
    return redirect(url_for('expenses.index'))


@expenses_bp.route('/export/csv')
@login_required
def export_csv():
    """Export all expenses to CSV."""
    expenses = Expense.query.filter_by(user_id=current_user.id)\
        .order_by(Expense.expense_date.desc()).all()

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(['Date', 'Title', 'Category', 'Amount', 'Payment Method', 'Description'])
    for e in expenses:
        writer.writerow([e.expense_date, e.title, e.category, e.amount,
                         e.payment_method, e.description or ''])

    output.seek(0)
    return Response(
        output.getvalue(),
        mimetype='text/csv',
        headers={'Content-Disposition': 'attachment; filename=expenses.csv'}
    )


@expenses_bp.route('/export/excel')
@login_required
def export_excel():
    """Export all expenses to Excel."""
    try:
        import openpyxl
        from openpyxl.styles import Font, PatternFill, Alignment
    except ImportError:
        flash('openpyxl not installed. Use CSV export instead.', 'error')
        return redirect(url_for('expenses.index'))

    expenses = Expense.query.filter_by(user_id=current_user.id)\
        .order_by(Expense.expense_date.desc()).all()

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = 'Expenses'

    # Header row styling
    headers = ['Date', 'Title', 'Category', 'Amount', 'Payment Method', 'Description']
    header_fill = PatternFill(start_color='4F46E5', end_color='4F46E5', fill_type='solid')
    for col, header in enumerate(headers, 1):
        cell = ws.cell(row=1, column=col, value=header)
        cell.font = Font(bold=True, color='FFFFFF')
        cell.fill = header_fill
        cell.alignment = Alignment(horizontal='center')

    # Data rows
    for row, e in enumerate(expenses, 2):
        ws.cell(row=row, column=1, value=str(e.expense_date))
        ws.cell(row=row, column=2, value=e.title)
        ws.cell(row=row, column=3, value=e.category)
        ws.cell(row=row, column=4, value=e.amount)
        ws.cell(row=row, column=5, value=e.payment_method)
        ws.cell(row=row, column=6, value=e.description or '')

    # Auto-width columns
    for col in ws.columns:
        max_len = max(len(str(c.value or '')) for c in col)
        ws.column_dimensions[col[0].column_letter].width = min(max_len + 2, 40)

    output = io.BytesIO()
    wb.save(output)
    output.seek(0)
    return send_file(output, mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
                     as_attachment=True, download_name='expenses.xlsx')


@expenses_bp.route('/api/chart-data')
@login_required
def chart_data():
    """Return JSON data for expense charts."""
    # Category breakdown (pie chart)
    cat_data = db.session.query(
        Expense.category, func.sum(Expense.amount)
    ).filter_by(user_id=current_user.id).group_by(Expense.category).all()

    # Monthly trend (bar chart) - last 6 months
    monthly_data = db.session.query(
        func.strftime('%Y-%m', Expense.expense_date).label('month'),
        func.sum(Expense.amount).label('total')
    ).filter_by(user_id=current_user.id)\
     .group_by('month').order_by('month').limit(12).all()

    return jsonify({
        'categories': {row[0]: round(row[1], 2) for row in cat_data},
        'monthly': {row[0]: round(row[1], 2) for row in monthly_data},
    })
