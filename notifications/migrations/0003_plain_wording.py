from django.db import migrations

REPLACEMENTS = (
    ('Milestone demo funded', 'Milestone paid'),
    ('recorded demo funding for', 'paid for'),
    (' released in the demo workflow', ' released'),
)


def reword(apps, schema_editor):
    Notification = apps.get_model('notifications', 'Notification')
    for item in Notification.objects.all():
        title, message = item.title, item.message
        for old, new in REPLACEMENTS:
            title, message = title.replace(old, new), message.replace(old, new)
        if (title, message) != (item.title, item.message):
            item.title, item.message = title, message
            item.save(update_fields=('title', 'message'))


class Migration(migrations.Migration):
    dependencies = [('notifications', '0002_reminderdelivery')]
    operations = [migrations.RunPython(reword, migrations.RunPython.noop)]
