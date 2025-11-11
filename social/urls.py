from django.urls import path
from . import views

urlpatterns = [
    path('', views.FeedView.as_view(), name='feed'),
    path('register/', views.register, name='register'),
    path('users/search/', views.UserSearchView.as_view(), name='user_search'),

    # Посты
    path('post/create/', views.PostCreateView.as_view(), name='post_create'),
    path('post/<int:pk>/edit/', views.PostUpdateView.as_view(), name='post_edit'),
    path('post/<int:pk>/delete/', views.PostDeleteView.as_view(), name='post_delete'),

    # Взаимодействие
    path('post/<int:post_id>/like/', views.like_post, name='like_post'),
    path('post/<int:post_id>/comment/', views.add_comment, name='add_comment'),

    # Профиль и подписки
    path('profile/<str:username>/', views.ProfileView.as_view(), name='profile'),
    path('profile/<str:username>/toggle-follow/', views.toggle_follow, name='toggle_follow'),
    path('profile/<str:username>/friend-request/', views.send_friend_request, name='send_friend_request'),
    path('profile/<str:username>/followers/', views.FollowersView.as_view(), name='followers'),
    path('profile/<str:username>/following/', views.FollowingView.as_view(), name='following'),
    path('messages/', views.inbox, name='inbox'),
    path('messages/<str:username>/', views.conversation, name='conversation'),
    path('notifications/', views.notifications, name='notifications'),
    path('users/search/', views.UserSearchView.as_view(), name='user_search'),
]