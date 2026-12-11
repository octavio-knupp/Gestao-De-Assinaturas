from decimal import Decimal

from django.db import migrations


def seed_catalog(apps, schema_editor):
    plans = apps.get_model("plans", "Plan").objects.using(schema_editor.connection.alias)
    for name, price, limit in (
        ("Bronze", "39.90", 50),
        ("Gold", "79.90", 200),
        ("Black", "149.90", None),
    ):
        if not plans.filter(name__iexact=name).exists():
            plans.create(
                name=name,
                price=Decimal(price),
                max_clients=limit,
                billing_cycle="monthly",
            )


class Migration(migrations.Migration):
    dependencies = [("plans", "0001_initial")]
    operations = [migrations.RunPython(seed_catalog, migrations.RunPython.noop)]
