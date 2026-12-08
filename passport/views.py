import json
from django.shortcuts import render, get_object_or_404
from django.http import JsonResponse
from django.contrib.auth import authenticate, login, logout
from django.views.decorators.csrf import ensure_csrf_cookie
from django.db.models import Sum, Q
from .models import User, Achievement, Grant, GrantApplication


@ensure_csrf_cookie
def index(request):
    return render(request, 'index.html')


def verify_passport_public(request, passport_id):
    # QR-kod skanerlanganda ochiladigan rasmiy tekshiruv sahifasi
    user_obj = get_object_or_404(User, passport_id=passport_id)
    verified_achs = user_obj.achievements.filter(status='verified').order_by('-created_at')
    total_points = verified_achs.aggregate(Sum('points'))['points__sum'] or 0
    return render(request, 'verify_public.html', {
        'person': user_obj,
        'achievements': verified_achs,
        'total_points': total_points,
    })


def api_state(request):
    youth_users = User.objects.filter(role='youth')
    rating_list = []
    for u in youth_users:
        verified_achs = u.achievements.filter(status='verified')
        total_points = verified_achs.aggregate(Sum('points'))['points__sum'] or 0
        first_ach = verified_achs.first()
        rating_list.append({
            'id': u.id,
            'passport_id': u.passport_id,
            'name': u.get_full_name() or u.username,
            'initials': (u.first_name[:1] + u.last_name[:1]).upper() or u.username[:2].upper(),
            'avatar_url': u.avatar.url if u.avatar else None,
            'category': u.category,
            'role': f"{u.field_of_study or 'Mutaxassis'} • {u.university or 'O‘zbekiston'}",
            'region': u.region,
            'points': total_points,
            'highlight': first_ach.title if first_ach else 'Faol ishtirokchi',
            'achievements': [
                {'title': a.title, 'org': a.issuer, 'status': a.status}
                for a in verified_achs
            ]
        })
    rating_list.sort(key=lambda x: x['points'], reverse=True)
    for idx, item in enumerate(rating_list, start=1):
        item['rank'] = idx

    grants_qs = Grant.objects.filter(is_active=True)
    user_applied_ids = set()
    if request.user.is_authenticated:
        user_applied_ids = set(request.user.applications.values_list('grant_id', flat=True))

    grants_list = [
        {
            'id': g.id,
            'tag': g.tag,
            'title': g.title,
            'organization': g.organization,
            'deadline': g.deadline.strftime('%d.%m.%Y'),
            'applied': g.id in user_applied_ids
        }
        for g in grants_qs
    ]

    current_user_data = None
    my_achievements = []
    if request.user.is_authenticated:
        u = request.user
        verified_points = u.achievements.filter(status='verified').aggregate(Sum('points'))['points__sum'] or 0
        current_user_data = {
            'id': u.id,
            'first_name': u.first_name,
            'last_name': u.last_name,
            'name': u.get_full_name() or u.username,
            'initials': (u.first_name[:1] + u.last_name[:1]).upper() or u.username[:2].upper(),
            'role': u.role,
            'category': u.category,
            'passport_id': u.passport_id,
            'pinfl': u.pinfl or 'Kiritilmagan',
            'university': u.university or 'TDIU',
            'field_of_study': u.field_of_study or 'Raqamli iqtisodiyot',
            'region': u.region,
            'points': verified_points,
            'is_oneid_verified': u.is_oneid_verified,
            'avatar_url': u.avatar.url if u.avatar else None,
        }
        my_achievements = [
            {
                'id': a.id,
                'title': a.title,
                'org': a.issuer,
                'docName': a.document.name.split('/')[-1] if a.document else '',
                'docUrl': a.document.url if a.document else None,
                'status': a.status
            }
            for a in u.achievements.order_by('-created_at')
        ]

    pending_queue = []
    if request.user.is_authenticated and request.user.role in ('commission', 'admin'):
        pending_qs = Achievement.objects.filter(status='pending').select_related('user').order_by('-created_at')
        pending_queue = [
            {
                'id': a.id,
                'student': f"{a.user.get_full_name() or a.user.username} ({a.user.passport_id})",
                'title': a.title,
                'org': a.issuer,
                'docName': a.document.name.split('/')[-1] if a.document else '',
                'docUrl': a.document.url if a.document else None,
            }
            for a in pending_qs
        ]

    return JsonResponse({
        'rating': rating_list,
        'grants': grants_list,
        'user': current_user_data,
        'my_achievements': my_achievements,
        'pending_queue': pending_queue
    })


def api_login(request):
    if request.method != 'POST':
        return JsonResponse({'ok': False, 'error': 'Faqat POST'}, status=405)
    data = json.loads(request.body)
    username_or_pinfl = data.get('username', '').strip()
    password = data.get('password', '').strip()

    user_obj = User.objects.filter(Q(username=username_or_pinfl) | Q(pinfl=username_or_pinfl)).first()
    if user_obj:
        user = authenticate(request, username=user_obj.username, password=password)
        if user:
            login(request, user)
            return JsonResponse({'ok': True, 'role': user.role})

    return JsonResponse({'ok': False, 'error': 'Login yoki parol noto‘g‘ri'})


def api_register(request):
    if request.method != 'POST':
        return JsonResponse({'ok': False, 'error': 'Faqat POST'}, status=405)
    data = json.loads(request.body)
    pinfl = data.get('pinfl', '').strip()
    phone = data.get('phone', '').strip()
    password = data.get('password', '').strip()

    if not pinfl or not password:
        return JsonResponse({'ok': False, 'error': 'JSHSHIR va parolni kiriting'})
    if User.objects.filter(Q(username=pinfl) | Q(pinfl=pinfl)).exists():
        return JsonResponse({'ok': False, 'error': 'Bu JSHSHIR avval ro‘yxatdan o‘tgan'})

    user = User.objects.create_user(
        username=pinfl,
        pinfl=pinfl,
        phone=phone,
        password=password,
        first_name='Yangi',
        last_name='Foydalanuvchi',
        role='youth'
    )
    login(request, user)
    return JsonResponse({'ok': True, 'role': user.role})


def api_oneid_demo(request):
    user, created = User.objects.get_or_create(
        username='elshod_oneid',
        defaults={
            'first_name': 'Elshod',
            'last_name': 'Mahkamov',
            'pinfl': '31508035240019',
            'university': 'TDIU (HEMIS)',
            'field_of_study': 'Raqamli iqtisodiyot',
            'region': 'Toshkent sh.',
            'is_oneid_verified': True,
            'role': 'youth',
            'category': 'talaba'
        }
    )
    if created:
        Achievement.objects.create(
            user=user,
            title='IELTS Academic 7.5 (BMBA bazasidan yuklandi)',
            issuer='Bilim va malakalarni baholash agentligi',
            status='verified',
            points=35
        )
        Achievement.objects.create(
            user=user,
            title='YoshID — Raqamli pasport startap loyihasi',
            issuer='Innovatsion rivojlanish agentligi',
            status='verified',
            points=40
        )
    login(request, user)
    return JsonResponse({'ok': True, 'role': user.role})


def api_logout(request):
    logout(request)
    return JsonResponse({'ok': True})


def api_update_profile(request):
    if not request.user.is_authenticated:
        return JsonResponse({'ok': False, 'error': 'Avval kiring'}, status=401)
    if request.method != 'POST':
        return JsonResponse({'ok': False}, status=405)

    u = request.user
    u.first_name = request.POST.get('first_name', u.first_name).strip()
    u.last_name = request.POST.get('last_name', u.last_name).strip()
    u.university = request.POST.get('university', u.university).strip()
    u.field_of_study = request.POST.get('field_of_study', u.field_of_study).strip()
    u.region = request.POST.get('region', u.region).strip()
    if request.FILES.get('avatar'):
        u.avatar = request.FILES['avatar']
    u.save()
    return JsonResponse({'ok': True})


def api_add_achievement(request):
    if not request.user.is_authenticated:
        return JsonResponse({'ok': False, 'error': 'Avval tizimga kiring'}, status=401)
    if request.method != 'POST':
        return JsonResponse({'ok': False}, status=405)

    title = request.POST.get('title', '').strip()
    issuer = request.POST.get('issuer', '').strip() or 'TDIU Komissiyasi'
    doc = request.FILES.get('document')

    if not title:
        return JsonResponse({'ok': False, 'error': 'Yutuq nomini kiriting'})

    Achievement.objects.create(
        user=request.user,
        title=title,
        issuer=issuer,
        document=doc,
        status='pending',
        points=25
    )
    return JsonResponse({'ok': True})


def api_apply_grant(request):
    if not request.user.is_authenticated:
        return JsonResponse({'ok': False, 'error': 'Avval tizimga kiring'}, status=401)
    data = json.loads(request.body)
    grant_id = data.get('grant_id')
    grant = Grant.objects.filter(id=grant_id).first()
    if not grant:
        return JsonResponse({'ok': False, 'error': 'Grant topilmadi'})

    GrantApplication.objects.get_or_create(user=request.user, grant=grant)
    return JsonResponse({'ok': True})


def api_verify_achievement(request):
    if not request.user.is_authenticated or request.user.role not in ('commission', 'admin'):
        return JsonResponse({'ok': False, 'error': 'Ruxsat yo‘q'}, status=403)
    data = json.loads(request.body)
    ach_id = data.get('id')
    approve = data.get('approve', True)

    ach = Achievement.objects.filter(id=ach_id).first()
    if ach:
        ach.status = 'verified' if approve else 'rejected'
        ach.save()
    return JsonResponse({'ok': True})