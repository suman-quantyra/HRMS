from django.db import migrations, models


def replace_dollar_with_rupee(apps, schema_editor):
    PayrollSettings = apps.get_model("payroll", "PayrollSettings")
    PayrollSettings.objects.using(schema_editor.connection.alias).filter(
        currency_symbol="$"
    ).update(currency_symbol="₹")


class Migration(migrations.Migration):
    dependencies = [("payroll", "0012_alter_allowance_is_active_and_more")]

    operations = [
        migrations.AlterField(
            model_name="payrollsettings",
            name="currency_symbol",
            field=models.CharField(default="₹", max_length=5, null=True),
        ),
        migrations.RunPython(replace_dollar_with_rupee, migrations.RunPython.noop),
    ]