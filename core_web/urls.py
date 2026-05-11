from django.contrib import admin
from django.urls import path
from downloader_app import views
from django.conf import settings
from django.conf.urls.static import static

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', views.index, name='index'),
    path('api/download/', views.download_video, name='download_video'),
    path('api/progress/', views.get_progress, name='get_progress'),
    path('api/playlist-info/', views.get_playlist_info, name='get_playlist_info'),
    path('api/download_file/<str:download_id>/', views.download_file, name='download_file'),
    path('api/set_folder/', views.set_folder, name='set_folder'),
] + static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)
