from django import forms
from django.utils import timezone
from .models import Student, Book, Rental
from .services import OpenLibraryService


class BookSearchForm(forms.Form):
    """Form for searching books via OpenLibrary API."""
    title = forms.CharField(
        max_length=500,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Enter book title...',
            'autofocus': True
        })
    )


class BookSelectForm(forms.Form):
    """Form for selecting a book from search results."""
    selected_book = forms.ChoiceField(
        widget=forms.RadioSelect(attrs={'class': 'form-check-input'}),
        choices=[]
    )
    
    def __init__(self, books=None, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if books:
            choices = []
            for i, book in enumerate(books):
                label = f"{book['title']} by {book['author'] or 'Unknown'} ({book['number_of_pages']} pages)"
                choices.append((i, label))
            self.fields['selected_book'].choices = choices


class NewRentalForm(forms.Form):
    """Form for creating a new rental."""
    student = forms.ModelChoiceField(
        queryset=Student.objects.filter(is_active=True),
        widget=forms.Select(attrs={'class': 'form-control'}),
        empty_label="Select a student..."
    )
    book_title = forms.CharField(
        max_length=500,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Enter book title to search...'
        })
    )


class RentalCreateForm(forms.ModelForm):
    """Form for creating a rental record."""
    class Meta:
        model = Rental
        fields = ['student', 'notes']
        widgets = {
            'student': forms.Select(attrs={'class': 'form-control'}),
            'notes': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
        }


class ExtendRentalForm(forms.Form):
    """Form for extending a rental period."""
    additional_months = forms.IntegerField(
        min_value=1,
        max_value=12,
        initial=1,
        widget=forms.NumberInput(attrs={
            'class': 'form-control',
            'min': 1,
            'max': 12
        })
    )
    
    def __init__(self, rental=None, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.rental = rental
        if rental:
            self.monthly_fee = rental.book.monthly_fee
    
    def calculate_extension_fee(self):
        """Calculate the fee for extending the rental."""
        if not self.is_valid():
            return None
        
        months = self.cleaned_data['additional_months']
        if self.rental:
            from dateutil.relativedelta import relativedelta
            
            current_end = self.rental.due_date
            free_period_end = self.rental.rental_date + relativedelta(months=1)
            
            if current_end >= free_period_end:
                # Already past free period, charge for all months
                return self.rental.book.monthly_fee * months
            else:
                # Still in free period, calculate how many months will be charged
                new_end = current_end + relativedelta(months=months)
                if new_end <= free_period_end:
                    return 0
                else:
                    # Calculate months beyond free period
                    delta = relativedelta(new_end, free_period_end)
                    paid_months = delta.years * 12 + delta.months
                    if delta.days > 0:
                        paid_months += 1
                    return self.rental.book.monthly_fee * paid_months
        return None


class StudentFilterForm(forms.Form):
    """Form for filtering students in dashboard."""
    student = forms.ModelChoiceField(
        queryset=Student.objects.filter(is_active=True),
        required=False,
        widget=forms.Select(attrs={'class': 'form-control'}),
        empty_label="All Students"
    )
