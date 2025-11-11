from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.views.generic import ListView, CreateView, UpdateView, DeleteView, DetailView
from django.urls import reverse_lazy
from django.http import JsonResponse
from django.db.models import Q
from django.contrib import messages
from .models import Post, Comment, Like, Follow, Message, Friendship
from .forms import PostForm, CommentForm, RegisterForm
from django.contrib.auth.models import User
from django.contrib.auth import get_user_model

# ========== Регистрация ==========
def register(request):
    if request.method == 'POST':
        form = RegisterForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, 'Аккаунт создан! Теперь вы можете войти.')
            return redirect('login')
    else:
        form = RegisterForm()
    return render(request, 'social/registration/register.html', {'form': form})
class FeedView(LoginRequiredMixin, ListView):
    model = Post
    template_name = 'social/feed.html'
    context_object_name = 'posts'
    paginate_by = 10

    def get_queryset(self):
        user = self.request.user
        return Post.objects.all().select_related('author').prefetch_related('likes', 'comments', 'comments__author')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        # Добавляем количество непрочитанных уведомлений
        if self.request.user.is_authenticated:
            context['unread_notifications_count'] = self.request.user.notifications.filter(is_read=False).count()
        else:
            context['unread_notifications_count'] = 0
        return context
# ========== Лента ==========

# ========== Посты ==========
class PostCreateView(LoginRequiredMixin, CreateView):
    model = Post
    form_class = PostForm
    template_name = 'social/post/create.html'
    success_url = reverse_lazy('feed')

    def form_valid(self, form):
        form.instance.author = self.request.user
        return super().form_valid(form)

class PostUpdateView(LoginRequiredMixin, UserPassesTestMixin, UpdateView):
    model = Post
    form_class = PostForm
    template_name = 'social/post/edit.html'
    success_url = reverse_lazy('feed')

    def test_func(self):
        post = self.get_object()
        return self.request.user == post.author

class PostDeleteView(LoginRequiredMixin, UserPassesTestMixin, DeleteView):
    model = Post
    template_name = 'social/post/confirm_delete.html'
    success_url = reverse_lazy('feed')

    def test_func(self):
        post = self.get_object()
        return self.request.user == post.author

# ========== Комментарии ==========
@login_required
def add_comment(request, post_id):
    post = get_object_or_404(Post, id=post_id)
    if request.method == 'POST':
        form = CommentForm(request.POST)
        if form.is_valid():
            comment = form.save(commit=False)
            comment.post = post
            comment.author = request.user
            comment.save()
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return JsonResponse({
                    'success': True,
                    'author': comment.author.username,
                    'content': comment.content,
                    'created_at': comment.created_at.strftime('%d.%m.%Y %H:%M')
                })
    return redirect('feed')

# ========== Лайки ==========
@login_required
def like_post(request, post_id):
    post = get_object_or_404(Post, id=post_id)
    like, created = Like.objects.get_or_create(post=post, user=request.user)
    if not created:
        like.delete()
        liked = False
    else:
        liked = True
    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        return JsonResponse({
            'liked': liked,
            'count': post.likes.count()
        })
    return redirect('feed')

# ========== Подписки ==========
@login_required
def toggle_follow(request, username):
    target_user = get_object_or_404(User, username=username)
    if request.user == target_user:
        return redirect('profile', username=username)
    follow, created = Follow.objects.get_or_create(
        follower=request.user,
        following=target_user
    )
    if not created:
        follow.delete()
    return redirect('profile', username=username)

# ========== Профиль ==========
class ProfileView(DetailView):
    model = User
    template_name = 'social/profile/detail.html'
    slug_field = 'username'
    slug_url_kwarg = 'username'
    context_object_name = 'profile_user'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        user = self.request.user
        profile_user = self.object
        context['posts'] = profile_user.posts.all()
        context['is_following'] = False
        context['friendship_outgoing'] = None
        context['friendship_incoming'] = None
        context['is_friend'] = False
        if user.is_authenticated and user != profile_user:
            context['is_following'] = Follow.objects.filter(
                follower=user,
                following=profile_user
            ).exists()
            context['friendship_outgoing'] = Friendship.objects.filter(
                from_user=user,
                to_user=profile_user
            ).first()
            context['friendship_incoming'] = Friendship.objects.filter(
                from_user=profile_user,
                to_user=user
            ).first()
            if (
                context['friendship_outgoing'] and context['friendship_outgoing'].status == 'accepted'
            ) or (
                context['friendship_incoming'] and context['friendship_incoming'].status == 'accepted'
            ):
                context['is_friend'] = True
        return context

class UserSearchView(LoginRequiredMixin, ListView):
    model = User
    template_name = 'social/profile/search.html'
    context_object_name = 'results'

    def get_queryset(self):
        query = self.request.GET.get('q', '').strip()
        if not query:
            return self.model.objects.none()
        return self.model.objects.filter(
            username__icontains=query
        ).exclude(pk=self.request.user.pk).order_by('username')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        user = self.request.user
        context['query'] = self.request.GET.get('q', '').strip()
        context['following_ids'] = set(
            Follow.objects.filter(follower=user).values_list('following_id', flat=True)
        )
        context['pending_friend_requests'] = set(
            Friendship.objects.filter(from_user=user, status='pending').values_list('to_user_id', flat=True)
        )
        context['incoming_friend_requests'] = set(
            Friendship.objects.filter(to_user=user, status='pending').values_list('from_user_id', flat=True)
        )
        accepted_from = set(
            Friendship.objects.filter(from_user=user, status='accepted').values_list('to_user_id', flat=True)
        )
        accepted_to = set(
            Friendship.objects.filter(to_user=user, status='accepted').values_list('from_user_id', flat=True)
        )
        context['friend_ids'] = accepted_from.union(accepted_to)
        return context


class FollowersView(DetailView):
    model = User
    template_name = 'social/profile/followers.html'
    slug_field = 'username'
    slug_url_kwarg = 'username'
    context_object_name = 'profile_user'

class FollowingView(DetailView):
    model = User
    template_name = 'social/profile/following.html'
    slug_field = 'username'
    slug_url_kwarg = 'username'
    context_object_name = 'profile_user'




@login_required
def inbox(request):
    """Список всех диалогов пользователя"""
    conversations = User.objects.filter(
        Q(sent_messages__recipient=request.user) |
        Q(received_messages__sender=request.user)
    ).distinct()
    return render(request, 'social/messages/inbox.html', {'conversations': conversations})

@login_required
def conversation(request, username):
    """Переписка с конкретным пользователем"""
    other_user = get_object_or_404(User, username=username)
    messages = Message.objects.filter(
        (Q(sender=request.user) & Q(recipient=other_user)) |
        (Q(sender=other_user) & Q(recipient=request.user))
    ).order_by('timestamp')

    # Отметить сообщения как прочитанные
    Message.objects.filter(sender=other_user, recipient=request.user, is_read=False).update(is_read=True)

    if request.method == 'POST':
        content = request.POST.get('content')
        if content:
            Message.objects.create(
                sender=request.user,
                recipient=other_user,
                content=content
            )
        return redirect('conversation', username=username)

    return render(request, 'social/messages/conversation.html', {
        'other_user': other_user,
        'messages': messages
    })

@login_required
def notifications(request):
    user_notifications = request.user.notifications.all()
    return render(request, 'social/notifications/list.html', {
        'notifications': user_notifications
    })

class NotificationMixin:
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        if self.request.user.is_authenticated:
            context['unread_notifications_count'] = self.request.user.notifications.filter(is_read=False).count()
        else:
            context['unread_notifications_count'] = 0
        return context


@login_required
def send_friend_request(request, username):
    to_user = get_object_or_404(User, username=username)
    if request.user == to_user:
        return redirect('profile', username=username)

    outgoing = Friendship.objects.filter(from_user=request.user, to_user=to_user).first()
    incoming = Friendship.objects.filter(from_user=to_user, to_user=request.user).first()

    if incoming and incoming.status == 'pending':
        incoming.status = 'accepted'
        incoming.save()
        Friendship.objects.update_or_create(
            from_user=request.user,
            to_user=to_user,
            defaults={'status': 'accepted'}
        )
        messages.success(request, 'Заявка в друзья принята.')
    elif outgoing and outgoing.status == 'pending':
        outgoing.delete()
        messages.info(request, 'Заявка в друзья отменена.')
    elif (outgoing and outgoing.status == 'accepted') or (incoming and incoming.status == 'accepted'):
        if outgoing:
            outgoing.delete()
        else:
            Friendship.objects.filter(
                from_user=request.user,
                to_user=to_user,
                status='accepted'
            ).delete()
        if incoming and incoming.status == 'accepted':
            incoming.delete()
        messages.info(request, 'Пользователь удалён из друзей.')
    else:
        Friendship.objects.create(
            from_user=request.user,
            to_user=to_user,
            status='pending'
        )
        messages.success(request, 'Заявка в друзья отправлена.')
    return redirect('profile', username=username)