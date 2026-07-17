from django.conf import settings

from .models import RestaurantProfile


def restaurant_profile(request):
    profile = RestaurantProfile.objects.first()
    canonical_url = (
        f'{settings.SITE_URL}{request.path}'
        if settings.SITE_URL
        else request.build_absolute_uri(request.path)
    )
    return {
        'restaurant_profile': profile,
        'canonical_url': canonical_url,
        'site_url': settings.SITE_URL or request.build_absolute_uri('/').rstrip('/'),
        'default_meta_description': (
            profile.short_description
            if profile and profile.short_description
            else 'Geleneksel Türk mutfağından özenle hazırlanmış lezzetler.'
        ),
    }
