from django.db import migrations, models


class Migration(migrations.Migration):

    initial = True

    dependencies = [
    ]

    operations = [
        migrations.CreateModel(
            name='Tenant',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('name', models.CharField(max_length=150)),
                ('tenant_type', models.CharField(choices=[('client', 'Client (Owner)'), ('contractor', 'Contractor'), ('consultant', 'Consultant')], max_length=20)),
                ('is_active', models.BooleanField(default=True)),
            ],
        ),
    ]
