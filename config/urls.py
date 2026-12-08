from django.contrib import admin
from django.urls import path
from django.conf import settings
from django.conf.urls.static import static
from passport import views

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', views.index, name='index'),
    path('verify/<str:passport_id>/', views.verify_passport_public, name='verify_public'),
    path('api/state/', views.api_state, name='api_state'),
    path('api/login/', views.api_login, name='api_login'),
    path('api/register/', views.api_register, name='api_register'),
    path('api/oneid/', views.api_oneid_demo, name='api_oneid'),
    path('api/logout/', views.api_logout, name='api_logout'),
    path('api/profile/update/', views.api_update_profile, name='api_update_profile'),
    path('api/achievement/add/', views.api_add_achievement, name='api_add_achievement'),
    path('api/grant/apply/', views.api_apply_grant, name='api_apply_grant'),
    path('api/achievement/verify/', views.api_verify_achievement, name='api_verify_achievement'),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)