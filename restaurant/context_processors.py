from django.conf import settings
from django.urls import reverse

from .models import NavigationItem, RestaurantProfile
from .site_content import DEFAULT_NAVIGATION, build_site_content


def restaurant_profile(request):
    profile = RestaurantProfile.objects.first()
    site_content = build_site_content(profile)
    canonical_url = (
        f'{settings.SITE_URL}{request.path}'
        if settings.SITE_URL
        else request.build_absolute_uri(request.path)
    )
    navigation = list(
        NavigationItem.objects.filter(is_active=True).order_by(
            'location', 'display_order', 'pk'
        )
    )
    if navigation:
        navigation_data = [
            {
                'location': item.location,
                'route_name': item.route_name,
                'label': item.label,
                'is_button': item.is_button,
                'url': reverse(f'restaurant:{item.route_name}'),
            }
            for item in navigation
        ]
    else:
        navigation_data = [
            {
                'location': location,
                'route_name': route_name,
                'label': label,
                'is_button': is_button,
                'url': reverse(f'restaurant:{route_name}'),
            }
            for location, route_name, label, _order, is_button in DEFAULT_NAVIGATION
        ]
    navbar_items = [item for item in navigation_data if item['location'] == 'navbar']
    footer_items = [item for item in navigation_data if item['location'] == 'footer']

    return {
        'restaurant_profile': profile,
        'site_content': site_content,
        'canonical_url': canonical_url,
        'site_url': settings.SITE_URL or request.build_absolute_uri('/').rstrip('/'),
        'default_meta_description': (
            site_content['home_description']
        ),
        'navbar_items': navbar_items,
        'footer_items': footer_items,
    }
