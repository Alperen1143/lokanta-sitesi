from django.db import migrations


NAVIGATION_ITEMS = (
    ('navbar', 'home', 'Ana Sayfa', 10, False),
    ('navbar', 'menu', 'Menü', 20, False),
    ('navbar', 'history', 'Tarihçe', 30, False),
    ('navbar', 'about', 'Hakkımızda', 40, False),
    ('navbar', 'gallery', 'Galeri', 50, False),
    ('navbar', 'contact', 'İletişim', 60, False),
    ('navbar', 'reservation', 'Rezervasyon', 70, True),
    ('footer', 'menu', 'Menü', 10, False),
    ('footer', 'gallery', 'Galeri', 20, False),
    ('footer', 'reservation', 'Rezervasyon', 30, False),
)


def populate_content(apps, schema_editor):
    RestaurantProfile = apps.get_model('restaurant', 'RestaurantProfile')
    NavigationItem = apps.get_model('restaurant', 'NavigationItem')

    for location, route_name, label, display_order, is_button in NAVIGATION_ITEMS:
        NavigationItem.objects.get_or_create(
            location=location,
            route_name=route_name,
            defaults={
                'label': label,
                'display_order': display_order,
                'is_active': True,
                'is_button': is_button,
            },
        )

    for profile in RestaurantProfile.objects.all().iterator():
        profile.home_reservation_button_text = (
            profile.home_reservation_button_text or profile.home_primary_button_text
        )
        profile.json_ld_description = (
            profile.json_ld_description
            or profile.short_description
            or profile.home_description
        )
        page_fields = {
            'home': ('home_title', 'home_description'),
            'menu': ('menu_title', 'menu_subtitle'),
            'history': ('history_title', 'history_subtitle'),
            'about': ('about_title', 'about_subtitle'),
            'gallery': ('gallery_title', 'gallery_subtitle'),
            'contact': ('contact_title', 'contact_subtitle'),
            'reservation': ('reservation_title', 'reservation_subtitle'),
        }
        for page, (title_field, description_field) in page_fields.items():
            title = getattr(profile, title_field) or ''
            description = getattr(profile, description_field) or ''
            setattr(profile, f'{page}_seo_title', getattr(profile, f'{page}_seo_title') or title)
            setattr(
                profile,
                f'{page}_meta_description',
                getattr(profile, f'{page}_meta_description') or description,
            )
            setattr(profile, f'{page}_og_title', getattr(profile, f'{page}_og_title') or title)
            setattr(
                profile,
                f'{page}_og_description',
                getattr(profile, f'{page}_og_description') or description,
            )
        profile.save()


class Migration(migrations.Migration):
    dependencies = [('restaurant', '0009_galleryimage_alt_text_menuitem_image_alt_and_more')]

    operations = [migrations.RunPython(populate_content, migrations.RunPython.noop)]
