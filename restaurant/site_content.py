DEFAULT_CONTENT = {
    'restaurant_name': 'Lokanta',
    'home_badge': 'Gelenekten sofranıza',
    'home_title': 'Lokanta',
    'home_description': 'Geleneksel tarifler, mevsimin en taze ürünleri ve samimi bir sofra.',
    'home_primary_button_text': 'Masa Ayırtın',
    'home_secondary_button_text': 'Menüyü İnceleyin',
    'home_featured_title': 'Öne çıkan lezzetler',
    'home_history_title': 'Geçmişten bugüne aynı özen',
    'home_history_summary': 'Küçük bir aile sofrasında başlayan hikâyemiz, nesilden nesile aktarılan tariflerle bugünlere ulaştı.',
    'home_reservation_title': 'Birlikte güzel bir sofra kuralım',
    'home_reservation_text': 'Rezervasyon talebinizi birkaç adımda iletin; onay için sizinle iletişime geçelim.',
    'home_contact_title': 'İletişim',
    'menu_badge': 'Mevsiminde ve özenli',
    'menu_title': 'Menümüz',
    'menu_subtitle': 'Ustalarımızın günlük ve mevsimlik seçkisini keşfedin.',
    'menu_empty_message': 'Menümüz çok yakında burada.',
    'history_badge': 'Geçmişten bugüne',
    'history_title': 'Tarihçemiz',
    'history_subtitle': 'Nesiller boyunca korunan tarifler ve değişmeyen sofra kültürü.',
    'history_text': 'Küçük bir aile sofrasında başlayan hikâyemiz, nesilden nesile aktarılan tariflerle bugünlere ulaştı.',
    'history_button_text': 'Bizi Daha Yakından Tanıyın',
    'about_badge': 'Bizi tanıyın',
    'about_title': 'Hakkımızda',
    'about_subtitle': 'İyi malzeme, doğru teknik ve içten misafirperverlik.',
    'about_text': 'İyi yemeğin iyi malzeme, sabır ve paylaşma kültürüyle başladığına inanıyoruz.',
    'about_button_text': 'Soframıza Katılın',
    'gallery_badge': 'Soframızdan kareler',
    'gallery_title': 'Galeri',
    'gallery_subtitle': 'Mutfağımızdan, mekânımızdan ve etkinliklerimizden seçkiler.',
    'gallery_empty_message': 'Galeri görsellerimiz çok yakında burada.',
    'contact_badge': 'Bize ulaşın',
    'contact_title': 'İletişim',
    'contact_subtitle': 'Sorularınız ve görüşleriniz için buradayız.',
    'contact_form_title': 'Bize Yazın',
    'contact_success_message': 'Mesajınız başarıyla gönderildi. Teşekkür ederiz.',
    'reservation_badge': 'Sofranız hazır',
    'reservation_title': 'Masa Rezervasyonu',
    'reservation_subtitle': 'Talebinizi iletin, uygunluğu kontrol edip onay için sizinle iletişime geçelim.',
    'reservation_form_title': 'Rezervasyon Bilgileri',
    'reservation_success_message': 'Rezervasyon talebiniz alınmıştır, onay için sizinle iletişime geçilecektir.',
    'footer_description': 'Geleneksel tatları özenli bir sofrada buluşturuyoruz.',
    'footer_links_title': 'Bağlantılar',
    'footer_contact_title': 'İletişim',
    'footer_hours_title': 'Çalışma Saatleri',
    'footer_copyright_text': 'Tüm hakları saklıdır.',
}


def build_site_content(profile=None):
    content = DEFAULT_CONTENT.copy()
    if not profile:
        return content

    for key in content:
        value = getattr(profile, key, '')
        if value:
            content[key] = value

    content['restaurant_name'] = profile.restaurant_name or content['restaurant_name']
    content['home_title'] = profile.home_title or profile.restaurant_name or content['home_title']
    content['home_description'] = (
        profile.home_description or profile.short_description or content['home_description']
    )
    content['home_history_summary'] = (
        profile.home_history_summary or profile.history_text or content['home_history_summary']
    )
    content['history_text'] = profile.history_text or content['history_text']
    content['about_text'] = profile.about_text or content['about_text']
    content['footer_description'] = (
        profile.footer_description or profile.short_description or content['footer_description']
    )
    return content
