from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone

class DailySlotState(models.Model):
    date = models.DateField(unique=True)
    active_count = models.IntegerField(default=0)
    reserve_count = models.IntegerField(default=0)

    def __str__(self):
        return f"{self.date} - Active: {self.active_count}, Reserve: {self.reserve_count}"

class Booking(models.Model):
    STATUS_CHOICES = [
        ('Active', 'Active'),
        ('Reserve', 'Reserve')
    ]
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    date = models.DateField()
    status = models.CharField(max_length=10, choices=STATUS_CHOICES)
    timestamp = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('user', 'date')
        ordering = ['timestamp']

    def __str__(self):
        return f"{self.user.username} - {self.date} ({self.status})"
