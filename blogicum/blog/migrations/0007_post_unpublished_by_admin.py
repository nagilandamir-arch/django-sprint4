from django.db import migrations, models


def mark_existing_unpublished_posts_as_admin(apps, schema_editor):
    Post = apps.get_model('blog', 'Post')
    Post.objects.filter(is_published=False).update(unpublished_by_admin=True)


class Migration(migrations.Migration):
    dependencies = [
        ('blog', '0006_post_image_comment'),
    ]

    operations = [
        migrations.AddField(
            model_name='post',
            name='unpublished_by_admin',
            field=models.BooleanField(
                default=False,
                help_text=(
                    'Отмечается автоматически, когда администратор '
                    'снимает пост с публикации.'
                ),
                verbose_name='Снято с публикации администратором',
            ),
        ),
        migrations.RunPython(
            mark_existing_unpublished_posts_as_admin,
            migrations.RunPython.noop,
        ),
    ]
