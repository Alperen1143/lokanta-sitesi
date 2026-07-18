from django import forms
from django.contrib import admin
from django.db import models
from django.utils.html import format_html

from .models import (
    ContactMessage,
    GalleryImage,
    MenuCategory,
    MenuItem,
    NavigationItem,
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


@admin.register(NavigationItem)
class NavigationItemAdmin(admin.ModelAdmin):
    list_display = ('label', 'location', 'route_name', 'display_order', 'is_active', 'is_button')
    list_editable = ('display_order', 'is_active')
    list_filter = ('location', 'is_active', 'is_button')
    ordering = ('location', 'display_order')


@admin.register(RestaurantProfile)
class RestaurantProfileAdmin(admin.ModelAdmin):
    content_help_texts = {
        'short_description': 'Ana açıklama, footer açıklaması veya JSON-LD açıklaması boşsa yedek metin olarak kullanılır.',
        'home_primary_button_text': 'Ana sayfanın üst görselindeki rezervasyon butonunu değiştirir.',
        'home_secondary_button_text': 'Ana sayfanın üst görselindeki menü butonunu değiştirir.',
        'home_reservation_button_text': 'Ana sayfanın alt rezervasyon çağrısındaki butonu değiştirir.',
        'contact_map_title': 'İletişim sayfasındaki harita iframe başlığını ve erişilebilir adını değiştirir.',
        'contact_map_button_text': 'İletişim kartındaki harici harita butonunu değiştirir.',
        'json_ld_description': 'Arama motorlarına gönderilen Restaurant JSON-LD açıklamasıdır.',
        'footer_copyright_text': 'Footer alt satırında restoran adı ve yılın ardından gösterilir.',
    }
    fieldsets = (
        ('1. Genel bilgiler', {
            'fields': (
                'restaurant_name', 'logo', 'logo_preview', 'phone', 'whatsapp_phone', 'email',
                'address', 'working_hours', 'map_url', 'map_embed_url',
            ),
        }),
        ('2. Ana sayfa', {
            'fields': (
                'home_badge', 'home_title', 'home_description',
                'home_primary_button_text', 'home_secondary_button_text',
                'hero_image', 'hero_image_preview', 'hero_image_alt',
                'home_featured_badge', 'home_featured_title',
                'home_featured_button_text', 'home_featured_empty_message',
                'home_history_badge', 'home_history_title',
                'home_history_summary', 'home_history_button_text',
                'home_reservation_title', 'home_reservation_text',
                'home_reservation_button_text', 'home_contact_button_text',
                'home_hours_title', 'home_contact_title',
            ),
        }),
        ('3. Menü sayfası', {
            'fields': (
                'menu_badge', 'menu_title', 'menu_subtitle', 'menu_empty_message',
                'menu_category_empty_message', 'menu_featured_badge_text',
            ),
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
                'contact_details_badge', 'contact_map_title', 'contact_map_button_text',
                'contact_form_badge', 'contact_form_title', 'contact_form_help_text',
                'contact_submit_button_text', 'contact_success_message',
            ),
            'classes': ('collapse',),
        }),
        ('8. Rezervasyon sayfası', {
            'fields': (
                'reservation_badge', 'reservation_title', 'reservation_subtitle',
                'reservation_form_title', 'reservation_form_help_text',
                'reservation_disclaimer', 'reservation_submit_button_text',
                'reservation_success_message',
            ),
            'classes': ('collapse',),
        }),
        ('9. Footer ve sosyal medya', {
            'fields': (
                'footer_description', 'footer_links_title', 'footer_contact_title',
                'footer_hours_title', 'footer_copyright_text',
                'instagram_url', 'footer_instagram_label',
                'facebook_url', 'footer_facebook_label',
                'footer_robots_label', 'footer_sitemap_label',
            ),
            'classes': ('collapse',),
        }),
        ('10. Ortak etiketler ve boş durumlar', {
            'fields': (
                'phone_label', 'whatsapp_label', 'email_label', 'address_label',
                'working_hours_label', 'phone_empty_message', 'address_empty_message',
                'email_empty_link_text', 'working_hours_empty_message',
            ),
            'classes': ('collapse',),
        }),
        ('11. İletişim formu alanları', {
            'fields': (
                'contact_full_name_label', 'contact_full_name_placeholder',
                'contact_phone_label', 'contact_phone_placeholder',
                'contact_email_label', 'contact_email_placeholder',
                'contact_subject_label', 'contact_subject_placeholder',
                'contact_message_label', 'contact_message_placeholder',
            ),
            'classes': ('collapse',),
        }),
        ('12. Rezervasyon formu alanları', {
            'fields': (
                'reservation_full_name_label', 'reservation_full_name_placeholder',
                'reservation_phone_label', 'reservation_phone_placeholder',
                'reservation_email_label', 'reservation_email_placeholder',
                'reservation_date_label', 'reservation_time_label',
                'reservation_guest_count_label', 'reservation_note_label',
                'reservation_note_placeholder',
                'reservation_email_subject', 'reservation_email_heading',
                'reservation_email_intro', 'reservation_email_disclaimer',
            ),
            'classes': ('collapse',),
        }),
        ('13. SEO ve Open Graph', {
            'fields': (
                'short_description', 'json_ld_description',
                'home_seo_title', 'home_meta_description', 'home_og_title', 'home_og_description',
                'menu_seo_title', 'menu_meta_description', 'menu_og_title', 'menu_og_description',
                'history_seo_title', 'history_meta_description', 'history_og_title', 'history_og_description',
                'about_seo_title', 'about_meta_description', 'about_og_title', 'about_og_description',
                'gallery_seo_title', 'gallery_meta_description', 'gallery_og_title', 'gallery_og_description',
                'contact_seo_title', 'contact_meta_description', 'contact_og_title', 'contact_og_description',
                'reservation_seo_title', 'reservation_meta_description', 'reservation_og_title', 'reservation_og_description',
                'updated_at',
            ),
            'classes': ('collapse',),
        }),
    )
    readonly_fields = ('logo_preview', 'hero_image_preview', 'updated_at')
    formfield_overrides = {
        models.TextField: {
            'widget': forms.Textarea(attrs={'rows': 5, 'style': 'max-width: 900px;'}),
        },
    }

    def has_add_permission(self, request):
        return not RestaurantProfile.objects.exists()

    def get_form(self, request, obj=None, change=False, **kwargs):
        form = super().get_form(request, obj, change=change, **kwargs)
        for field_name, help_text in self.content_help_texts.items():
            if field_name in form.base_fields:
                form.base_fields[field_name].help_text = help_text
        for field_name, field in form.base_fields.items():
            if field_name.endswith('_seo_title'):
                field.help_text = 'Tarayıcı sekmesi ve arama sonucu başlığıdır; boşsa sayfa başlığı kullanılır.'
            elif field_name.endswith('_meta_description'):
                field.help_text = 'Arama sonucu açıklamasıdır; boşsa sayfa alt açıklaması kullanılır.'
            elif field_name.endswith('_og_title'):
                field.help_text = 'Sosyal medya paylaşım başlığıdır; boşsa SEO başlığı kullanılır.'
            elif field_name.endswith('_og_description'):
                field.help_text = 'Sosyal medya paylaşım açıklamasıdır; boşsa meta açıklaması kullanılır.'
            elif field_name.endswith('_placeholder'):
                field.help_text = 'İlgili form alanının içinde örnek/ipucu olarak görünür.'
        return form

    @admin.display(description='Logo önizlemesi')
    def logo_preview(self, obj):
        if not obj or not obj.logo:
            return 'Logo yüklenmemiş.'
        return format_html(
            '<img src="{}" alt="" style="max-width:180px;max-height:100px;object-fit:contain">',
            obj.logo.url,
        )

    @admin.display(description='Ana görsel önizlemesi')
    def hero_image_preview(self, obj):
        if not obj or not obj.hero_image:
            return 'Ana görsel yüklenmemiş.'
        return format_html(
            '<img src="{}" alt="" style="max-width:420px;max-height:240px;object-fit:contain">',
            obj.hero_image.url,
        )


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
        'title', 'image', 'image_preview', 'alt_text', 'description', 'category',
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
