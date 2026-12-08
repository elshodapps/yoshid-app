from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import User, Achievement, Grant, GrantApplication


@admin.register(User)
class CustomUserAdmin(UserAdmin):
    list_display = ('username', 'first_name', 'last_name', 'passport_id', 'role', 'category', 'university', 'is_oneid_verified')
    list_filter = ('role', 'category', 'is_oneid_verified', 'region')
    fieldsets = UserAdmin.fieldsets + (
        ('YoshID Ma’lumotlari', {
            'fields': ('role', 'category', 'passport_id', 'pinfl', 'phone', 'university', 'field_of_study', 'region', 'avatar', 'is_oneid_verified')
        }),
    )


@admin.register(Achievement)
class AchievementAdmin(admin.ModelAdmin):
    list_display = ('title', 'user', 'issuer', 'status', 'points', 'created_at')
    list_filter = ('status', 'created_at')
    search_fields = ('title', 'user__username', 'user__first_name', 'issuer')


@admin.register(Grant)
class GrantAdmin(admin.ModelAdmin):
    list_display = ('title', 'tag', 'organization', 'deadline', 'is_active')
    list_filter = ('is_active', 'deadline')


@admin.register(GrantApplication)
class GrantApplicationAdmin(admin.ModelAdmin):
    list_display = ('user', 'grant', 'status', 'score', 'applied_at')
    list_filter = ('status', 'grant')