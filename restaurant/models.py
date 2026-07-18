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

    menu_badge = models.CharField('menü etiketi', max_length=100, blank=True)
    menu_title = models.CharField('menü başlığı', max_length=160, blank=True)
    menu_subtitle = models.TextField('menü alt açıklaması', blank=True)
    menu_empty_message = models.CharField(
        'boş menü mesajı', max_length=250, blank=True
    )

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
