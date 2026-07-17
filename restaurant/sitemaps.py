from django.contrib.sitemaps import Sitemap
from django.urls import reverse


class StaticViewSitemap(Sitemap):
    priority = 0.7
    changefreq = 'weekly'

    def items(self):
        return ('home', 'menu', 'history', 'about', 'gallery', 'contact', 'reservation')

    def location(self, item):
        return reverse(f'restaurant:{item}')

    def priority(self, item):
        return 1.0 if item == 'home' else 0.7
