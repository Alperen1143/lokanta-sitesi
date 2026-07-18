from django.db import migrations


def copy_legacy_content(apps, schema_editor):
    RestaurantProfile = apps.get_model('restaurant', 'RestaurantProfile')
    for profile in RestaurantProfile.objects.all().iterator():
        changed_fields = []
        mappings = (
            ('home_title', profile.restaurant_name),
            ('home_description', profile.short_description),
            ('footer_description', profile.short_description),
            ('home_history_summary', profile.history_text),
        )
        for field_name, legacy_value in mappings:
            if not getattr(profile, field_name) and legacy_value:
                setattr(profile, field_name, legacy_value)
                changed_fields.append(field_name)
        if changed_fields:
            profile.save(update_fields=changed_fields)


class Migration(migrations.Migration):
    dependencies = [('restaurant', '0007_restaurantprofile_about_badge_and_more')]

    operations = [migrations.RunPython(copy_legacy_content, migrations.RunPython.noop)]
