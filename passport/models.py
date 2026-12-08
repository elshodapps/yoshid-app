from django.db import models
from django.contrib.auth.models import AbstractUser
import uuid


class User(AbstractUser):
    ROLE_CHOICES = (
        ('youth', 'Yosh foydalanuvchi'),
        ('commission', 'Tanlov komissiyasi'),
        ('admin', 'Superadmin'),
    )
    CATEGORY_CHOICES = (
        ('talaba', 'Talaba'),
        ('magistr', 'Magistrant'),
        ('mutaxassis', 'Yosh mutaxassis'),
    )

    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default='youth')
    category = models.CharField(max_length=20, choices=CATEGORY_CHOICES, default='talaba')
    passport_id = models.CharField(max_length=20, unique=True, blank=True)
    pinfl = models.CharField("JSHSHIR", max_length=14, unique=True, null=True, blank=True)
    phone = models.CharField(max_length=20, blank=True)
    university = models.CharField("OTM / Tashkilot", max_length=200, blank=True)
    field_of_study = models.CharField("Yo‘nalish / Soha", max_length=200, blank=True)
    region = models.CharField("Hudud", max_length=100, default="Toshkent sh.")
    avatar = models.ImageField(upload_to='avatars/', null=True, blank=True)
    is_oneid_verified = models.BooleanField(default=False)

    def save(self, *args, **kwargs):
        if not self.passport_id:
            self.passport_id = f"YRP-2026-{uuid.uuid4().hex[:5].upper()}"
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.get_full_name() or self.username} ({self.passport_id})"


class Achievement(models.Model):
    STATUS_CHOICES = (
        ('pending', 'Ko‘rib chiqilmoqda'),
        ('verified', 'Tasdiqlangan'),
        ('rejected', 'Rad etilgan'),
    )

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='achievements')
    title = models.CharField("Yutuq nomi", max_length=255)
    issuer = models.CharField("Tasdiqlovchi tashkilot", max_length=255)
    document = models.FileField("Tasdiqlovchi hujjat", upload_to='documents/', null=True, blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    points = models.PositiveIntegerField(default=10)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.title} — {self.user.username}"


class Grant(models.Model):
    tag = models.CharField("Turi (Grant / Stipendiya)", max_length=100)
    title = models.CharField("Tanlov nomi", max_length=255)
    organization = models.CharField("Tashkilotchi", max_length=255)
    deadline = models.DateField("Oxirgi muddat")
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return self.title


class GrantApplication(models.Model):
    STATUS_CHOICES = (
        ('submitted', 'Yuborilgan'),
        ('reviewing', 'Komissiya ko‘rmoqda'),
        ('winner', 'G‘olib'),
        ('rejected', 'Rad etilgan'),
    )

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='applications')
    grant = models.ForeignKey(Grant, on_delete=models.CASCADE, related_name='applications')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='submitted')
    score = models.PositiveIntegerField(default=0)
    applied_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('user', 'grant')