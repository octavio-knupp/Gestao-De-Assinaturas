import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("payments", "0002_payment_payment_method_and_more"),
        ("plans", "0002_seed_catalog"),
    ]

    operations = [
        migrations.AddField(
            model_name="payment",
            name="plan",
            field=models.ForeignKey(
                blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, to="plans.plan"
            ),
        ),
        migrations.AlterField(
            model_name="payment",
            name="stripe_checkout_session_id",
            field=models.CharField(blank=True, db_index=True, max_length=255, null=True),
        ),
    ]
