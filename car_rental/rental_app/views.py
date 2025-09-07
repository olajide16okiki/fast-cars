from django.shortcuts import render, get_object_or_404, redirect
from .models import Car, Testimonial, Booking, Query, ContactInfo, Profile
from django.contrib.auth.forms import PasswordChangeForm
from django.contrib.auth import login, update_session_auth_hash
from django.contrib.auth.decorators import login_required
from datetime import datetime
from django.contrib.auth.views import PasswordChangeView
from django.urls import reverse_lazy
from django.contrib import messages
from .forms import TestimonialForm, ProfileUpdateForm, CarForm, ContactInfoForm, UserUpdateForm, CustomUserCreationForm, EmailAuthenticationForm, QueryForm
from django.contrib.admin.views.decorators import staff_member_required
from django.contrib.auth.models import User

def home(request):
    cars = Car.objects.filter(is_available=True)
    return render(request, 'rental_app/user/home.html', {'cars': cars})


def car_detail(request, car_id):
    car = get_object_or_404(Car, id=car_id)
    return render(request, 'rental_app/user/car_detail.html', {'car': car})


def signup(request):
    if request.method == 'POST':
        form = CustomUserCreationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            return redirect('home')
    else:
        form = CustomUserCreationForm()
    return render(request, 'rental_app/auth/signup.html', {'form': form})

def login_view(request):
    if request.method == 'POST':
        form = EmailAuthenticationForm(request.POST)
        if form.is_valid():
            user = form.get_user()
            login(request, user)
            
            if user.is_superuser or user.is_staff:
                return redirect('admin_dashboard')
            else:
                return redirect('home')
    else:
        form = EmailAuthenticationForm()

    return render(request, 'rental_app/auth/login.html', {'form': form})


def login_redirect_view(request):
    if request.user.is_staff:
        return redirect('admin_dashboard')
    else:
        return redirect('home')
    
@staff_member_required
def admin_dashboard(request):
    total_users = User.objects.count()
    total_cars = Car.objects.count()
    total_bookings = Booking.objects.count()
    total_testimonials = Testimonial.objects.count()

    context = {
        'total_users': total_users,
        'total_cars': total_cars,
        'total_bookings': total_bookings,
        'total_testimonials': total_testimonials,
    }
    return render(request, 'rental_app/admin/admin_dashboard.html', context)

@login_required
def user_dashboard(request):
    return render(request, 'rental_app/home.html')    

def guest_home(request):
    cars = Car.objects.all()
    if request.user.is_authenticated:
        if request.user.is_staff:
            return redirect('admin_dashboard')
        else:
            return redirect('home')
    return render(request, 'rental_app/guest/guest_home.html', {'cars': cars})


def how_it_works(request):
    return render(request, 'rental_app/guest/how_it_works.html')

@login_required
def book_car(request, car_id):
    car = get_object_or_404(Car, id=car_id)

    if request.method == 'POST':
        start_date_str = request.POST.get('start_date')
        end_date_str = request.POST.get('end_date')

        start_date = datetime.strptime(start_date_str, '%Y-%m-%d').date()
        end_date = datetime.strptime(end_date_str, '%Y-%m-%d').date()

        if start_date > end_date:
            messages.error(request, "Start date cannot be after end date.")
            return redirect('car_detail', car_id=car.id)

        num_days = (end_date - start_date).days + 1
        daily_rate = car.price_per_day
        total_cost = daily_rate * num_days

        Booking.objects.create(
            user=request.user,
            car=car,
            start_date=start_date,
            end_date=end_date,
            total_cost=total_cost
        )
        messages.success(request, "Car booked successfully!")
        return redirect('car_detail', car_id=car.id)

    return redirect('car_detail', car_id=car.id)

@login_required
def cancel_booking(request, booking_id):
    booking = get_object_or_404(Booking, id=booking_id, user=request.user)
    booking.delete()
    messages.success(request, "Booking cancelled successfully.")
    return redirect('booking_history')

@login_required
def profile_view(request):
    user = request.user
    profile = get_object_or_404(Profile, user=user)

    if request.method == 'POST':
        if 'update_profile' in request.POST:
            user_form = UserUpdateForm(request.POST, instance=user)
            profile_form = ProfileUpdateForm(request.POST, request.FILES, instance=profile)

            if user_form.is_valid() and profile_form.is_valid():
                user_form.save()
                profile_form.save()
                messages.success(request, 'Profile updated successfully.')
                return redirect('profile')

        elif 'change_password' in request.POST:
            password_form = PasswordChangeForm(user, request.POST)
            if password_form.is_valid():
                user = password_form.save()
                update_session_auth_hash(request, user)
                messages.success(request, 'Password changed successfully.')
                return redirect('profile')
    else:
        user_form = UserUpdateForm(instance=user)
        profile_form = ProfileUpdateForm(instance=profile)
        password_form = PasswordChangeForm(user)

    context = {
        'user_form': user_form,
        'profile_form': profile_form,
        'password_form': password_form,
        'profile': profile,
    }
    return render(request, 'rental_app/user/profile.html', context)

@staff_member_required
def car_list(request):
    cars = Car.objects.all()
    return render(request, 'rental_app/admin/car_list.html', {'cars': cars})

@staff_member_required
def car_create(request):
    if request.method == 'POST':
        form = CarForm(request.POST, request.FILES)
        if form.is_valid():
            form.save()
            return redirect('car_list')
    else:
        form = CarForm()
    return render(request, 'rental_app/admin/car_form.html', {'form': form})

@staff_member_required
def car_update(request, car_id):
    car = get_object_or_404(Car, id=car_id)
    if request.method == 'POST':
        form = CarForm(request.POST, request.FILES, instance=car)
        if form.is_valid():
            form.save()
            return redirect('car_list')
    else:
        form = CarForm(instance=car)
    return render(request, 'rental_app/admin/car_form.html', {'form': form})

@staff_member_required
def car_delete(request, car_id):
    car = get_object_or_404(Car, id=car_id)
    car.delete()
    return redirect('car_list')

@staff_member_required
def manage_bookings(request):
    bookings = Booking.objects.all()
    return render(request, 'rental_app/admin/manage_bookings.html', {'bookings': bookings})

@staff_member_required
def update_booking_status(request, booking_id, status):
    booking = Booking.objects.get(id=booking_id)
    booking.status = status
    booking.save()
    return redirect('manage_bookings')

@staff_member_required
def manage_testimonials(request):
    testimonials = Testimonial.objects.all()
    return render(request, 'rental_app/admin/manage_testimonials.html', {'testimonials': testimonials})

@staff_member_required
def toggle_testimonial_status(request, testimonial_id):
    testimonial = get_object_or_404(Testimonial, id=testimonial_id)
    testimonial.is_active = not testimonial.is_active
    testimonial.save()
    return redirect('manage_testimonials')

@staff_member_required
def delete_testimonial(request, testimonial_id):
    testimonial = get_object_or_404(Testimonial, id=testimonial_id)
    testimonial.delete()
    return redirect('manage_testimonials')

@staff_member_required
def manage_users(request):
    users = User.objects.filter(is_staff=False) 
    return render(request, 'rental_app/admin/manage_users.html', {'users': users})

@staff_member_required
def manage_subscribers(request):
    users = User.objects.filter(is_staff=False) 
    return render(request, 'rental_app/admin/manage_subscribers.html', {'users': users})

@staff_member_required
def manage_queries(request):
    queries = Query.objects.all().order_by('-created_at')
    return render(request, 'rental_app/admin/manage_queries.html', {'queries': queries})


@staff_member_required
def update_contact_info(request):
    contact_info, _ = ContactInfo.objects.get_or_create(id=1)  

    if request.method == 'POST':
        form = ContactInfoForm(request.POST, instance=contact_info)
        if form.is_valid():
            form.save()
            return redirect('update_contact_info')
    else:
        form = ContactInfoForm(instance=contact_info)

    return render(request, 'rental_app/admin/update_contact_info.html', {'form': form})

def contact_us(request):
    contact = ContactInfo.objects.first()
    return render(request, 'rental_app/guest/contact_us.html', {'contact': contact})

@login_required
def booking_history(request):
    bookings = Booking.objects.filter(user=request.user).order_by('-start_date')
    return render(request, 'rental_app/user/booking_history.html', {'bookings': bookings})

@login_required
def view_testimonials(request):
    testimonials = Testimonial.objects.filter(is_active=True).order_by('-created_at')
    return render(request, 'rental_app/user/view_testimonials.html', {'testimonials': testimonials})

@login_required
def add_testimonial(request):
    existing = Testimonial.objects.filter(user=request.user).first()
    if request.method == 'POST':
        form = TestimonialForm(request.POST)
        if form.is_valid():
            testimonial = form.save(commit=False)
            testimonial.user = request.user
            testimonial.rating = request.POST.get('rating') or 5
            testimonial.save()
            messages.success(request, 'Testimonial submitted! Awaiting approval.')
            return redirect('add_testimonial')
    else:
        form = TestimonialForm()

    return render(request, 'rental_app/user/add_testimonials.html', {
        'form': form,
        'user_testimonial': existing,
    })
    
class CustomPasswordChangeView(PasswordChangeView):
    template_name = 'rental_app/admin/password_change.html'
    success_url = reverse_lazy('admin_password_change_done')

    def form_valid(self, form):
        messages.success(self.request, "Your password was changed successfully!")
        return super().form_valid(form)    
    
def submit_query(request):
    if request.method == 'POST':
        form = QueryForm(request.POST)
        if form.is_valid():
            query = form.save(commit=False)
            if request.user.is_authenticated:
                query.user = request.user
            query.save()
            messages.success(request, 'Your message has been sent successfully!')
            return redirect('submit_query')
    else:
        if request.user.is_authenticated:
            initial = {
                'name': request.user.get_full_name() or request.user.username,
                'email': request.user.email,
            }
        else:
            initial = {}
        form = QueryForm(initial=initial)

    return render(request, 'rental_app/user/submit_query.html', {'form': form})    