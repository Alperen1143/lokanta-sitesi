import re
from datetime import datetime, timedelta
from urllib.parse import urlsplit

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import FileExtensionValidator
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.utils import timezone
from django.utils.text import slugify


def _unique_slug(instance, value):
    normalized_value = value.translate(str.maketrans({'ı': 'i', 'İ': 'I'}))
    base_slug = slugify(normalized_value) or 'kayit'
    slug = base_slug
    suffix = 2
    queryset = instance.__class__.objects.exclude(pk=instance.pk)
    while queryset.filter(slug=slug).exists():
        slug = f'{base_slug}-{suffix}'
        suffix += 1
    return slug


def validate_content_image_size(image):
    try:
        size = image.size
    except (FileNotFoundError, OSError):
        return
    if size > 8 * 1024 * 1024:
        raise ValidationError('Görsel dosyası 8 MB boyutunu aşamaz.')


content_image_validators = (
    FileExtensionValidator(allowed_extensions=('jpg', 'jpeg', 'png', 'webp')),
    validate_content_image_size,
)


class MenuCategory(models.Model):
    name = models.CharField('ad', max_length=120)
    slug = models.SlugField('kısa ad', max_length=140, unique=True, blank=True)
    display_order = models.PositiveIntegerField('gösterim sırası', default=0)
    is_active = models.BooleanField('aktif', default=True)

    class Meta:
        verbose_name = 'menü kategorisi'
        verbose_name_plural = 'menü kategorileri'
        ordering = ('display_order', 'name')

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = _unique_slug(self, self.name)
        super().save(*args, **kwargs)


class MenuItem(models.Model):
    category = models.ForeignKey(
        MenuCategory,
        verbose_name='kategori',
        related_name='items',
        on_delete=models.CASCADE,
    )
    name = models.CharField('ad', max_length=160)
    slug = models.SlugField('kısa ad', max_length=180, unique=True, blank=True)
    description = models.TextField('açıklama', blank=True)
    price = models.DecimalField('fiyat', max_digits=10, decimal_places=2)
    image = models.ImageField(
        'görsel', upload_to='menu/', blank=True, validators=content_image_validators
    )
    image_alt = models.CharField(
        'görsel alternatif metni', max_length=200, blank=True,
        help_text='Boş bırakılırsa yemek adı kullanılır.',
    )
    is_available = models.BooleanField('mevcut', default=True)
    is_featured = models.BooleanField('öne çıkan', default=False)
    display_order = models.PositiveIntegerField('gösterim sırası', default=0)
    created_at = models.DateTimeField('oluşturulma tarihi', auto_now_add=True)
    updated_at = models.DateTimeField('güncellenme tarihi', auto_now=True)

    class Meta:
        verbose_name = 'yemek'
        verbose_name_plural = 'yemekler'
        ordering = ('category__display_order', 'category__name', 'display_order', 'name')

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = _unique_slug(self, self.name)
        super().save(*args, **kwargs)


class RestaurantProfile(models.Model):
    restaurant_name = models.CharField('restoran adı', max_length=160)
    logo = models.ImageField(
        'logo', upload_to='restaurant/logo/', blank=True,
        validators=content_image_validators,
    )
    hero_image = models.ImageField(
        'ana sayfa görseli', upload_to='restaurant/hero/', blank=True,
        validators=content_image_validators,
    )
    hero_image_alt = models.CharField(
        'ana görsel alternatif metni', max_length=200, blank=True,
        help_text='Ana sayfadaki büyük görseli ekran okuyucular için açıklar.',
    )
    short_description = models.TextField('kısa açıklama', blank=True)
    about_text = models.TextField('hakkımızda metni', blank=True)
    history_text = models.TextField('tarihçe metni', blank=True)
    phone = models.CharField('telefon', max_length=30, blank=True)
    whatsapp_phone = models.CharField('WhatsApp telefonu', max_length=30, blank=True)
    email = models.EmailField('e-posta', blank=True)
    address = models.TextField('adres', blank=True)
    working_hours = models.TextField('çalışma saatleri', blank=True)
    instagram_url = models.URLField('Instagram adresi', blank=True)
    facebook_url = models.URLField('Facebook adresi', blank=True)
    map_url = models.URLField('harita adresi', blank=True)
    map_embed_url = models.URLField('harita yerleştirme adresi', blank=True)

    home_badge = models.CharField('ana sayfa etiketi', max_length=100, blank=True)
    home_title = models.CharField('ana sayfa başlığı', max_length=200, blank=True)
    home_description = models.TextField('ana sayfa açıklaması', blank=True)
    home_primary_button_text = models.CharField(
        'ana buton metni', max_length=80, blank=True
    )
    home_secondary_button_text = models.CharField(
        'ikincil buton metni', max_length=80, blank=True
    )
    home_featured_title = models.CharField(
        'öne çıkan yemekler başlığı', max_length=160, blank=True
    )
    home_history_title = models.CharField(
        'kısa tarihçe başlığı', max_length=160, blank=True
    )
    home_history_summary = models.TextField('kısa tarihçe metni', blank=True)
    home_reservation_title = models.CharField(
        'rezervasyon çağrısı başlığı', max_length=160, blank=True
    )
    home_reservation_text = models.TextField('rezervasyon çağrısı metni', blank=True)
    home_contact_title = models.CharField(
        'iletişim bölümü başlığı', max_length=160, blank=True
    )
    home_featured_badge = models.CharField('öne çıkanlar etiketi', max_length=100, blank=True)
    home_featured_button_text = models.CharField('tüm menü butonu', max_length=80, blank=True)
    home_featured_empty_message = models.CharField('öne çıkanlar boş mesajı', max_length=250, blank=True)
    home_history_badge = models.CharField('ana sayfa tarihçe etiketi', max_length=100, blank=True)
    home_history_button_text = models.CharField('ana sayfa tarihçe butonu', max_length=80, blank=True)
    home_hours_title = models.CharField('çalışma saatleri kart başlığı', max_length=100, blank=True)
    home_contact_button_text = models.CharField('iletişim CTA butonu', max_length=80, blank=True)
    home_reservation_button_text = models.CharField('rezervasyon CTA butonu', max_length=80, blank=True)

    menu_badge = models.CharField('menü etiketi', max_length=100, blank=True)
    menu_title = models.CharField('menü başlığı', max_length=160, blank=True)
    menu_subtitle = models.TextField('menü alt açıklaması', blank=True)
    menu_empty_message = models.CharField(
        'boş menü mesajı', max_length=250, blank=True
    )
    menu_category_empty_message = models.CharField('boş kategori mesajı', max_length=250, blank=True)
    menu_featured_badge_text = models.CharField('öne çıkan yemek etiketi', max_length=80, blank=True)

    history_badge = models.CharField('tarihçe etiketi', max_length=100, blank=True)
    history_title = models.CharField('tarihçe başlığı', max_length=160, blank=True)
    history_subtitle = models.TextField('tarihçe alt açıklaması', blank=True)
    history_button_text = models.CharField(
        'tarihçe buton metni', max_length=80, blank=True
    )

    about_badge = models.CharField('hakkımızda etiketi', max_length=100, blank=True)
    about_title = models.CharField('hakkımızda başlığı', max_length=160, blank=True)
    about_subtitle = models.TextField('hakkımızda alt açıklaması', blank=True)
    about_button_text = models.CharField(
        'hakkımızda buton metni', max_length=80, blank=True
    )

    gallery_badge = models.CharField('galeri etiketi', max_length=100, blank=True)
    gallery_title = models.CharField('galeri başlığı', max_length=160, blank=True)
    gallery_subtitle = models.TextField('galeri alt açıklaması', blank=True)
    gallery_empty_message = models.CharField(
        'boş galeri mesajı', max_length=250, blank=True
    )

    contact_badge = models.CharField('iletişim etiketi', max_length=100, blank=True)
    contact_title = models.CharField('iletişim başlığı', max_length=160, blank=True)
    contact_subtitle = models.TextField('iletişim alt açıklaması', blank=True)
    contact_form_title = models.CharField(
        'iletişim formu başlığı', max_length=160, blank=True
    )
    contact_success_message = models.CharField(
        'iletişim başarı mesajı', max_length=250, blank=True
    )
    contact_details_badge = models.CharField('iletişim bilgileri etiketi', max_length=100, blank=True)
    contact_map_title = models.CharField('harita başlığı', max_length=160, blank=True)
    contact_map_button_text = models.CharField('harita butonu', max_length=80, blank=True)
    contact_form_badge = models.CharField('iletişim form etiketi', max_length=100, blank=True)
    contact_form_help_text = models.TextField('iletişim form açıklaması', blank=True)
    contact_submit_button_text = models.CharField('iletişim gönder butonu', max_length=80, blank=True)

    reservation_badge = models.CharField(
        'rezervasyon etiketi', max_length=100, blank=True
    )
    reservation_title = models.CharField(
        'rezervasyon başlığı', max_length=160, blank=True
    )
    reservation_subtitle = models.TextField('rezervasyon alt açıklaması', blank=True)
    reservation_form_title = models.CharField(
        'rezervasyon formu başlığı', max_length=160, blank=True
    )
    reservation_success_message = models.CharField(
        'rezervasyon başarı mesajı', max_length=250, blank=True
    )
    reservation_form_help_text = models.TextField('rezervasyon form açıklaması', blank=True)
    reservation_disclaimer = models.TextField('rezervasyon uyarısı', blank=True)
    reservation_submit_button_text = models.CharField('rezervasyon gönder butonu', max_length=80, blank=True)

    footer_description = models.TextField('footer açıklaması', blank=True)
    footer_links_title = models.CharField(
        'footer bağlantılar başlığı', max_length=100, blank=True
    )
    footer_contact_title = models.CharField(
        'footer iletişim başlığı', max_length=100, blank=True
    )
    footer_hours_title = models.CharField(
        'footer çalışma saatleri başlığı', max_length=100, blank=True
    )
    footer_copyright_text = models.CharField(
        'footer telif metni', max_length=200, blank=True
    )
    footer_instagram_label = models.CharField('Instagram bağlantı adı', max_length=80, blank=True)
    footer_facebook_label = models.CharField('Facebook bağlantı adı', max_length=80, blank=True)
    footer_robots_label = models.CharField('robots bağlantı adı', max_length=80, blank=True)
    footer_sitemap_label = models.CharField('site haritası bağlantı adı', max_length=80, blank=True)

    phone_label = models.CharField('telefon etiketi', max_length=80, blank=True)
    whatsapp_label = models.CharField('WhatsApp etiketi', max_length=80, blank=True)
    email_label = models.CharField('e-posta etiketi', max_length=80, blank=True)
    address_label = models.CharField('adres etiketi', max_length=80, blank=True)
    working_hours_label = models.CharField('çalışma saatleri etiketi', max_length=80, blank=True)
    phone_empty_message = models.CharField('telefon boş mesajı', max_length=200, blank=True)
    address_empty_message = models.CharField('adres boş mesajı', max_length=200, blank=True)
    email_empty_link_text = models.CharField('e-posta boş bağlantı metni', max_length=120, blank=True)
    working_hours_empty_message = models.CharField('çalışma saatleri boş mesajı', max_length=250, blank=True)

    contact_full_name_label = models.CharField('iletişim ad soyad etiketi', max_length=80, blank=True)
    contact_phone_label = models.CharField('iletişim telefon etiketi', max_length=80, blank=True)
    contact_email_label = models.CharField('iletişim e-posta etiketi', max_length=80, blank=True)
    contact_subject_label = models.CharField('iletişim konu etiketi', max_length=80, blank=True)
    contact_message_label = models.CharField('iletişim mesaj etiketi', max_length=80, blank=True)
    contact_full_name_placeholder = models.CharField('iletişim ad soyad ipucu', max_length=120, blank=True)
    contact_phone_placeholder = models.CharField('iletişim telefon ipucu', max_length=120, blank=True)
    contact_email_placeholder = models.CharField('iletişim e-posta ipucu', max_length=120, blank=True)
    contact_subject_placeholder = models.CharField('iletişim konu ipucu', max_length=120, blank=True)
    contact_message_placeholder = models.CharField('iletişim mesaj ipucu', max_length=160, blank=True)

    reservation_full_name_label = models.CharField('rezervasyon ad soyad etiketi', max_length=80, blank=True)
    reservation_phone_label = models.CharField('rezervasyon telefon etiketi', max_length=80, blank=True)
    reservation_email_label = models.CharField('rezervasyon e-posta etiketi', max_length=80, blank=True)
    reservation_date_label = models.CharField('rezervasyon tarih etiketi', max_length=80, blank=True)
    reservation_time_label = models.CharField('rezervasyon saat etiketi', max_length=80, blank=True)
    reservation_guest_count_label = models.CharField('rezervasyon kişi etiketi', max_length=80, blank=True)
    reservation_note_label = models.CharField('rezervasyon not etiketi', max_length=80, blank=True)
    reservation_full_name_placeholder = models.CharField('rezervasyon ad soyad ipucu', max_length=120, blank=True)
    reservation_phone_placeholder = models.CharField('rezervasyon telefon ipucu', max_length=120, blank=True)
    reservation_email_placeholder = models.CharField('rezervasyon e-posta ipucu', max_length=120, blank=True)
    reservation_note_placeholder = models.CharField('rezervasyon not ipucu', max_length=160, blank=True)
    reservation_email_subject = models.CharField('rezervasyon e-posta konusu', max_length=200, blank=True)
    reservation_email_heading = models.CharField('rezervasyon e-posta başlığı', max_length=200, blank=True)
    reservation_email_intro = models.TextField('rezervasyon e-posta giriş metni', blank=True)
    reservation_email_disclaimer = models.TextField('rezervasyon e-posta uyarısı', blank=True)

    json_ld_description = models.TextField(
        'yapılandırılmış veri işletme açıklaması', blank=True,
        help_text='Arama motorlarına gönderilen işletme açıklamasıdır.',
    )
    home_seo_title = models.CharField('ana sayfa SEO başlığı', max_length=200, blank=True)
    home_meta_description = models.CharField('ana sayfa meta açıklaması', max_length=320, blank=True)
    home_og_title = models.CharField('ana sayfa Open Graph başlığı', max_length=200, blank=True)
    home_og_description = models.CharField('ana sayfa Open Graph açıklaması', max_length=320, blank=True)
    menu_seo_title = models.CharField('menü SEO başlığı', max_length=200, blank=True)
    menu_meta_description = models.CharField('menü meta açıklaması', max_length=320, blank=True)
    menu_og_title = models.CharField('menü Open Graph başlığı', max_length=200, blank=True)
    menu_og_description = models.CharField('menü Open Graph açıklaması', max_length=320, blank=True)
    history_seo_title = models.CharField('tarihçe SEO başlığı', max_length=200, blank=True)
    history_meta_description = models.CharField('tarihçe meta açıklaması', max_length=320, blank=True)
    history_og_title = models.CharField('tarihçe Open Graph başlığı', max_length=200, blank=True)
    history_og_description = models.CharField('tarihçe Open Graph açıklaması', max_length=320, blank=True)
    about_seo_title = models.CharField('hakkımızda SEO başlığı', max_length=200, blank=True)
    about_meta_description = models.CharField('hakkımızda meta açıklaması', max_length=320, blank=True)
    about_og_title = models.CharField('hakkımızda Open Graph başlığı', max_length=200, blank=True)
    about_og_description = models.CharField('hakkımızda Open Graph açıklaması', max_length=320, blank=True)
    gallery_seo_title = models.CharField('galeri SEO başlığı', max_length=200, blank=True)
    gallery_meta_description = models.CharField('galeri meta açıklaması', max_length=320, blank=True)
    gallery_og_title = models.CharField('galeri Open Graph başlığı', max_length=200, blank=True)
    gallery_og_description = models.CharField('galeri Open Graph açıklaması', max_length=320, blank=True)
    contact_seo_title = models.CharField('iletişim SEO başlığı', max_length=200, blank=True)
    contact_meta_description = models.CharField('iletişim meta açıklaması', max_length=320, blank=True)
    contact_og_title = models.CharField('iletişim Open Graph başlığı', max_length=200, blank=True)
    contact_og_description = models.CharField('iletişim Open Graph açıklaması', max_length=320, blank=True)
    reservation_seo_title = models.CharField('rezervasyon SEO başlığı', max_length=200, blank=True)
    reservation_meta_description = models.CharField('rezervasyon meta açıklaması', max_length=320, blank=True)
    reservation_og_title = models.CharField('rezervasyon Open Graph başlığı', max_length=200, blank=True)
    reservation_og_description = models.CharField('rezervasyon Open Graph açıklaması', max_length=320, blank=True)
    updated_at = models.DateTimeField('güncellenme tarihi', auto_now=True)

    class Meta:
        verbose_name = 'restoran profili'
        verbose_name_plural = 'restoran profili'

    def __str__(self):
        return self.restaurant_name

    def clean(self):
        super().clean()
        if RestaurantProfile.objects.exclude(pk=self.pk).exists():
            raise ValidationError('Sistemde yalnızca bir restoran profili bulunabilir.')

        errors = {}
        for field_name in ('map_url', 'map_embed_url'):
            value = getattr(self, field_name)
            if value and not self._is_safe_https_url(value):
                errors[field_name] = 'Harita adresi geçerli bir HTTPS URL olmalıdır.'
        if errors:
            raise ValidationError(errors)

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)

    @property
    def phone_href(self):
        if not self.phone:
            return ''
        prefix = '+' if self.phone.strip().startswith('+') else ''
        return f"tel:{prefix}{re.sub(r'[^0-9]', '', self.phone)}"

    @property
    def whatsapp_href(self):
        digits = re.sub(r'[^0-9]', '', self.whatsapp_phone)
        return f'https://wa.me/{digits}' if digits else ''

    @staticmethod
    def _is_safe_https_url(value):
        try:
            parsed = urlsplit(value)
        except (TypeError, ValueError):
            return False
        return parsed.scheme.lower() == 'https' and bool(parsed.netloc)

    @property
    def safe_map_url(self):
        return self.map_url if self._is_safe_https_url(self.map_url) else ''

    @property
    def safe_map_embed_url(self):
        return self.map_embed_url if self._is_safe_https_url(self.map_embed_url) else ''


def validate_gallery_image_size(image):
    max_size = 5 * 1024 * 1024
    try:
        size = image.size
    except (FileNotFoundError, OSError):
        return
    if size > max_size:
        raise ValidationError('Görsel dosyası 5 MB boyutunu aşamaz.')


class GalleryImage(models.Model):
    class Category(models.TextChoices):
        VENUE = 'venue', 'Mekân'
        FOOD = 'food', 'Yemekler'
        EVENTS = 'events', 'Etkinlikler'
        OTHER = 'other', 'Diğer'

    title = models.CharField('başlık', max_length=160)
    image = models.ImageField(
        'görsel',
        upload_to='gallery/',
        blank=True,
        validators=[
            FileExtensionValidator(allowed_extensions=('jpg', 'jpeg', 'png', 'webp')),
            validate_gallery_image_size,
        ],
        help_text='JPG, JPEG, PNG veya WEBP; en fazla 5 MB.',
    )
    description = models.TextField('açıklama', blank=True)
    alt_text = models.CharField(
        'görsel alternatif metni', max_length=200, blank=True,
        help_text='Boş bırakılırsa galeri başlığı kullanılır.',
    )
    category = models.CharField(
        'kategori', max_length=10, choices=Category.choices, default=Category.OTHER
    )
    display_order = models.PositiveIntegerField('gösterim sırası', default=0)
    is_active = models.BooleanField('aktif', default=True)
    created_at = models.DateTimeField('oluşturulma tarihi', auto_now_add=True)
    updated_at = models.DateTimeField('güncellenme tarihi', auto_now=True)

    class Meta:
        verbose_name = 'galeri görseli'
        verbose_name_plural = 'galeri görselleri'
        ordering = ('display_order', '-created_at')

    def __str__(self):
        return self.title


class NavigationItem(models.Model):
    class Location(models.TextChoices):
        NAVBAR = 'navbar', 'Üst menü'
        FOOTER = 'footer', 'Footer bağlantıları'

    class Route(models.TextChoices):
        HOME = 'home', 'Ana sayfa'
        MENU = 'menu', 'Menü'
        HISTORY = 'history', 'Tarihçe'
        ABOUT = 'about', 'Hakkımızda'
        GALLERY = 'gallery', 'Galeri'
        CONTACT = 'contact', 'İletişim'
        RESERVATION = 'reservation', 'Rezervasyon'

    location = models.CharField('konum', max_length=10, choices=Location.choices)
    route_name = models.CharField('bağlantı hedefi', max_length=20, choices=Route.choices)
    label = models.CharField('görünen bağlantı adı', max_length=80)
    display_order = models.PositiveIntegerField('gösterim sırası', default=0)
    is_active = models.BooleanField('aktif', default=True)
    is_button = models.BooleanField(
        'buton görünümü', default=False,
        help_text='Üst menüde bağlantıyı vurgulu buton olarak gösterir.',
    )

    class Meta:
        verbose_name = 'site bağlantısı'
        verbose_name_plural = 'site bağlantıları'
        ordering = ('location', 'display_order', 'pk')
        constraints = (
            models.UniqueConstraint(
                fields=('location', 'route_name'), name='unique_navigation_route_per_location'
            ),
        )

    def __str__(self):
        return f'{self.get_location_display()} — {self.label}'


class ContactMessage(models.Model):
    full_name = models.CharField('ad soyad', max_length=160)
    phone = models.CharField('telefon', max_length=30, blank=True)
    email = models.EmailField('e-posta', blank=True)
    subject = models.CharField('konu', max_length=200, blank=True)
    message = models.TextField('mesaj')
    is_read = models.BooleanField('okundu', default=False)
    created_at = models.DateTimeField('gönderilme tarihi', auto_now_add=True)

    class Meta:
        verbose_name = 'iletişim mesajı'
        verbose_name_plural = 'iletişim mesajları'
        ordering = ('-created_at',)

    def __str__(self):
        return f'{self.full_name} — {self.subject or "Konusuz"}'


class Reservation(models.Model):
    class Status(models.TextChoices):
        PENDING = 'pending', 'Bekliyor'
        APPROVED = 'approved', 'Onaylandı'
        REJECTED = 'rejected', 'Reddedildi'
        COMPLETED = 'completed', 'Tamamlandı'
        CANCELLED = 'cancelled', 'İptal edildi'

    full_name = models.CharField('ad soyad', max_length=160)
    phone = models.CharField('telefon', max_length=30)
    email = models.EmailField('e-posta', blank=True)
    reservation_date = models.DateField('rezervasyon tarihi')
    reservation_time = models.TimeField('rezervasyon saati')
    guest_count = models.PositiveSmallIntegerField(
        'kişi sayısı', validators=(MinValueValidator(1), MaxValueValidator(20))
    )
    note = models.TextField('not', blank=True)
    status = models.CharField(
        'durum', max_length=12, choices=Status.choices, default=Status.PENDING
    )
    created_at = models.DateTimeField('oluşturulma tarihi', auto_now_add=True)
    updated_at = models.DateTimeField('güncellenme tarihi', auto_now=True)

    class Meta:
        verbose_name = 'rezervasyon'
        verbose_name_plural = 'rezervasyonlar'
        ordering = ('reservation_date', 'reservation_time', 'created_at')

    def __str__(self):
        return f'{self.full_name} — {self.reservation_date} {self.reservation_time:%H:%M}'

    def clean(self):
        super().clean()
        if not self.reservation_date or not self.reservation_time:
            return

        today = timezone.localdate()
        max_days = getattr(settings, 'RESERVATION_MAX_ADVANCE_DAYS', 90)
        if self.reservation_date < today:
            raise ValidationError(
                {'reservation_date': 'Geçmiş bir tarih için rezervasyon yapılamaz.'}
            )
        if self.reservation_date > today + timedelta(days=max_days):
            raise ValidationError(
                {'reservation_date': f'Rezervasyon en fazla {max_days} gün sonrasına yapılabilir.'}
            )

        reservation_datetime = timezone.make_aware(
            datetime.combine(self.reservation_date, self.reservation_time),
            timezone.get_current_timezone(),
        )
        if reservation_datetime <= timezone.localtime():
            raise ValidationError(
                {'reservation_time': 'Geçmiş bir saat için rezervasyon yapılamaz.'}
            )

        capacity = getattr(settings, 'RESERVATION_HOURLY_CAPACITY', 40)
        reserved_guests = (
            Reservation.objects.filter(
                reservation_date=self.reservation_date,
                reservation_time=self.reservation_time,
            )
            .exclude(status__in=(self.Status.REJECTED, self.Status.CANCELLED))
            .exclude(pk=self.pk)
            .aggregate(total=models.Sum('guest_count'))['total']
            or 0
        )
        if reserved_guests + (self.guest_count or 0) > capacity:
            raise ValidationError(
                {'guest_count': 'Bu tarih ve saat için yeterli kapasite bulunmuyor.'}
            )

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)
