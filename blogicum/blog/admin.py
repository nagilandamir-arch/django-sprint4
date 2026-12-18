from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.contrib.auth.models import Group

from .models import Category, Comment, Location, Post, User

admin.site.unregister(User)


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    list_display = (
        'id', 'username', 'email', 'first_name', 'last_name', 'posts_count'
    )
    search_fields = ('username', 'email')
    list_filter = ('username', 'email')
    list_display_links = ('username', 'id')
    fieldsets = (
        (None, {'fields': ('username', 'email', 'password')}),
        ('Личная информация', {'fields': ('first_name', 'last_name')}),
    )

    @admin.display(description='Постов у пользователя')
    def posts_count(self, obj):
        return obj.posts.count()


@admin.register(Post)
class PostAdmin(admin.ModelAdmin):
    search_fields = ('text', 'title')
    list_display = (
        'id', 'title', 'author', 'category', 'pub_date', 'location',
        'is_published', 'created_at',
    )
    list_display_links = ('title',)
    list_editable = ('category', 'location')
    list_filter = ('created_at', 'is_published')
    readonly_fields = ('unpublished_by_admin',)
    empty_value_display = '-пусто-'
    list_per_page = 10
    actions = ('unpublish_selected_posts',)

    @admin.action(description='Снять выбранные публикации с публикации')
    def unpublish_selected_posts(self, request, queryset):
        updated = queryset.update(
            is_published=False,
            unpublished_by_admin=True,
        )
        self.message_user(
            request,
            f'Снято с публикации записей: {updated}.',
        )

    def save_model(self, request, obj, form, change):
        if change:
            previous = Post.objects.only(
                'is_published', 'unpublished_by_admin'
            ).get(pk=obj.pk)
            if obj.is_published:
                obj.unpublished_by_admin = False
            elif previous.is_published:
                obj.unpublished_by_admin = True
            else:
                obj.unpublished_by_admin = previous.unpublished_by_admin
        elif not obj.is_published:
            obj.unpublished_by_admin = True
        super().save_model(request, obj, form, change)


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    search_fields = ('title',)
    list_display = ('pk', 'title', 'description', 'slug', 'is_published')
    list_editable = ('slug', 'is_published')
    list_filter = ('created_at', 'is_published')
    empty_value_display = '-пусто-'


@admin.register(Location)
class LocationAdmin(admin.ModelAdmin):
    search_fields = ('name',)
    list_display = ('pk', 'name', 'is_published', 'created_at')
    list_editable = ('is_published',)
    list_filter = ('created_at', 'is_published')
    empty_value_display = '-пусто-'


@admin.register(Comment)
class CommentAdmin(admin.ModelAdmin):
    list_display = ('id', 'post', 'author', 'text', 'created_at')
    search_fields = ('text', 'author__username')
    list_filter = ('created_at',)


admin.site.unregister(Group)
