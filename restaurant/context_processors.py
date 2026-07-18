from django.conf import settings

from .models import RestaurantProfile
from .site_content import build_site_content


def restaurant_profile(request):
    profile = RestaurantProfile.objects.first()
    site_content = build_site_content(profile)
    canonical_url = (
        f'{settings.SITE_URL}{request.path}'
        if settings.SITE_URL
        else request.build_absolute_uri(request.path)
    )
    return {
        'restaurant_profile': profile,
        'site_content': site_content,
        'canonical_url': canonical_url,
        'site_url': settings.SITE_URL or request.build_absolute_uri('/').rstrip('/'),
        'default_meta_description': (
            site_content['home_description']
        ),
    }
