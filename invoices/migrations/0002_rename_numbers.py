from django.db import migrations, models

import invoices.models


def rename(apps, schema_editor):
    Invoice = apps.get_model('invoices', 'Invoice')
    for invoice in Invoice.objects.filter(number__startswith='DEMO-'):
        invoice.number = 'INV-' + invoice.number[5:]
        invoice.save(update_fields=('number',))


class Migration(migrations.Migration):
    dependencies = [('invoices', '0001_initial')]
    operations = [migrations.RunPython(rename, migrations.RunPython.noop)]
