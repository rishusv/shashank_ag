from django.contrib.auth.models import AbstractUser
from django.db import models
from django.utils import timezone
from dateutil.relativedelta import relativedelta
from decimal import Decimal


class Student(AbstractUser):
    """
    Custom User model representing a student.
    Extends Django's AbstractUser to add student-specific fields.
    """
    student_id = models.CharField(max_length=20, unique=True, blank=True, null=True)
    department = models.CharField(max_length=100, blank=True)
    enrollment_date = models.DateField(null=True, blank=True)
    
    class Meta:
        verbose_name = 'Student'
        verbose_name_plural = 'Students'
    
    def __str__(self):
        return f"{self.get_full_name() or self.username} ({self.student_id or 'No ID'})"
    
    def get_active_rentals(self):
        """Get all active rentals for this student."""
        return self.rentals.filter(is_active=True)
    
    def get_total_fees(self):
        """Calculate total fees across all rentals for this student."""
        total = Decimal('0.00')
        for rental in self.rentals.all():
            total += rental.total_fee
        return total


class Book(models.Model):
    """
    Model representing a book.
    Book details are fetched from OpenLibrary API.
    """
    title = models.CharField(max_length=500)
    author = models.CharField(max_length=300, blank=True)
    isbn = models.CharField(max_length=20, blank=True, null=True)
    number_of_pages = models.PositiveIntegerField(default=0)
    open_library_key = models.CharField(max_length=100, blank=True, null=True)
    cover_url = models.URLField(blank=True, null=True)
    publisher = models.CharField(max_length=200, blank=True)
    publish_year = models.PositiveIntegerField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['title']
    
    def __str__(self):
        return f"{self.title} by {self.author or 'Unknown'}"
    
    @property
    def monthly_fee(self):
        """
        Calculate monthly rental fee.
        Fee = number of pages / 100
        """
        if self.number_of_pages > 0:
            return Decimal(self.number_of_pages) / Decimal('100')
        return Decimal('0.00')
    
    def get_monthly_fee_display(self):
        """Return formatted monthly fee."""
        return f"${self.monthly_fee:.2f}"


class Rental(models.Model):
    """
    Model representing a book rental.
    Links students and books with rental period tracking.
    """
    student = models.ForeignKey(
        Student,
        on_delete=models.CASCADE,
        related_name='rentals'
    )
    book = models.ForeignKey(
        Book,
        on_delete=models.CASCADE,
        related_name='rentals'
    )
    rental_date = models.DateField(default=timezone.now)
    due_date = models.DateField()
    return_date = models.DateField(null=True, blank=True)
    is_active = models.BooleanField(default=True)
    total_fee = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal('0.00'))
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-rental_date']
        verbose_name = 'Rental'
        verbose_name_plural = 'Rentals'
    
    def __str__(self):
        status = "Active" if self.is_active else "Returned"
        return f"{self.student} - {self.book.title} ({status})"
    
    def save(self, *args, **kwargs):
        # Set initial due date to 1 month from rental date if not set
        if not self.due_date:
            self.due_date = self.rental_date + relativedelta(months=1)
        super().save(*args, **kwargs)
    
    @property
    def is_free_period(self):
        """Check if rental is still within the free first month."""
        free_period_end = self.rental_date + relativedelta(months=1)
        return timezone.now().date() <= free_period_end
    
    @property
    def months_rented(self):
        """Calculate total months rented."""
        end_date = self.return_date or timezone.now().date()
        delta = relativedelta(end_date, self.rental_date)
        total_months = delta.years * 12 + delta.months
        # If there are remaining days, count as partial month
        if delta.days > 0:
            total_months += 1
        return max(1, total_months)
    
    @property
    def paid_months(self):
        """Calculate number of months that need to be paid (after free month)."""
        return max(0, self.months_rented - 1)
    
    @property
    def calculated_fee(self):
        """Calculate the fee based on rental duration."""
        return self.book.monthly_fee * self.paid_months
    
    def extend_rental(self, additional_months=1):
        """
        Extend the rental period by specified months.
        Calculates and adds fees for extension beyond free period.
        """
        # Calculate months already covered
        current_end = self.due_date
        new_due_date = current_end + relativedelta(months=additional_months)
        
        # Calculate fee for extension
        # Check if we're extending beyond the free period
        free_period_end = self.rental_date + relativedelta(months=1)
        
        months_to_charge = 0
        if new_due_date > free_period_end:
            if current_end <= free_period_end:
                # Some of the extension is within free period
                months_to_charge = self._months_between(free_period_end, new_due_date)
            else:
                # Entire extension is outside free period
                months_to_charge = additional_months
        
        extension_fee = self.book.monthly_fee * months_to_charge
        self.total_fee += extension_fee
        self.due_date = new_due_date
        self.save()
        
        return extension_fee
    
    def _months_between(self, start_date, end_date):
        """Calculate months between two dates."""
        delta = relativedelta(end_date, start_date)
        months = delta.years * 12 + delta.months
        if delta.days > 0:
            months += 1
        return max(0, months)
    
    def mark_returned(self):
        """Mark the rental as returned."""
        self.return_date = timezone.now().date()
        self.is_active = False
        # Calculate final fee
        self.total_fee = self.calculated_fee
        self.save()
    
    def get_status_display(self):
        """Return rental status."""
        if not self.is_active:
            return "Returned"
        if self.is_free_period:
            return "Active (Free Period)"
        return "Active (Paid Period)"
