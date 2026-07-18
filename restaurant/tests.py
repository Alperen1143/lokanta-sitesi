from decimal import Decimal
from datetime import timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from django.contrib import admin
from django.contrib.auth import get_user_model
from django.conf import settings
from django.core import mail
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.test import RequestFactory
from django.http import FileResponse, Http404
from django.urls import reverse
from django.utils import timezone

from .admin import (
    ContactMessageAdmin,
    GalleryImageAdmin,
    MenuCategoryAdmin,
    MenuItemAdmin,
    RestaurantProfileAdmin,
    ReservationAdmin,
)
from .forms import ContactMessageForm, ReservationForm
from .models import (
    ContactMessage,
    GalleryImage,
    MenuCategory,
    MenuItem,
    NavigationItem,
    RestaurantProfile,
    Reservation,
)
from .media_views import serve_media


class PageTests(TestCase):
    pages = {
        'home': 'restaurant/home.html',
        'history': 'restaurant/history.html',
        'about': 'restaurant/about.html',
        'gallery': 'restaurant/gallery.html',
        'contact': 'restaurant/contact.html',
    }

    def test_static_pages_are_available(self):
        for name, template in self.pages.items():
            with self.subTest(page=name):
                response = self.client.get(reverse(f'restaurant:{name}'))
                self.assertEqual(response.status_code, 200)
                self.assertTemplateUsed(response, template)


class MenuModelTests(TestCase):
    def test_slugs_are_generated_and_made_unique(self):
        first_category = MenuCategory.objects.create(name='Sıcak İçecekler')
        second_category = MenuCategory.objects.create(name='Sıcak İçecekler')
        first_item = MenuItem.objects.create(
            category=first_category, name='Türk Kahvesi', price='90.00'
        )
        second_item = MenuItem.objects.create(
            category=first_category, name='Türk Kahvesi', price='95.00'
        )

        self.assertEqual(first_category.slug, 'sicak-icecekler')
        self.assertEqual(second_category.slug, 'sicak-icecekler-2')
        self.assertEqual(first_item.slug, 'turk-kahvesi')
        self.assertEqual(second_item.slug, 'turk-kahvesi-2')

    def test_default_model_ordering(self):
        later = MenuCategory.objects.create(name='Tatlılar', display_order=20)
        earlier = MenuCategory.objects.create(name='Çorbalar', display_order=10)
        MenuItem.objects.create(
            category=later, name='Sütlaç', price='150.00', display_order=1
        )
        MenuItem.objects.create(
            category=earlier, name='Mercimek', price='120.00', display_order=2
        )

        self.assertEqual(list(MenuCategory.objects.all()), [earlier, later])
        self.assertEqual(
            list(MenuItem.objects.values_list('name', flat=True)),
            ['Mercimek', 'Sütlaç'],
        )

    def test_models_are_registered_with_admin_features(self):
        category_admin = admin.site._registry[MenuCategory]
        item_admin = admin.site._registry[MenuItem]

        self.assertIsInstance(category_admin, MenuCategoryAdmin)
        self.assertIsInstance(item_admin, MenuItemAdmin)
        self.assertIn('name', item_admin.search_fields)
        self.assertIn('is_available', item_admin.list_filter)
        self.assertTrue(item_admin.ordering)
        self.assertEqual(item_admin.prepopulated_fields, {'slug': ('name',)})


class MenuViewTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.second_category = MenuCategory.objects.create(
            name='Ana Yemekler', display_order=20
        )
        cls.first_category = MenuCategory.objects.create(
            name='Başlangıçlar', display_order=10
        )
        cls.inactive_category = MenuCategory.objects.create(
            name='Gizli Kategori', display_order=1, is_active=False
        )
        MenuItem.objects.create(
            category=cls.first_category,
            name='Mercimek Çorbası',
            description='Günlük hazırlanır.',
            price=Decimal('1250.50'),
            display_order=2,
        )
        MenuItem.objects.create(
            category=cls.first_category,
            name='Ezogelin Çorbası',
            price=Decimal('110.00'),
            display_order=1,
            is_featured=True,
        )
        MenuItem.objects.create(
            category=cls.first_category,
            name='Mevcut Olmayan Yemek',
            price=Decimal('99.00'),
            is_available=False,
        )
        MenuItem.objects.create(
            category=cls.inactive_category,
            name='Gizli Yemek',
            price=Decimal('80.00'),
        )

    def test_menu_shows_only_active_categories_and_available_items(self):
        response = self.client.get(reverse('restaurant:menu'))

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'restaurant/menu.html')
        self.assertContains(response, 'Başlangıçlar')
        self.assertContains(response, 'Ana Yemekler')
        self.assertNotContains(response, 'Gizli Kategori')
        self.assertNotContains(response, 'Gizli Yemek')
        self.assertNotContains(response, 'Mevcut Olmayan Yemek')

    def test_categories_and_items_use_display_order(self):
        response = self.client.get(reverse('restaurant:menu'))
        categories = list(response.context['categories'])

        self.assertEqual(categories, [self.first_category, self.second_category])
        self.assertEqual(
            [item.name for item in categories[0].available_items],
            ['Ezogelin Çorbası', 'Mercimek Çorbası'],
        )

    def test_price_and_default_image_are_rendered(self):
        response = self.client.get(reverse('restaurant:menu'))

        self.assertContains(response, '1.250,50 ₺')
        self.assertContains(response, '/static/images/menu-default.svg')
        self.assertContains(response, 'row-cols-1 row-cols-sm-2 row-cols-lg-3')


class RestaurantProfileModelTests(TestCase):
    def test_only_one_profile_can_be_saved(self):
        RestaurantProfile.objects.create(restaurant_name='İlk Lokanta')

        with self.assertRaisesMessage(
            ValidationError, 'Sistemde yalnızca bir restoran profili bulunabilir.'
        ):
            RestaurantProfile.objects.create(restaurant_name='İkinci Lokanta')

    def test_existing_profile_can_be_updated(self):
        profile = RestaurantProfile.objects.create(restaurant_name='Eski Ad')
        profile.restaurant_name = 'Yeni Ad'
        profile.save()

        self.assertEqual(RestaurantProfile.objects.get().restaurant_name, 'Yeni Ad')

    def test_phone_links_are_mobile_friendly(self):
        profile = RestaurantProfile(
            restaurant_name='Lokanta',
            phone='+90 (212) 555 44 33',
            whatsapp_phone='+90 532 111 22 33',
        )

        self.assertEqual(profile.phone_href, 'tel:+902125554433')
        self.assertEqual(profile.whatsapp_href, 'https://wa.me/905321112233')

    def test_image_fields_have_separate_upload_locations(self):
        self.assertEqual(
            RestaurantProfile._meta.get_field('logo').upload_to, 'restaurant/logo/'
        )
        self.assertEqual(
            RestaurantProfile._meta.get_field('hero_image').upload_to,
            'restaurant/hero/',
        )


class RestaurantProfileAdminTests(TestCase):
    def test_profile_is_registered_and_second_add_is_disabled(self):
        profile_admin = admin.site._registry[RestaurantProfile]
        self.assertIsInstance(profile_admin, RestaurantProfileAdmin)
        self.assertTrue(profile_admin.has_add_permission(None))

        RestaurantProfile.objects.create(restaurant_name='Yönetilen Lokanta')

        self.assertFalse(profile_admin.has_add_permission(None))
        self.assertIn('updated_at', profile_admin.readonly_fields)

    def test_profile_admin_fieldsets_contain_all_content_sections(self):
        profile_admin = admin.site._registry[RestaurantProfile]
        section_names = [name for name, options in profile_admin.fieldsets]
        all_fields = {
            field
            for _name, options in profile_admin.fieldsets
            for field in options['fields']
        }

        self.assertEqual(
            section_names,
            [
                '1. Genel bilgiler', '2. Ana sayfa', '3. Menü sayfası',
                '4. Tarihçe sayfası', '5. Hakkımızda sayfası',
                '6. Galeri sayfası', '7. İletişim sayfası',
                '8. Rezervasyon sayfası', '9. Footer ve sosyal medya',
                '10. Ortak etiketler ve boş durumlar',
                '11. İletişim formu alanları',
                '12. Rezervasyon formu alanları',
                '13. SEO ve Open Graph',
            ],
        )
        for field in (
            'home_title', 'menu_title', 'history_text', 'about_text',
            'gallery_title', 'contact_success_message',
            'reservation_success_message', 'footer_description',
        ):
            self.assertIn(field, all_fields)


class RestaurantProfilePageTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.profile = RestaurantProfile.objects.create(
            restaurant_name='Deneme Sofrası',
            hero_image='restaurant/hero/hero.jpg',
            short_description='Taze ve yerel lezzetler.',
            about_text='Bizi anlatan özel metin.',
            history_text='1985 yılında başlayan hikâye.',
            phone='+90 (212) 555 44 33',
            whatsapp_phone='+90 532 111 22 33',
            email='merhaba@example.com',
            address='Örnek Mahallesi\nİstanbul',
            working_hours='Her gün 10.00–22.00',
            instagram_url='https://instagram.com/denemesofrasi',
            map_url='https://maps.example.com/location',
            map_embed_url='https://maps.example.com/embed',
        )

    def test_context_processor_makes_profile_available(self):
        response = self.client.get(reverse('restaurant:menu'))

        self.assertEqual(response.context['restaurant_profile'], self.profile)
        self.assertContains(response, 'Deneme Sofrası')

    def test_home_uses_profile_and_hero_image(self):
        response = self.client.get(reverse('restaurant:home'))

        self.assertContains(response, 'Deneme Sofrası')
        self.assertContains(response, 'Taze ve yerel lezzetler.')
        self.assertContains(response, '/media/restaurant/hero/hero.jpg')

    def test_about_and_history_use_profile_content(self):
        about = self.client.get(reverse('restaurant:about'))
        history = self.client.get(reverse('restaurant:history'))

        self.assertContains(about, 'Bizi anlatan özel metin.')
        self.assertContains(history, '1985 yılında başlayan hikâye.')

    def test_contact_renders_contact_links_and_safe_external_links(self):
        response = self.client.get(reverse('restaurant:contact'))

        self.assertContains(response, 'tel:+902125554433')
        self.assertContains(response, 'https://wa.me/905321112233')
        self.assertContains(response, 'mailto:merhaba@example.com')
        self.assertContains(response, 'Her gün 10.00–22.00')
        self.assertContains(response, 'https://maps.example.com/embed')
        self.assertContains(response, 'Google Haritalar&#x27;da Aç', html=False)
        self.assertContains(response, 'class="w-100 h-100 border-0"')
        self.assertContains(response, 'target="_blank" rel="noopener noreferrer"')

    def test_footer_address_links_to_google_maps(self):
        response = self.client.get(reverse('restaurant:home'))

        self.assertContains(
            response,
            'href="https://maps.example.com/location" target="_blank" '
            'rel="noopener noreferrer" aria-label="Adresi Google Haritalar',
        )

    def test_map_section_is_hidden_when_both_urls_are_empty(self):
        RestaurantProfile.objects.filter(pk=self.profile.pk).update(
            map_url='', map_embed_url=''
        )

        response = self.client.get(reverse('restaurant:contact'))

        self.assertNotContains(response, '<iframe')
        self.assertNotContains(response, "Google Haritalar'da Aç")

    def test_unsafe_map_urls_are_rejected_and_not_rendered(self):
        self.profile.map_url = 'http://maps.example.com/location'
        self.profile.map_embed_url = 'javascript:alert(1)'

        with self.assertRaises(ValidationError) as error:
            self.profile.full_clean()
        self.assertIn('map_url', error.exception.message_dict)
        self.assertIn('map_embed_url', error.exception.message_dict)

        RestaurantProfile.objects.filter(pk=self.profile.pk).update(
            map_url='http://maps.example.com/location',
            map_embed_url='http://maps.example.com/embed',
        )
        response = self.client.get(reverse('restaurant:contact'))
        self.assertNotContains(response, '<iframe')
        self.assertNotContains(response, 'http://maps.example.com/location')


class ExtendedManagedContentTests(TestCase):
    def setUp(self):
        self.profile = RestaurantProfile.objects.create(
            restaurant_name='İçerik Lokantası',
            home_featured_badge='Yönetilen Şef Etiketi',
            home_featured_button_text='Yönetilen Menü Butonu',
            home_featured_empty_message='Yönetilen Boş Lezzet Mesajı',
            contact_details_badge='Yönetilen Bilgi Etiketi',
            contact_map_title='Yönetilen Harita Başlığı',
            contact_form_help_text='Yönetilen iletişim yardımı.',
            contact_submit_button_text='Yönetilen Mesaj Butonu',
            reservation_form_help_text='Yönetilen rezervasyon yardımı.',
            reservation_disclaimer='Yönetilen rezervasyon uyarısı.',
            reservation_submit_button_text='Yönetilen Rezervasyon Butonu',
            contact_full_name_label='Yönetilen Ad Etiketi',
            contact_full_name_placeholder='Yönetilen ad ipucu',
            menu_seo_title='Yönetilen Menü SEO',
            menu_meta_description='Yönetilen menü meta açıklaması.',
            menu_og_title='Yönetilen Menü OG',
            menu_og_description='Yönetilen menü OG açıklaması.',
            json_ld_description='Yönetilen JSON-LD açıklaması.',
        )

    def test_extended_page_and_form_content_comes_from_profile(self):
        home = self.client.get(reverse('restaurant:home'))
        contact = self.client.get(reverse('restaurant:contact'))
        reservation = self.client.get(reverse('restaurant:reservation'))

        self.assertContains(home, 'Yönetilen Şef Etiketi')
        self.assertContains(home, 'Yönetilen Menü Butonu')
        self.assertContains(contact, 'Yönetilen Bilgi Etiketi')
        self.assertContains(contact, 'Yönetilen iletişim yardımı.')
        self.assertContains(contact, 'Yönetilen Mesaj Butonu')
        self.assertContains(contact, 'Yönetilen Ad Etiketi')
        self.assertContains(contact, 'placeholder="Yönetilen ad ipucu"')
        self.assertContains(reservation, 'Yönetilen rezervasyon yardımı.')
        self.assertContains(reservation, 'Yönetilen rezervasyon uyarısı.')
        self.assertContains(reservation, 'Yönetilen Rezervasyon Butonu')

    def test_seo_open_graph_and_json_ld_are_independently_managed(self):
        response = self.client.get(reverse('restaurant:menu'))

        self.assertContains(response, '<title>Yönetilen Menü SEO | İçerik Lokantası</title>', html=True)
        self.assertContains(response, 'content="Yönetilen menü meta açıklaması."')
        self.assertContains(response, 'content="Yönetilen Menü OG | İçerik Lokantası"')
        self.assertContains(response, 'content="Yönetilen menü OG açıklaması."')
        self.assertContains(response, 'Yönetilen JSON\\u002DLD açıklaması.')

    def test_navigation_labels_come_from_database(self):
        NavigationItem.objects.update_or_create(
            location=NavigationItem.Location.NAVBAR,
            route_name=NavigationItem.Route.HOME,
            defaults={'label': 'Yönetilen Ana Bağlantı'},
        )
        NavigationItem.objects.update_or_create(
            location=NavigationItem.Location.FOOTER,
            route_name=NavigationItem.Route.MENU,
            defaults={'label': 'Yönetilen Footer Menüsü'},
        )

        response = self.client.get(reverse('restaurant:home'))

        self.assertContains(response, 'Yönetilen Ana Bağlantı')
        self.assertContains(response, 'Yönetilen Footer Menüsü')

    def test_blank_extended_fields_use_central_fallbacks(self):
        RestaurantProfile.objects.filter(pk=self.profile.pk).update(
            home_featured_badge='', contact_submit_button_text='', menu_seo_title=''
        )

        self.assertContains(self.client.get(reverse('restaurant:home')), 'Şefin seçimi')
        self.assertContains(self.client.get(reverse('restaurant:contact')), 'Mesaj Gönder')
        self.assertContains(self.client.get(reverse('restaurant:menu')), '<title>Menümüz')


class RestaurantProfileFallbackTests(TestCase):
    def test_pages_work_without_a_profile_and_use_defaults(self):
        expected = {
            'home': 'Gelenekten sofranıza',
            'menu': 'Mevsiminde ve özenli',
            'history': 'Geçmişten bugüne',
            'about': 'Bizi tanıyın',
            'gallery': 'Soframızdan kareler',
            'contact': 'Bize ulaşın',
            'reservation': 'Sofranız hazır',
        }
        for page, fallback_text in expected.items():
            with self.subTest(page=page):
                response = self.client.get(reverse(f'restaurant:{page}'))
                self.assertEqual(response.status_code, 200)
                self.assertContains(response, 'Lokanta')
                self.assertContains(response, fallback_text)


class ManagedSiteContentTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.profile = RestaurantProfile.objects.create(
            restaurant_name='Yönetilebilir Lokanta',
            phone='0212 000 11 22',
            address='Yönetilebilir Adres',
            working_hours='Yönetilebilir Saatler',
            home_badge='Özel Ana Etiket',
            home_title='Özel Ana Başlık',
            home_description='Özel Ana Açıklama',
            home_primary_button_text='Özel Ana Buton',
            home_secondary_button_text='Özel İkinci Buton',
            home_featured_title='Özel Yemek Başlığı',
            home_history_title='Özel Kısa Tarihçe Başlığı',
            home_history_summary='Özel Kısa Tarihçe Metni',
            home_reservation_title='Özel CTA Başlığı',
            home_reservation_text='Özel CTA Metni',
            home_contact_title='Özel Ana İletişim Başlığı',
            menu_badge='Özel Menü Etiketi',
            menu_title='Özel Menü Başlığı',
            menu_subtitle='Özel Menü Alt Metni',
            menu_empty_message='Özel Boş Menü Mesajı',
            history_badge='Özel Tarihçe Etiketi',
            history_title='Özel Tarihçe Başlığı',
            history_subtitle='Özel Tarihçe Alt Metni',
            history_text='Özel Uzun Tarihçe Metni',
            history_button_text='Özel Tarihçe Butonu',
            about_badge='Özel Hakkımızda Etiketi',
            about_title='Özel Hakkımızda Başlığı',
            about_subtitle='Özel Hakkımızda Alt Metni',
            about_text='Özel Hakkımızda Metni',
            about_button_text='Özel Hakkımızda Butonu',
            gallery_badge='Özel Galeri Etiketi',
            gallery_title='Özel Galeri Başlığı',
            gallery_subtitle='Özel Galeri Alt Metni',
            gallery_empty_message='Özel Boş Galeri Mesajı',
            contact_badge='Özel İletişim Etiketi',
            contact_title='Özel İletişim Başlığı',
            contact_subtitle='Özel İletişim Alt Metni',
            contact_form_title='Özel İletişim Formu',
            contact_success_message='Özel iletişim başarı mesajı.',
            reservation_badge='Özel Rezervasyon Etiketi',
            reservation_title='Özel Rezervasyon Başlığı',
            reservation_subtitle='Özel Rezervasyon Alt Metni',
            reservation_form_title='Özel Rezervasyon Formu',
            reservation_success_message='Özel rezervasyon başarı mesajı.',
            footer_description='Özel Footer Açıklaması',
            footer_links_title='Özel Footer Bağlantılar',
            footer_contact_title='Özel Footer İletişim',
            footer_hours_title='Özel Footer Saatler',
            footer_copyright_text='Özel Telif Metni',
        )

    def test_page_specific_and_footer_content_comes_from_profile(self):
        page_expectations = {
            'home': (
                'Özel Ana Etiket', 'Özel Ana Başlık', 'Özel Ana Açıklama',
                'Özel Ana Buton', 'Özel İkinci Buton', 'Özel Yemek Başlığı',
                'Özel Kısa Tarihçe Başlığı', 'Özel Kısa Tarihçe Metni',
                'Özel CTA Başlığı', 'Özel CTA Metni', 'Özel Ana İletişim Başlığı',
            ),
            'menu': ('Özel Menü Etiketi', 'Özel Menü Başlığı', 'Özel Menü Alt Metni', 'Özel Boş Menü Mesajı'),
            'history': ('Özel Tarihçe Etiketi', 'Özel Tarihçe Başlığı', 'Özel Tarihçe Alt Metni', 'Özel Uzun Tarihçe Metni', 'Özel Tarihçe Butonu'),
            'about': ('Özel Hakkımızda Etiketi', 'Özel Hakkımızda Başlığı', 'Özel Hakkımızda Alt Metni', 'Özel Hakkımızda Metni', 'Özel Hakkımızda Butonu'),
            'gallery': ('Özel Galeri Etiketi', 'Özel Galeri Başlığı', 'Özel Galeri Alt Metni', 'Özel Boş Galeri Mesajı'),
            'contact': ('Özel İletişim Etiketi', 'Özel İletişim Başlığı', 'Özel İletişim Alt Metni', 'Özel İletişim Formu'),
            'reservation': ('Özel Rezervasyon Etiketi', 'Özel Rezervasyon Başlığı', 'Özel Rezervasyon Alt Metni', 'Özel Rezervasyon Formu'),
        }
        for page, texts in page_expectations.items():
            with self.subTest(page=page):
                response = self.client.get(reverse(f'restaurant:{page}'))
                self.assertEqual(response.status_code, 200)
                for text in texts:
                    self.assertContains(response, text)
                self.assertContains(response, 'Özel Footer Açıklaması')
                self.assertContains(response, 'Özel Footer Bağlantılar')
                self.assertContains(response, 'Özel Footer İletişim')
                self.assertContains(response, 'Özel Footer Saatler')
                self.assertContains(response, 'Özel Telif Metni')

    def test_custom_contact_success_message_is_used(self):
        response = self.client.post(
            reverse('restaurant:contact'),
            {
                'full_name': 'İçerik Testi', 'phone': '555',
                'email': '', 'subject': '', 'message': 'Merhaba', 'website': '',
            },
        )
        self.assertRedirects(
            response, reverse('restaurant:contact'), fetch_redirect_response=False
        )
        self.assertContains(
            self.client.get(reverse('restaurant:contact')),
            'Özel iletişim başarı mesajı.',
        )

    def test_custom_reservation_success_message_is_used(self):
        response = self.client.post(
            reverse('restaurant:reservation'),
            {
                'full_name': 'İçerik Testi', 'phone': '555', 'email': '',
                'reservation_date': (timezone.localdate() + timedelta(days=2)).isoformat(),
                'reservation_time': '19:00', 'guest_count': 2,
                'note': '', 'website': '',
            },
        )
        self.assertRedirects(
            response, reverse('restaurant:reservation'), fetch_redirect_response=False
        )
        self.assertContains(
            self.client.get(reverse('restaurant:reservation')),
            'Özel rezervasyon başarı mesajı.',
        )


class GalleryImageModelTests(TestCase):
    def test_category_choices_and_default_ordering(self):
        older = GalleryImage.objects.create(
            title='Salon', category=GalleryImage.Category.VENUE, display_order=2
        )
        newer = GalleryImage.objects.create(
            title='Masa', category=GalleryImage.Category.FOOD, display_order=1
        )

        self.assertEqual(GalleryImage.Category.VENUE.label, 'Mekân')
        self.assertEqual(GalleryImage.Category.FOOD.label, 'Yemekler')
        self.assertEqual(GalleryImage.Category.EVENTS.label, 'Etkinlikler')
        self.assertEqual(GalleryImage.Category.OTHER.label, 'Diğer')
        self.assertEqual(list(GalleryImage.objects.all()), [newer, older])

    def test_same_display_order_uses_newest_first(self):
        first = GalleryImage.objects.create(title='İlk', display_order=1)
        second = GalleryImage.objects.create(title='İkinci', display_order=1)

        self.assertEqual(list(GalleryImage.objects.all()), [second, first])

    def test_description_and_image_can_be_blank(self):
        gallery_image = GalleryImage.objects.create(title='Görselsiz')

        self.assertEqual(gallery_image.description, '')
        self.assertFalse(gallery_image.image)

    def test_invalid_extension_is_rejected(self):
        field = GalleryImage._meta.get_field('image')
        invalid_file = SimpleUploadedFile('zararli.exe', b'not-an-image')

        with self.assertRaises(ValidationError):
            field.run_validators(invalid_file)

    def test_file_larger_than_five_mb_is_rejected(self):
        field = GalleryImage._meta.get_field('image')
        large_file = SimpleUploadedFile('buyuk.jpg', b'x' * (5 * 1024 * 1024 + 1))

        with self.assertRaisesMessage(ValidationError, '5 MB'):
            field.run_validators(large_file)


class GalleryImageAdminTests(TestCase):
    def test_gallery_is_registered_with_management_features(self):
        gallery_admin = admin.site._registry[GalleryImage]

        self.assertIsInstance(gallery_admin, GalleryImageAdmin)
        self.assertIn('title', gallery_admin.search_fields)
        self.assertEqual(gallery_admin.list_filter, ('category', 'is_active'))
        self.assertEqual(gallery_admin.ordering, ('display_order', '-created_at'))
        self.assertIn('thumbnail', gallery_admin.list_display)

    def test_thumbnail_handles_missing_image(self):
        gallery_admin = admin.site._registry[GalleryImage]
        gallery_image = GalleryImage(title='Görselsiz')

        self.assertEqual(gallery_admin.thumbnail(gallery_image), '—')
        self.assertEqual(gallery_admin.image_preview(gallery_image), 'Görsel yüklenmemiş.')


class GalleryViewTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.later = GalleryImage.objects.create(
            title='Mekân Görseli',
            image='gallery/mekan.jpg',
            category=GalleryImage.Category.VENUE,
            display_order=20,
        )
        cls.first = GalleryImage.objects.create(
            title='Yemek Görseli',
            image='gallery/yemek.jpg',
            description='Özel sunum.',
            category=GalleryImage.Category.FOOD,
            display_order=10,
        )
        cls.missing = GalleryImage.objects.create(
            title='Görselsiz Aktif Kayıt', display_order=15
        )
        cls.inactive = GalleryImage.objects.create(
            title='Gizli Görsel', is_active=False, display_order=1
        )

    def test_gallery_shows_only_active_images_in_display_order(self):
        response = self.client.get(reverse('restaurant:gallery'))

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'restaurant/gallery.html')
        self.assertEqual(
            list(response.context['images']), [self.first, self.missing, self.later]
        )
        self.assertContains(response, 'Yemek Görseli')
        self.assertNotContains(response, 'Gizli Görsel')

    def test_gallery_uses_responsive_grid_and_bootstrap_modal(self):
        response = self.client.get(reverse('restaurant:gallery'))

        self.assertContains(response, 'row-cols-1 row-cols-sm-2 row-cols-lg-3')
        self.assertContains(response, 'data-bs-toggle="modal"')
        self.assertContains(response, f'id="galleryModal{self.first.pk}"')
        self.assertContains(response, '/media/gallery/yemek.jpg', count=2)

    def test_missing_image_uses_fallback_without_error(self):
        response = self.client.get(reverse('restaurant:gallery'))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, '/static/images/gallery-default.svg', count=2)


class EmptyGalleryTests(TestCase):
    def test_empty_gallery_has_a_safe_message(self):
        response = self.client.get(reverse('restaurant:gallery'))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Galeri görsellerimiz çok yakında burada.')


class ContactMessageModelTests(TestCase):
    def test_model_defaults_and_string_representation(self):
        contact_message = ContactMessage.objects.create(
            full_name='Ayşe Yılmaz', message='Bilgi almak istiyorum.'
        )

        self.assertFalse(contact_message.is_read)
        self.assertIsNotNone(contact_message.created_at)
        self.assertEqual(str(contact_message), 'Ayşe Yılmaz — Konusuz')


class ContactMessageFormTests(TestCase):
    def test_full_name_and_message_are_required(self):
        form = ContactMessageForm(data={'phone': '0532 000 00 00'})

        self.assertFalse(form.is_valid())
        self.assertIn('Lütfen adınızı ve soyadınızı girin.', form.errors['full_name'])
        self.assertIn('Lütfen mesajınızı yazın.', form.errors['message'])

    def test_phone_or_email_is_required(self):
        form = ContactMessageForm(data={'full_name': 'Ali Kaya', 'message': 'Merhaba'})

        self.assertFalse(form.is_valid())
        error = 'Telefon veya e-posta alanlarından en az birini doldurun.'
        self.assertIn(error, form.errors['phone'])
        self.assertIn(error, form.errors['email'])

    def test_invalid_email_is_rejected_in_turkish(self):
        form = ContactMessageForm(
            data={'full_name': 'Ali Kaya', 'email': 'gecersiz', 'message': 'Merhaba'}
        )

        self.assertFalse(form.is_valid())
        self.assertIn(
            'Lütfen geçerli bir e-posta adresi girin.', form.errors['email']
        )

    def test_phone_only_and_email_only_are_valid(self):
        phone_form = ContactMessageForm(
            data={'full_name': 'Ali Kaya', 'phone': '0532 000 00 00', 'message': 'Merhaba'}
        )
        email_form = ContactMessageForm(
            data={'full_name': 'Ayşe Kaya', 'email': 'ayse@example.com', 'message': 'Merhaba'}
        )

        self.assertTrue(phone_form.is_valid(), phone_form.errors)
        self.assertTrue(email_form.is_valid(), email_form.errors)

    def test_honeypot_rejects_spam(self):
        form = ContactMessageForm(
            data={
                'full_name': 'Spam Bot',
                'email': 'bot@example.com',
                'message': 'Spam',
                'website': 'https://spam.example.com',
            }
        )

        self.assertFalse(form.is_valid())
        self.assertIn('Form gönderilemedi.', form.errors['website'][0])


class ContactMessageAdminTests(TestCase):
    def test_admin_configuration_and_mark_as_read_action(self):
        message = ContactMessage.objects.create(
            full_name='Ziyaretçi', phone='555', subject='Soru', message='Mesaj'
        )
        message_admin = admin.site._registry[ContactMessage]

        self.assertIsInstance(message_admin, ContactMessageAdmin)
        self.assertEqual(message_admin.list_filter, ('is_read', 'created_at'))
        self.assertIn('full_name', message_admin.list_display)
        self.assertIn('is_read', message_admin.list_display)
        self.assertIn('mark_as_read', message_admin.actions)

        message_admin.mark_as_read(None, ContactMessage.objects.filter(pk=message.pk))
        message.refresh_from_db()
        self.assertTrue(message.is_read)


class ContactMessageViewTests(TestCase):
    valid_data = {
        'full_name': 'Elif Demir',
        'phone': '0532 123 45 67',
        'email': 'elif@example.com',
        'subject': 'Bilgi talebi',
        'message': 'Menünüz hakkında bilgi almak istiyorum.',
        'website': '',
    }

    def test_contact_page_renders_form_and_csrf_token(self):
        response = self.client.get(reverse('restaurant:contact'))

        self.assertEqual(response.status_code, 200)
        self.assertIsInstance(response.context['form'], ContactMessageForm)
        self.assertContains(response, 'name="csrfmiddlewaretoken"')
        self.assertContains(response, 'name="website"')

    def test_valid_post_creates_message_uses_prg_and_shows_success(self):
        response = self.client.post(reverse('restaurant:contact'), self.valid_data)

        self.assertRedirects(
            response, reverse('restaurant:contact'), fetch_redirect_response=False
        )
        self.assertEqual(ContactMessage.objects.count(), 1)
        follow_up = self.client.get(reverse('restaurant:contact'))
        self.assertContains(
            follow_up, 'Mesajınız başarıyla gönderildi. Teşekkür ederiz.'
        )

    def test_repeated_identical_post_does_not_create_duplicate(self):
        self.client.post(reverse('restaurant:contact'), self.valid_data)
        self.client.post(reverse('restaurant:contact'), self.valid_data)

        self.assertEqual(ContactMessage.objects.count(), 1)

    def test_invalid_post_shows_errors_below_fields_without_saving(self):
        response = self.client.post(
            reverse('restaurant:contact'), {'full_name': '', 'message': ''}
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'invalid-feedback d-block')
        self.assertContains(response, 'Lütfen adınızı ve soyadınızı girin.')
        self.assertEqual(ContactMessage.objects.count(), 0)

    def test_honeypot_submission_is_not_saved(self):
        spam_data = {**self.valid_data, 'website': 'https://spam.example.com'}
        response = self.client.post(reverse('restaurant:contact'), spam_data)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(ContactMessage.objects.count(), 0)

    def test_visitors_cannot_see_submitted_messages(self):
        ContactMessage.objects.create(
            full_name='Gizli Kişi', phone='555', message='Yalnızca admin görmeli.'
        )

        response = self.client.get(reverse('restaurant:contact'))

        self.assertNotContains(response, 'Yalnızca admin görmeli.')

    def test_post_without_csrf_token_is_rejected(self):
        csrf_client = self.client_class(enforce_csrf_checks=True)
        response = csrf_client.post(reverse('restaurant:contact'), self.valid_data)

        self.assertEqual(response.status_code, 403)
        self.assertEqual(ContactMessage.objects.count(), 0)


class ReservationModelTests(TestCase):
    def reservation_data(self, **overrides):
        data = {
            'full_name': 'Mehmet Yılmaz',
            'phone': '0532 123 45 67',
            'reservation_date': timezone.localdate() + timedelta(days=1),
            'reservation_time': '19:00',
            'guest_count': 4,
        }
        data.update(overrides)
        return data

    def test_default_status_is_pending(self):
        reservation = Reservation.objects.create(**self.reservation_data())

        self.assertEqual(reservation.status, Reservation.Status.PENDING)
        self.assertEqual(reservation.get_status_display(), 'Bekliyor')

    def test_past_date_is_rejected(self):
        with self.assertRaisesMessage(ValidationError, 'Geçmiş bir tarih'):
            Reservation.objects.create(
                **self.reservation_data(
                    reservation_date=timezone.localdate() - timedelta(days=1)
                )
            )

    def test_more_than_ninety_days_is_rejected(self):
        with self.assertRaisesMessage(ValidationError, 'en fazla 90 gün'):
            Reservation.objects.create(
                **self.reservation_data(
                    reservation_date=timezone.localdate() + timedelta(days=91)
                )
            )

    def test_zero_and_twenty_one_guests_are_rejected(self):
        for guest_count in (0, 21):
            with self.subTest(guest_count=guest_count), self.assertRaises(ValidationError):
                Reservation.objects.create(
                    **self.reservation_data(guest_count=guest_count)
                )

    @override_settings(RESERVATION_HOURLY_CAPACITY=40)
    def test_hourly_capacity_overflow_is_rejected(self):
        slot = self.reservation_data(guest_count=20)
        Reservation.objects.create(**slot)
        Reservation.objects.create(**{**slot, 'full_name': 'İkinci Kişi', 'phone': '555'})

        with self.assertRaisesMessage(ValidationError, 'yeterli kapasite'):
            Reservation.objects.create(
                **{**slot, 'full_name': 'Üçüncü Kişi', 'phone': '444', 'guest_count': 1}
            )

    @override_settings(RESERVATION_HOURLY_CAPACITY=40)
    def test_rejected_and_cancelled_reservations_do_not_use_capacity(self):
        slot = self.reservation_data(guest_count=20)
        Reservation.objects.create(**{**slot, 'status': Reservation.Status.REJECTED})
        Reservation.objects.create(**{**slot, 'full_name': 'İptal', 'status': Reservation.Status.CANCELLED})

        valid = Reservation.objects.create(
            **{**slot, 'full_name': 'Yeni Talep', 'phone': '444'}
        )
        self.assertEqual(valid.status, Reservation.Status.PENDING)


class ReservationFormTests(TestCase):
    def valid_data(self, **overrides):
        data = {
            'full_name': 'Selin Kaya',
            'phone': '0533 111 22 33',
            'email': '',
            'reservation_date': (timezone.localdate() + timedelta(days=2)).isoformat(),
            'reservation_time': '20:00',
            'guest_count': 2,
            'note': '',
            'website': '',
        }
        data.update(overrides)
        return data

    def test_valid_reservation_form(self):
        form = ReservationForm(data=self.valid_data())

        self.assertTrue(form.is_valid(), form.errors)

    def test_zero_and_twenty_one_guests_show_errors(self):
        for guest_count in (0, 21):
            with self.subTest(guest_count=guest_count):
                form = ReservationForm(data=self.valid_data(guest_count=guest_count))
                self.assertFalse(form.is_valid())
                self.assertIn('guest_count', form.errors)

    def test_honeypot_is_rejected(self):
        form = ReservationForm(data=self.valid_data(website='https://spam.example'))

        self.assertFalse(form.is_valid())
        self.assertIn('website', form.errors)


class ReservationAdminTests(TestCase):
    def test_admin_configuration_and_status_actions(self):
        reservation = Reservation.objects.create(
            full_name='Admin Test',
            phone='555',
            reservation_date=timezone.localdate() + timedelta(days=1),
            reservation_time='18:00',
            guest_count=2,
        )
        reservation_admin = admin.site._registry[Reservation]
        queryset = Reservation.objects.filter(pk=reservation.pk)

        self.assertIsInstance(reservation_admin, ReservationAdmin)
        self.assertEqual(reservation_admin.list_filter, ('reservation_date', 'status'))
        self.assertEqual(reservation_admin.search_fields, ('full_name', 'phone'))
        self.assertEqual(
            reservation_admin.ordering,
            ('reservation_date', 'reservation_time', 'created_at'),
        )

        for action, status in (
            (reservation_admin.mark_approved, Reservation.Status.APPROVED),
            (reservation_admin.mark_rejected, Reservation.Status.REJECTED),
            (reservation_admin.mark_cancelled, Reservation.Status.CANCELLED),
        ):
            action(None, queryset)
            reservation.refresh_from_db()
            self.assertEqual(reservation.status, status)


class ReservationViewTests(TestCase):
    def valid_data(self, **overrides):
        data = {
            'full_name': 'Deniz Arslan',
            'phone': '0532 987 65 43',
            'email': 'deniz@example.com',
            'reservation_date': (timezone.localdate() + timedelta(days=3)).isoformat(),
            'reservation_time': '19:30',
            'guest_count': 4,
            'note': 'Pencere kenarı mümkünse.',
            'website': '',
        }
        data.update(overrides)
        return data

    def test_page_has_mobile_form_csrf_honeypot_and_min_date(self):
        response = self.client.get(reverse('restaurant:reservation'))

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'restaurant/reservation.html')
        self.assertContains(response, 'name="csrfmiddlewaretoken"')
        self.assertContains(response, 'name="website"')
        self.assertContains(response, f'min="{timezone.localdate().isoformat()}"')
        self.assertContains(response, 'col-md-6')

    def test_valid_post_creates_pending_reservation_and_uses_prg(self):
        response = self.client.post(reverse('restaurant:reservation'), self.valid_data())

        self.assertRedirects(
            response, reverse('restaurant:reservation'), fetch_redirect_response=False
        )
        reservation = Reservation.objects.get()
        self.assertEqual(reservation.status, Reservation.Status.PENDING)
        follow_up = self.client.get(reverse('restaurant:reservation'))
        self.assertContains(
            follow_up,
            'Rezervasyon talebiniz alınmıştır, onay için sizinle iletişime geçilecektir.',
        )
        self.assertNotContains(follow_up, 'rezervasyonunuz onaylandı')

    def test_refresh_or_repeated_post_does_not_create_second_record(self):
        self.client.post(reverse('restaurant:reservation'), self.valid_data())
        self.client.get(reverse('restaurant:reservation'))
        self.client.post(reverse('restaurant:reservation'), self.valid_data())

        self.assertEqual(Reservation.objects.count(), 1)

    @override_settings(RESERVATION_HOURLY_CAPACITY=40)
    def test_capacity_error_is_shown_under_guest_count(self):
        data = self.valid_data()
        Reservation.objects.create(
            full_name='Dolu Masa 1', phone='111',
            reservation_date=data['reservation_date'],
            reservation_time=data['reservation_time'], guest_count=20,
        )
        Reservation.objects.create(
            full_name='Dolu Masa 2', phone='222',
            reservation_date=data['reservation_date'],
            reservation_time=data['reservation_time'], guest_count=20,
        )

        response = self.client.post(reverse('restaurant:reservation'), data)

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Bu tarih ve saat için yeterli kapasite bulunmuyor.')
        self.assertEqual(Reservation.objects.count(), 2)

    def test_honeypot_does_not_save(self):
        response = self.client.post(
            reverse('restaurant:reservation'), self.valid_data(website='spam')
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(Reservation.objects.count(), 0)

    def test_anonymous_and_nonstaff_users_cannot_view_reservation_records(self):
        reservation = Reservation.objects.create(
            full_name='Gizli Rezervasyon', phone='555',
            reservation_date=timezone.localdate() + timedelta(days=1),
            reservation_time='18:30', guest_count=2,
        )
        changelist_url = reverse('admin:restaurant_reservation_changelist')

        anonymous_response = self.client.get(changelist_url)
        self.assertEqual(anonymous_response.status_code, 302)

        user = get_user_model().objects.create_user(username='visitor', password='pass1234')
        self.client.force_login(user)
        nonstaff_response = self.client.get(changelist_url)
        self.assertEqual(nonstaff_response.status_code, 302)
        self.assertEqual(self.client.get(f'/rezervasyon/{reservation.pk}/').status_code, 404)

    def test_post_without_csrf_is_rejected(self):
        csrf_client = self.client_class(enforce_csrf_checks=True)
        response = csrf_client.post(
            reverse('restaurant:reservation'), self.valid_data()
        )

        self.assertEqual(response.status_code, 403)
        self.assertEqual(Reservation.objects.count(), 0)


class SeoAndPublishingTests(TestCase):
    def test_pages_include_canonical_open_graph_and_restaurant_json_ld(self):
        response = self.client.get(reverse('restaurant:home'))

        self.assertContains(response, '<link rel="canonical"', html=False)
        self.assertContains(response, 'property="og:title"')
        self.assertContains(response, 'property="og:description"')
        self.assertContains(response, 'application/ld+json')
        self.assertContains(response, '"@type": "Restaurant"')
        self.assertContains(response, '<meta name="description"')

    def test_sitemap_and_robots_are_public(self):
        sitemap_response = self.client.get(reverse('sitemap'))
        robots_response = self.client.get(reverse('robots_txt'))

        self.assertEqual(sitemap_response.status_code, 200)
        self.assertEqual(sitemap_response['Content-Type'], 'application/xml')
        self.assertContains(sitemap_response, '/menu/')
        self.assertContains(sitemap_response, '/rezervasyon/')
        self.assertEqual(robots_response.status_code, 200)
        self.assertEqual(robots_response['Content-Type'], 'text/plain')
        self.assertContains(robots_response, 'Disallow: /admin/')
        self.assertContains(robots_response, '/sitemap.xml')

    def test_production_static_and_security_configuration_is_present(self):
        self.assertIn(
            'whitenoise.middleware.WhiteNoiseMiddleware', settings.MIDDLEWARE
        )
        self.assertEqual(settings.STATIC_URL, '/static/')
        self.assertTrue(settings.SECURE_CONTENT_TYPE_NOSNIFF)
        self.assertEqual(settings.X_FRAME_OPTIONS, 'DENY')


class QueryEfficiencyTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        category = MenuCategory.objects.create(name='Öne Çıkanlar')
        for index in range(4):
            MenuItem.objects.create(
                category=category,
                name=f'Yemek {index}',
                price='100.00',
                is_featured=True,
                display_order=index,
            )

    def test_home_featured_items_use_three_queries_total(self):
        with self.assertNumQueries(3):
            response = self.client.get(reverse('restaurant:home'))
            self.assertEqual(response.status_code, 200)
            list(response.context['featured_items'])

    def test_menu_uses_prefetch_without_per_item_queries(self):
        with self.assertNumQueries(4):
            response = self.client.get(reverse('restaurant:menu'))
            self.assertEqual(response.status_code, 200)


@override_settings(
    EMAIL_BACKEND='django.core.mail.backends.locmem.EmailBackend',
    DEFAULT_FROM_EMAIL='Lokanta <bildirim@example.com>',
    RESTAURANT_NOTIFICATION_EMAIL='isletme@example.com',
)
class EmailNotificationTests(TestCase):
    def reservation_data(self, **overrides):
        data = {
            'full_name': 'E-posta Testi',
            'phone': '0532 111 22 33',
            'email': 'misafir@example.com',
            'reservation_date': timezone.localdate() + timedelta(days=2),
            'reservation_time': '19:00',
            'guest_count': 3,
            'note': 'Sessiz bir masa rica ederim.',
        }
        data.update(overrides)
        return data

    def test_valid_reservation_sends_owner_and_customer_emails(self):
        with self.captureOnCommitCallbacks(execute=True):
            reservation = Reservation.objects.create(**self.reservation_data())

        self.assertEqual(len(mail.outbox), 2)
        owner_email = next(email for email in mail.outbox if email.to == ['isletme@example.com'])
        customer_email = next(email for email in mail.outbox if email.to == ['misafir@example.com'])
        self.assertIn(f'#{reservation.pk}', owner_email.subject)
        self.assertIn('E-posta Testi', owner_email.body)
        self.assertIn('0532 111 22 33', owner_email.body)
        self.assertIn('3', owner_email.body)
        self.assertEqual(owner_email.alternatives[0].mimetype, 'text/html')
        self.assertIn('talebiniz alındı', customer_email.subject.lower())
        self.assertIn('rezervasyon onayı değildir', customer_email.body.lower())
        self.assertNotIn('rezervasyonunuz onaylandı', customer_email.body.lower())
        self.assertEqual(customer_email.alternatives[0].mimetype, 'text/html')

    def test_reservation_without_email_sends_only_owner_notification(self):
        with self.captureOnCommitCallbacks(execute=True):
            Reservation.objects.create(**self.reservation_data(email=''))

        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].to, ['isletme@example.com'])

    def test_contact_message_sends_owner_notification(self):
        with self.captureOnCommitCallbacks(execute=True):
            message = ContactMessage.objects.create(
                full_name='İletişim Testi',
                phone='0212 555 44 33',
                email='iletisim@example.com',
                subject='Özel <konu>',
                message='Çalışma saatlerinizi öğrenebilir miyim?',
            )

        self.assertEqual(len(mail.outbox), 1)
        email = mail.outbox[0]
        self.assertEqual(email.to, ['isletme@example.com'])
        self.assertIn(f'#{message.pk}', email.subject)
        self.assertNotIn('Özel <konu>', email.subject)
        self.assertIn('İletişim Testi', email.body)
        self.assertIn('Çalışma saatlerinizi', email.body)
        self.assertEqual(email.alternatives[0].mimetype, 'text/html')

    def test_updating_existing_record_does_not_send_again(self):
        with self.captureOnCommitCallbacks(execute=True):
            reservation = Reservation.objects.create(**self.reservation_data())
        self.assertEqual(len(mail.outbox), 2)

        reservation.note = 'Güncellenen not'
        with self.captureOnCommitCallbacks(execute=True) as callbacks:
            reservation.save()

        self.assertEqual(callbacks, [])
        self.assertEqual(len(mail.outbox), 2)

    def test_email_backend_failure_does_not_rollback_record(self):
        with patch(
            'restaurant.email_notifications.EmailMultiAlternatives.send',
            side_effect=RuntimeError('SMTP unavailable'),
        ), self.assertLogs('restaurant.email', level='ERROR'):
            with self.captureOnCommitCallbacks(execute=True):
                reservation = Reservation.objects.create(
                    **self.reservation_data(email='')
                )

        self.assertTrue(Reservation.objects.filter(pk=reservation.pk).exists())


class ProductionMediaViewTests(TestCase):
    def setUp(self):
        self.temp_directory = TemporaryDirectory()
        self.addCleanup(self.temp_directory.cleanup)
        self.root = Path(self.temp_directory.name)
        self.media_root = self.root / 'media'
        self.media_root.mkdir()
        self.request = RequestFactory().get('/media/example.png')

    @override_settings(DEBUG=False)
    def test_valid_media_file_returns_file_response_with_content_type(self):
        image = self.media_root / 'gallery' / 'example.png'
        image.parent.mkdir()
        image.write_bytes(b'fake-png-content')

        with override_settings(MEDIA_ROOT=self.media_root):
            response = serve_media(self.request, 'gallery/example.png')

        self.assertIsInstance(response, FileResponse)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response['Content-Type'], 'image/png')
        self.assertEqual(b''.join(response.streaming_content), b'fake-png-content')

    @override_settings(DEBUG=False)
    def test_missing_media_file_returns_404(self):
        with override_settings(MEDIA_ROOT=self.media_root):
            with self.assertRaises(Http404):
                serve_media(self.request, 'gallery/missing.jpg')

    @override_settings(DEBUG=False)
    def test_parent_directory_traversal_is_rejected(self):
        secret = self.root / 'secret.txt'
        secret.write_text('secret', encoding='utf-8')

        with override_settings(MEDIA_ROOT=self.media_root):
            with self.assertRaises(Http404):
                serve_media(self.request, '../secret.txt')
