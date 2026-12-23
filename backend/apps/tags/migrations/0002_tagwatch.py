import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('tags', '0001_initial'),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name='TagWatch',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('tag', models.ForeignKey(
                    on_delete=django.db.models.deletion.CASCADE,
                    related_name='watches',
                    to='tags.tag',
                )),
                ('user', models.ForeignKey(
                    on_delete=django.db.models.deletion.CASCADE,
                    related_name='tag_watches',
                    to=settings.AUTH_USER_MODEL,
                )),
            ],
            options={
                'db_table': 'tags_tagwatch',
                'ordering': ['tag__name'],
            },
        ),
        migrations.AddConstraint(
            model_name='tagwatch',
            constraint=models.UniqueConstraint(fields=['user', 'tag'], name='unique_tag_watch'),
        ),
    ]
