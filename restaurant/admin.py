from django.contrib import admin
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
        ('Temel bilgiler', {
            'fields': ('restaurant_name', 'logo', 'hero_image', 'short_description'),
        }),
        ('Kurumsal içerik', {'fields': ('about_text', 'history_text')}),
        ('İletişim', {
            'fields': ('phone', 'whatsapp_phone', 'email', 'address', 'working_hours'),
        }),
        ('Sosyal medya ve harita', {
            'fields': ('instagram_url', 'facebook_url', 'map_url', 'map_embed_url'),
        }),
        ('Kayıt bilgisi', {'fields': ('updated_at',)}),
    )
    readonly_fields = ('updated_at',)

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
