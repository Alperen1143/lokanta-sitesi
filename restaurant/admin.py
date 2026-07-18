from django import forms
from django.contrib import admin
from django.db import models
from django.utils.html import format_html

from .models import (
    ContactMessage,
    GalleryImage,
    MenuCategory,
    MenuItem,
    RestaurantProfile,
    Reservation,
)


@admin.register(MenuCategory)
class MenuCategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'display_order', 'is_active')
    list_editable = ('display_order', 'is_active')
    list_filter = ('is_active',)
    search_fields = ('name', 'slug')
    ordering = ('display_order', 'name')
    prepopulated_fields = {'slug': ('name',)}


@admin.register(MenuItem)
class MenuItemAdmin(admin.ModelAdmin):
    list_display = (
        'name', 'category', 'price', 'is_available', 'is_featured',
        'display_order', 'updated_at',
    )
    list_editable = ('price', 'is_available', 'is_featured', 'display_order')
    list_filter = ('category', 'is_available', 'is_featured', 'created_at')
    search_fields = ('name', 'slug', 'description', 'category__name')
    ordering = ('category__display_order', 'display_order', 'name')
    prepopulated_fields = {'slug': ('name',)}
    autocomplete_fields = ('category',)
    date_hierarchy = 'created_at'


@admin.register(RestaurantProfile)
class RestaurantProfileAdmin(admin.ModelAdmin):
    fieldsets = (
        ('1. Genel bilgiler', {
            'fields': (
                'restaurant_name', 'logo', 'phone', 'whatsapp_phone', 'email',
                'address', 'working_hours', 'map_url', 'map_embed_url',
            ),
        }),
        ('2. Ana sayfa', {
            'fields': (
                'home_badge', 'home_title', 'home_description',
                'home_primary_button_text', 'home_secondary_button_text',
                'hero_image', 'home_featured_title', 'home_history_title',
                'home_history_summary', 'home_reservation_title',
                'home_reservation_text', 'home_contact_title',
            ),
        }),
        ('3. Menü sayfası', {
            'fields': ('menu_badge', 'menu_title', 'menu_subtitle', 'menu_empty_message'),
            'classes': ('collapse',),
        }),
        ('4. Tarihçe sayfası', {
            'fields': (
                'history_badge', 'history_title', 'history_subtitle',
                'history_text', 'history_button_text',
            ),
            'classes': ('collapse',),
        }),
        ('5. Hakkımızda sayfası', {
            'fields': (
                'about_badge', 'about_title', 'about_subtitle',
                'about_text', 'about_button_text',
            ),
            'classes': ('collapse',),
        }),
        ('6. Galeri sayfası', {
            'fields': (
                'gallery_badge', 'gallery_title', 'gallery_subtitle',
                'gallery_empty_message',
            ),
            'classes': ('collapse',),
        }),
        ('7. İletişim sayfası', {
            'fields': (
                'contact_badge', 'contact_title', 'contact_subtitle',
                'contact_form_title', 'contact_success_message',
            ),
            'classes': ('collapse',),
        }),
        ('8. Rezervasyon sayfası', {
            'fields': (
                'reservation_badge', 'reservation_title', 'reservation_subtitle',
                'reservation_form_title', 'reservation_success_message',
            ),
            'classes': ('collapse',),
        }),
        ('9. Footer ve sosyal medya', {
            'fields': (
                'footer_description', 'footer_links_title', 'footer_contact_title',
                'footer_hours_title', 'footer_copyright_text',
                'instagram_url', 'facebook_url',
            ),
            'classes': ('collapse',),
        }),
        ('10. SEO ve teknik alanlar', {
            'fields': ('short_description', 'updated_at'),
            'classes': ('collapse',),
        }),
    )
    readonly_fields = ('updated_at',)
    formfield_overrides = {
        models.TextField: {
            'widget': forms.Textarea(attrs={'rows': 5, 'style': 'max-width: 900px;'}),
        },
    }

    def has_add_permission(self, request):
        return not RestaurantProfile.objects.exists()


@admin.register(GalleryImage)
class GalleryImageAdmin(admin.ModelAdmin):
    list_display = (
        'thumbnail', 'title', 'category', 'display_order', 'is_active', 'created_at'
    )
    list_editable = ('display_order', 'is_active')
    list_filter = ('category', 'is_active')
    search_fields = ('title', 'description')
    ordering = ('display_order', '-created_at')
    readonly_fields = ('image_preview', 'created_at', 'updated_at')
    fields = (
        'title', 'image', 'image_preview', 'description', 'category',
        'display_order', 'is_active', 'created_at', 'updated_at',
    )

    @admin.display(description='Önizleme')
    def thumbnail(self, obj):
        if not obj.image:
            return '—'
        return format_html(
            '<img src="{}" alt="" style="width:64px;height:48px;object-fit:cover;border-radius:4px">',
            obj.image.url,
        )

    @admin.display(description='Görsel önizlemesi')
    def image_preview(self, obj):
        if not obj.image:
            return 'Görsel yüklenmemiş.'
        return format_html(
            '<img src="{}" alt="{}" style="max-width:420px;max-height:280px;object-fit:contain">',
            obj.image.url,
            obj.title,
        )


@admin.register(ContactMessage)
class ContactMessageAdmin(admin.ModelAdmin):
    list_display = (
        'full_name', 'subject', 'phone', 'email', 'created_at', 'is_read'
    )
    list_filter = ('is_read', 'created_at')
    search_fields = ('full_name', 'subject', 'phone', 'email', 'message')
    ordering = ('-created_at',)
    readonly_fields = ('full_name', 'phone', 'email', 'subject', 'message', 'created_at')
    actions = ('mark_as_read',)

    @admin.action(description='Seçili mesajları okundu olarak işaretle')
    def mark_as_read(self, request, queryset):
        queryset.update(is_read=True)


@admin.register(Reservation)
class ReservationAdmin(admin.ModelAdmin):
    list_display = (
        'full_name', 'phone', 'reservation_date', 'reservation_time',
        'guest_count', 'status', 'created_at',
    )
    list_filter = ('reservation_date', 'status')
    search_fields = ('full_name', 'phone')
    ordering = ('reservation_date', 'reservation_time', 'created_at')
    date_hierarchy = 'reservation_date'
    actions = ('mark_approved', 'mark_rejected', 'mark_cancelled')

    @admin.action(description='Seçili rezervasyonları Onaylandı yap')
    def mark_approved(self, request, queryset):
        queryset.update(status=Reservation.Status.APPROVED)

    @admin.action(description='Seçili rezervasyonları Reddedildi yap')
    def mark_rejected(self, request, queryset):
        queryset.update(status=Reservation.Status.REJECTED)

    @admin.action(description='Seçili rezervasyonları İptal edildi yap')
    def mark_cancelled(self, request, queryset):
        queryset.update(status=Reservation.Status.CANCELLED)
