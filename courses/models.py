from django.db import models
from django.contrib.auth.models import User
from django.db.models.signals import post_save
from django.dispatch import receiver
from ckeditor_uploader.fields import RichTextUploadingField
from django.utils import timezone
from .ai_utils import generate_lesson_from_pdf
import logging
import re
from urllib.parse import parse_qs, urlsplit

logger = logging.getLogger(__name__)


class Course(models.Model):
    # CRITICAL: This field is named 'instructor', so in HTML we MUST use {{ course.instructor }}
    instructor = models.ForeignKey(
        User, related_name='courses_taught', on_delete=models.CASCADE)
    title = models.CharField(max_length=200)
    description = models.TextField()
    course_image = models.ImageField(
        upload_to='course_images/', blank=True, null=True)
    image_url = models.URLField(default="https://placehold.co/600x400")
    created_at = models.DateTimeField(auto_now_add=True)
    students = models.ManyToManyField(
        User, related_name='courses_joined', blank=True)

    def __str__(self):
        return self.title


class Lesson(models.Model):
    course = models.ForeignKey(
        Course, related_name='lessons', on_delete=models.CASCADE)
    title = models.CharField(max_length=200)
    content = RichTextUploadingField(
        blank=True, null=True, help_text="Write your lesson and paste diagrams here")
    video_url = models.URLField(
        blank=True, null=True, help_text="Youtube link, etc.")
    order = models.PositiveIntegerField(default=0)
    quiz_question = models.CharField(
        max_length=300, blank=True, null=True, help_text="Enter a quiz question for this lesson")
    option_a = models.CharField(max_length=200, blank=True, null=True)
    option_b = models.CharField(max_length=200, blank=True, null=True)
    option_c = models.CharField(max_length=200, blank=True, null=True)

    CORRECT_CHOICES = [('A', 'A'), ('B', 'B'), ('C', 'C')]
    correct_answer = models.CharField(
        max_length=1, choices=CORRECT_CHOICES, blank=True, null=True)
    lesson_file = models.FileField(
        upload_to='lesson_files/', blank=True, null=True, help_text="Upload PDF, PPT, or ZIP")

    class Meta:
        ordering = ['order']

    def __str__(self):
        return self.title

    def get_video_id(self):
        if not self.video_url:
            return None

        parsed_url = urlsplit(self.video_url)
        hostname = (parsed_url.hostname or "").lower()
        if hostname not in {"youtube.com", "www.youtube.com", "m.youtube.com", "youtu.be", "www.youtu.be"}:
            return None

        if hostname.endswith("youtube.com"):
            video_id = parse_qs(parsed_url.query).get("v", [None])[0]
            if not video_id:
                path_parts = parsed_url.path.strip("/").split("/")
                if len(path_parts) >= 2 and path_parts[0] in {"embed", "shorts", "live", "v"}:
                    video_id = path_parts[1]
                elif path_parts:
                    video_id = path_parts[-1]
        else:
            # Use the final path segment so malformed pasted links with a repeated
            # URL prefix can still recover a valid video ID.
            video_id = parsed_url.path.rstrip("/").split("/")[-1]

        return video_id if video_id and re.fullmatch(r"[A-Za-z0-9_-]{11}", video_id) else None

    def save(self, *args, **kwargs):
        # Ensure the uploaded file is written to disk before processing.
        update_fields = kwargs.get('update_fields', None)

        if update_fields and 'lesson_file' not in update_fields:
            # Caller requested partial update but the file may not be saved yet.
            # Perform a full save to ensure the file is available on disk.
            kwargs_full = kwargs.copy()
            kwargs_full.pop('update_fields', None)
            super().save(*args, **kwargs_full)
        else:
            super().save(*args, **kwargs)

        # If there's a lesson file and content is empty, try generating content.
        if self.lesson_file and not self.content:
            try:
                pdf_path = self.lesson_file.path

                # Only handle PDFs here
                if pdf_path and pdf_path.lower().endswith('.pdf'):
                    generated_html = generate_lesson_from_pdf(pdf_path)

                    if generated_html:
                        self.content = generated_html
                        super().save(update_fields=['content'])

            except Exception:
                # Log the exception with traceback for debugging
                logger.exception("AI generation for lesson failed (file=%s)", getattr(
                    self.lesson_file, 'name', None))

# --- PROFILE MODEL (Fixed: Only One Definition) ---


class Profile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    bio = models.TextField(max_length=500, blank=True,
                           help_text="Short bio about the instructor")
    profile_pic = models.ImageField(
        upload_to='profile_pics/', default='default.jpg', blank=True)
    title = models.CharField(max_length=100, blank=True,
                             help_text="e.g. Senior Chemical Engineer")

    def __str__(self):
        return f'{self.user.username} Profile'

# --- SIGNALS (Automation) ---


@receiver(post_save, sender=User)
def create_user_profile(sender, instance, created, **kwargs):
    if created:
        Profile.objects.create(user=instance)


@receiver(post_save, sender=User)
def save_user_profile(sender, instance, **kwargs):
    instance.profile.save()


class LiveSession(models.Model):
    course = models.ForeignKey(
        Course, related_name='live_sessions', on_delete=models.CASCADE)
    title = models.CharField(
        max_length=200, help_text="Topic of this live class")
    meeting_id = models.CharField(max_length=100, unique=True, blank=True)
    start_time = models.DateTimeField(default=timezone.now)
    is_active = models.BooleanField(default=True)

    def save(self, *args, **kwargs):
        # Auto-generate a unique meeting ID if not provided
        if not self.meeting_id:
            import uuid
            # Creates a random string like 'tch101-4821'
            self.meeting_id = f"{self.course.title[:3].replace(' ', '')}-{str(uuid.uuid4())[:8]}"
        super().save(*args, **kwargs)

    def get_join_url(self):
        # Generates the secure Jitsi link
        return f"https://meet.jit.si/{self.meeting_id}"

    def __str__(self):
        return f"Live: {self.title} ({self.course.title})"
