from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.admin.views.decorators import staff_member_required
from django.db.models import Sum, Count
from django.utils import timezone
from decimal import Decimal

from .models import Student, Book, Rental
from .services import OpenLibraryService
from .forms import (
    BookSearchForm, 
    BookSelectForm, 
    NewRentalForm,
    ExtendRentalForm,
    StudentFilterForm,
    RentalCreateForm
)


def home(request):
    """Home page redirects to dashboard."""
    return redirect('dashboard')


@staff_member_required
def dashboard(request):
    """
    Admin dashboard showing all rentals and student fees.
    """
    student_filter = StudentFilterForm(request.GET)
    selected_student = None
    
    # Get all rentals
    rentals = Rental.objects.select_related('student', 'book').all()
    
    # Filter by student if selected
    if student_filter.is_valid() and student_filter.cleaned_data.get('student'):
        selected_student = student_filter.cleaned_data['student']
        rentals = rentals.filter(student=selected_student)
    
    # Calculate statistics
    total_active_rentals = rentals.filter(is_active=True).count()
    total_fees = rentals.aggregate(total=Sum('total_fee'))['total'] or Decimal('0.00')
    
    # Get student summary data
    students_summary = Student.objects.annotate(
        rental_count=Count('rentals'),
        total_fees=Sum('rentals__total_fee')
    ).filter(rental_count__gt=0).order_by('-total_fees')
    
    context = {
        'rentals': rentals,
        'student_filter': student_filter,
        'selected_student': selected_student,
        'total_active_rentals': total_active_rentals,
        'total_fees': total_fees,
        'students_summary': students_summary,
    }
    return render(request, 'rentals/dashboard.html', context)


@staff_member_required
def new_rental_search(request):
    """
    Step 1 of new rental: Search for a book.
    """
    if request.method == 'POST':
        form = BookSearchForm(request.POST)
        if form.is_valid():
            title = form.cleaned_data['title']
            # Store search title in session and redirect to select
            request.session['book_search_title'] = title
            return redirect('new_rental_select')
    else:
        form = BookSearchForm()
    
    return render(request, 'rentals/new_rental_search.html', {'form': form})


@staff_member_required
def new_rental_select(request):
    """
    Step 2 of new rental: Select a book from search results.
    """
    title = request.session.get('book_search_title')
    if not title:
        messages.error(request, 'Please search for a book first.')
        return redirect('new_rental_search')
    
    # Search OpenLibrary
    books = OpenLibraryService.search_and_select_book(title)
    
    if not books:
        messages.warning(request, f'No books found for "{title}". Please try a different search.')
        return redirect('new_rental_search')
    
    if request.method == 'POST':
        form = BookSelectForm(books=books, data=request.POST)
        if form.is_valid():
            selected_index = int(form.cleaned_data['selected_book'])
            selected_book_data = books[selected_index]
            # Store selected book in session
            request.session['selected_book'] = selected_book_data
            return redirect('new_rental_confirm')
    else:
        form = BookSelectForm(books=books)
    
    context = {
        'form': form,
        'books': books,
        'search_title': title,
    }
    return render(request, 'rentals/new_rental_select.html', context)


@staff_member_required
def new_rental_confirm(request):
    """
    Step 3 of new rental: Confirm and create the rental.
    """
    book_data = request.session.get('selected_book')
    if not book_data:
        messages.error(request, 'Please select a book first.')
        return redirect('new_rental_search')
    
    if request.method == 'POST':
        form = RentalCreateForm(request.POST)
        if form.is_valid():
            student = form.cleaned_data['student']
            notes = form.cleaned_data.get('notes', '')
            
            # Create or get the book
            book, created = Book.objects.get_or_create(
                title=book_data['title'],
                author=book_data.get('author', ''),
                defaults={
                    'number_of_pages': book_data.get('number_of_pages', 0),
                    'open_library_key': book_data.get('open_library_key', ''),
                    'isbn': book_data.get('isbn', ''),
                    'cover_url': book_data.get('cover_url'),
                    'publisher': book_data.get('publisher', ''),
                    'publish_year': book_data.get('publish_year'),
                }
            )
            
            # Create the rental
            rental = Rental.objects.create(
                student=student,
                book=book,
                notes=notes
            )
            
            # Clear session data
            request.session.pop('book_search_title', None)
            request.session.pop('selected_book', None)
            
            messages.success(
                request, 
                f'Rental created successfully! {student} has rented "{book.title}". '
                f'Free until {rental.due_date.strftime("%B %d, %Y")}.'
            )
            return redirect('dashboard')
    else:
        form = RentalCreateForm()
    
    # Calculate monthly fee for display
    monthly_fee = Decimal(book_data.get('number_of_pages', 0)) / Decimal('100')
    
    context = {
        'form': form,
        'book_data': book_data,
        'monthly_fee': monthly_fee,
    }
    return render(request, 'rentals/new_rental_confirm.html', context)


@staff_member_required
def extend_rental(request, rental_id):
    """
    Extend an existing rental period.
    """
    rental = get_object_or_404(Rental, pk=rental_id, is_active=True)
    
    if request.method == 'POST':
        form = ExtendRentalForm(rental=rental, data=request.POST)
        if form.is_valid():
            months = form.cleaned_data['additional_months']
            old_due_date = rental.due_date
            extension_fee = rental.extend_rental(months)
            
            messages.success(
                request,
                f'Rental extended by {months} month(s). '
                f'New due date: {rental.due_date.strftime("%B %d, %Y")}. '
                f'Extension fee: ${extension_fee:.2f}. Total fee: ${rental.total_fee:.2f}.'
            )
            return redirect('dashboard')
    else:
        form = ExtendRentalForm(rental=rental)
    
    context = {
        'form': form,
        'rental': rental,
    }
    return render(request, 'rentals/extend_rental.html', context)


@staff_member_required
def return_rental(request, rental_id):
    """
    Mark a rental as returned.
    """
    rental = get_object_or_404(Rental, pk=rental_id, is_active=True)
    
    if request.method == 'POST':
        rental.mark_returned()
        messages.success(
            request,
            f'Rental returned successfully. '
            f'Final fee for "{rental.book.title}": ${rental.total_fee:.2f}.'
        )
        return redirect('dashboard')
    
    context = {
        'rental': rental,
    }
    return render(request, 'rentals/return_rental.html', context)


@staff_member_required
def student_detail(request, student_id):
    """
    View all rentals and fees for a specific student.
    """
    student = get_object_or_404(Student, pk=student_id)
    rentals = student.rentals.select_related('book').all()
    
    active_rentals = rentals.filter(is_active=True)
    returned_rentals = rentals.filter(is_active=False)
    total_fees = rentals.aggregate(total=Sum('total_fee'))['total'] or Decimal('0.00')
    
    context = {
        'student': student,
        'active_rentals': active_rentals,
        'returned_rentals': returned_rentals,
        'total_fees': total_fees,
    }
    return render(request, 'rentals/student_detail.html', context)


@staff_member_required
def rental_list(request):
    """
    List all rentals with filtering options.
    """
    rentals = Rental.objects.select_related('student', 'book').all()
    
    # Filter options
    status = request.GET.get('status', 'all')
    if status == 'active':
        rentals = rentals.filter(is_active=True)
    elif status == 'returned':
        rentals = rentals.filter(is_active=False)
    
    context = {
        'rentals': rentals,
        'current_status': status,
    }
    return render(request, 'rentals/rental_list.html', context)
