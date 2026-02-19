from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import Student, Book, Rental


@admin.register(Student)
class StudentAdmin(UserAdmin):
    list_display = ('username', 'email', 'student_id', 'first_name', 'last_name', 'department')
    list_filter = ('department', 'is_active', 'enrollment_date')
    search_fields = ('username', 'email', 'student_id', 'first_name', 'last_name')
    
    fieldsets = UserAdmin.fieldsets + (
        ('Student Information', {'fields': ('student_id', 'department', 'enrollment_date')}),
    )
    add_fieldsets = UserAdmin.add_fieldsets + (
        ('Student Information', {'fields': ('student_id', 'department', 'enrollment_date')}),
    )


@admin.register(Book)
class BookAdmin(admin.ModelAdmin):
    list_display = ('title', 'author', 'number_of_pages', 'get_monthly_fee_display', 'publish_year')
    list_filter = ('publish_year',)
    search_fields = ('title', 'author', 'isbn')
    readonly_fields = ('created_at', 'updated_at', 'open_library_key')


@admin.register(Rental)
class RentalAdmin(admin.ModelAdmin):
    list_display = ('student', 'book', 'rental_date', 'due_date', 'is_active', 'total_fee')
    list_filter = ('is_active', 'rental_date', 'due_date')
    search_fields = ('student__username', 'student__email', 'book__title')
    raw_id_fields = ('student', 'book')
    readonly_fields = ('created_at', 'updated_at')
