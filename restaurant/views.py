import hashlib
from datetime import timedelta

from django.contrib import messages
from django.db import models, transaction
from django.shortcuts import redirect, render

from django.utils import timezone

from .forms import ContactMessageForm, ReservationForm
from .models import GalleryImage, MenuCategory, MenuItem, Reservation, RestaurantProfile
from .site_content import build_site_content


def home(request):
    featured_items = (
        MenuItem.objects.filter(
            is_available=True, is_featured=True, category__is_active=True
        )
        .select_related('category')
        .order_by('category__display_order', 'display_order', 'name')[:3]
    )
    return render(
        request, 'restaurant/home.html', {'featured_items': featured_items}
    )


def menu(request):
    categories = (
        MenuCategory.objects.filter(is_active=True)
        .prefetch_related(
            models.Prefetch(
                'items',
                queryset=MenuItem.objects.filter(is_available=True).order_by(
                    'display_order', 'name'
                ),
                to_attr='available_items',
            )
        )
        .order_by('display_order', 'name')
    )
    return render(request, 'restaurant/menu.html', {'categories': categories})


def history(request):
    return render(request, 'restaurant/history.html')


def about(request):
    return render(request, 'restaurant/about.html')


def gallery(request):
    images = GalleryImage.objects.filter(is_active=True).order_by(
        'display_order', '-created_at'
    )
    return render(request, 'restaurant/gallery.html', {'images': images})


def contact(request):
    profile = RestaurantProfile.objects.first()
    content = build_site_content(profile)
    if request.method == 'POST':
        form = ContactMessageForm(request.POST, site_content=content)
        if form.is_valid():
            fingerprint_source = '|'.join(
                str(form.cleaned_data.get(field, '')).strip().casefold()
                for field in ('full_name', 'phone', 'email', 'subject', 'message')
            )
            fingerprint = hashlib.sha256(fingerprint_source.encode()).hexdigest()
            if request.session.get('last_contact_fingerprint') != fingerprint:
                form.save()
                request.session['last_contact_fingerprint'] = fingerprint
            messages.success(
                request, content['contact_success_message']
            )
            return redirect('restaurant:contact')
    else:
        form = ContactMessageForm(site_content=content)
    return render(request, 'restaurant/contact.html', {'form': form})


def reservation(request):
    profile = RestaurantProfile.objects.first()
    content = build_site_content(profile)
    if request.method == 'POST':
        form = ReservationForm(request.POST, site_content=content)
        if form.is_valid():
            fingerprint_source = '|'.join(
                str(form.cleaned_data.get(field, '')).strip().casefold()
                for field in (
                    'full_name', 'phone', 'email', 'reservation_date',
                    'reservation_time', 'guest_count', 'note',
                )
            )
            fingerprint = hashlib.sha256(fingerprint_source.encode()).hexdigest()
            duplicate = request.session.get('last_reservation_fingerprint') == fingerprint
            if not duplicate:
                recent_limit = timezone.now() - timedelta(minutes=10)
                duplicate = Reservation.objects.filter(
                    full_name=form.cleaned_data['full_name'],
                    phone=form.cleaned_data['phone'],
                    email=form.cleaned_data.get('email', ''),
                    reservation_date=form.cleaned_data['reservation_date'],
                    reservation_time=form.cleaned_data['reservation_time'],
                    guest_count=form.cleaned_data['guest_count'],
                    note=form.cleaned_data.get('note', ''),
                    created_at__gte=recent_limit,
                ).exists()
            if not duplicate:
                with transaction.atomic():
                    Reservation.objects.select_for_update().filter(
                        reservation_date=form.cleaned_data['reservation_date'],
                        reservation_time=form.cleaned_data['reservation_time'],
                    ).exists()
                    form.save()
                request.session['last_reservation_fingerprint'] = fingerprint
            messages.success(
                request, content['reservation_success_message']
            )
            return redirect('restaurant:reservation')
    else:
        form = ReservationForm(site_content=content)
    return render(request, 'restaurant/reservation.html', {'form': form})
