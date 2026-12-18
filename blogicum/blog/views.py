from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import UserCreationForm
from django.core.paginator import Paginator
from django.db.models import Count
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse_lazy
from django.utils import timezone
from django.views.generic import CreateView

from core.constants import POSTS_BY_PAGE
from .forms import CommentForm, PostForm, ProfileForm
from .models import Category, Comment, Post

User = get_user_model()


def is_post_public(post):
    return (
        post.is_published
        and post.pub_date <= timezone.now()
        and post.category is not None
        and post.category.is_published
    )


def posts_for_public():
    return (
        Post.objects.select_related('author', 'category', 'location')
        .annotate(comment_count=Count('comments'))
        .filter(
            is_published=True,
            pub_date__lte=timezone.now(),
            category__is_published=True,
        )
        .order_by('-pub_date')
    )


def posts_for_profile(user):
    return (
        Post.objects.filter(author=user)
        .select_related('author', 'category', 'location')
        .annotate(comment_count=Count('comments'))
        .order_by('-pub_date')
    )


def paginate_posts(request, posts):
    return Paginator(posts, POSTS_BY_PAGE).get_page(request.GET.get('page'))


def index(request):
    page_obj = paginate_posts(request, posts_for_public())
    return render(request, 'blog/index.html', {'page_obj': page_obj})


def profile(request, username):
    profile_user = get_object_or_404(User, username=username)
    page_obj = paginate_posts(request, posts_for_profile(profile_user))
    return render(request, 'blog/profile.html', {
        'profile': profile_user,
        'page_obj': page_obj,
    })


@login_required
def edit_profile(request):
    form = ProfileForm(request.POST or None, instance=request.user)
    if request.method == 'POST' and form.is_valid():
        updated_user = form.save()
        return redirect('blog:profile', username=updated_user.username)
    return render(request, 'blog/user.html', {'form': form})


def category_posts(request, category_slug):
    category = get_object_or_404(
        Category,
        slug=category_slug,
        is_published=True,
    )
    posts = posts_for_public().filter(category=category)
    page_obj = paginate_posts(request, posts)
    return render(request, 'blog/category.html', {
        'category': category,
        'page_obj': page_obj,
    })


def get_post_for_user(request, post_id):
    post = get_object_or_404(
        Post.objects.select_related('author', 'category', 'location')
        .annotate(comment_count=Count('comments')),
        pk=post_id,
    )
    if not is_post_public(post) and request.user != post.author:
        raise Http404('Публикация не найдена.')
    return post


def post_detail(request, post_id):
    post = get_post_for_user(request, post_id)
    comments = post.comments.select_related('author').order_by('created_at')
    form = CommentForm()
    return render(request, 'blog/detail.html', {
        'post': post,
        'comments': comments,
        'form': form,
        'can_comment': is_post_public(post),
    })


@login_required
def create_post(request):
    form = PostForm(request.POST or None, request.FILES or None)
    if request.method == 'POST' and form.is_valid():
        post = form.save(commit=False)
        post.author = request.user
        post.unpublished_by_admin = False
        post.save()
        return redirect('blog:profile', username=request.user.username)
    return render(request, 'blog/create.html', {'form': form})


@login_required
def edit_post(request, post_id):
    post = get_object_or_404(Post, pk=post_id)
    if request.user != post.author:
        return redirect('blog:post_detail', post_id=post.pk)
    form = PostForm(request.POST or None, request.FILES or None, instance=post)
    if request.method == 'POST' and form.is_valid():
        edited_post = form.save(commit=False)
        # An author may hide or republish their own post, but cannot override
        # an administrator's moderation decision.
        if post.unpublished_by_admin:
            edited_post.is_published = False
            edited_post.unpublished_by_admin = True
        else:
            edited_post.unpublished_by_admin = False
        edited_post.save()
        form.save_m2m()
        return redirect('blog:post_detail', post_id=post.pk)
    return render(request, 'blog/create.html', {'form': form})


@login_required
def delete_post(request, post_id):
    post = get_object_or_404(Post, pk=post_id)
    if request.user != post.author:
        return redirect('blog:post_detail', post_id=post.pk)
    if request.method == 'POST':
        post.delete()
        return redirect('blog:index')
    form = PostForm(instance=post)
    return render(request, 'blog/create.html', {'form': form})


@login_required
def add_comment(request, post_id):
    post = get_post_for_user(request, post_id)
    if not is_post_public(post):
        raise Http404('Нельзя комментировать неопубликованную запись.')
    form = CommentForm(request.POST or None)
    if request.method == 'POST':
        if form.is_valid():
            comment = form.save(commit=False)
            comment.post = post
            comment.author = request.user
            comment.save()
            return redirect('blog:post_detail', post_id=post.pk)
        comments = post.comments.select_related('author').order_by(
            'created_at'
        )
        return render(request, 'blog/detail.html', {
            'post': post,
            'comments': comments,
            'form': form,
            'can_comment': True,
        })
    return redirect('blog:post_detail', post_id=post.pk)


@login_required
def edit_comment(request, post_id, comment_id):
    post = get_post_for_user(request, post_id)
    comment = get_object_or_404(Comment, pk=comment_id, post=post)
    if request.user != comment.author:
        return redirect('blog:post_detail', post_id=post.pk)
    form = CommentForm(request.POST or None, instance=comment)
    if request.method == 'POST' and form.is_valid():
        form.save()
        return redirect('blog:post_detail', post_id=post.pk)
    return render(request, 'blog/comment.html', {
        'post': post,
        'comment': comment,
        'form': form,
    })


@login_required
def delete_comment(request, post_id, comment_id):
    post = get_object_or_404(Post, pk=post_id)
    comment = get_object_or_404(Comment, pk=comment_id, post=post)
    if request.user != comment.author:
        return redirect('blog:post_detail', post_id=post.pk)
    if request.method == 'POST':
        comment.delete()
        return redirect('blog:post_detail', post_id=post.pk)
    # Для подтверждения удаления шаблону нужен только объект комментария.
    return render(request, 'blog/comment.html', {
        'post': post,
        'comment': comment,
    })


class RegistrationView(CreateView):
    form_class = UserCreationForm
    template_name = 'registration/registration_form.html'
    success_url = reverse_lazy('login')
