from django.contrib import messages
from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.db.models import Count, Prefetch, Q
from django.http import Http404, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from .email_notifications import send_once_async
from .forms import AnnouncementEditForm, AnnouncementForm, FeedbackMessageForm, FeedbackStartForm
from .models import Announcement, AnnouncementRead, Enrollment, FeedbackMessage, FeedbackThread
from .utils import is_ajax, log_event

User = get_user_model()


def _coordinator_school(request):
    user = request.user
    if (
        user.role != User.Role.COORDINATOR
        or not user.school_id
        or not user.can_authenticate()
    ):
        raise Http404
    return user.school


def student_announcements(user):
    classroom_ids = Enrollment.objects.filter(student=user).values_list("classroom_id", flat=True)
    return Announcement.objects.filter(school=user.school, published_at__lte=timezone.now()).filter(
        Q(scope=Announcement.Scope.ALL)
        | Q(scope=Announcement.Scope.CLASSROOMS, classrooms__pk__in=classroom_ids)
        | Q(scope=Announcement.Scope.STUDENTS, students=user)
    ).distinct()


def _ensure_active_account(user):
    if not user.can_authenticate():
        raise Http404


@login_required
def feedback_list_view(request):
    user = request.user
    _ensure_active_account(user)
    if user.role == User.Role.COORDINATOR:
        threads = FeedbackThread.objects.filter(school=user.school, coordinator=user)
    elif user.role == User.Role.TEACHER:
        threads = FeedbackThread.objects.filter(school=user.school, teacher=user)
    else:
        raise Http404
    threads = threads.select_related("teacher", "coordinator").prefetch_related("messages")
    return render(request, "accounts/feedback_list.html", {
        "threads": threads,
        "is_coordinator": user.role == User.Role.COORDINATOR,
    })


@login_required
def feedback_start_view(request):
    school = _coordinator_school(request)
    form = FeedbackStartForm(request.POST or None, school=school)
    if request.method == "POST" and form.is_valid():
        with transaction.atomic():
            thread = FeedbackThread.objects.create(
                school=school,
                coordinator=request.user,
                teacher=form.cleaned_data["teacher"],
                title=form.cleaned_data["title"],
            )
            first_message = FeedbackMessage.objects.create(
                thread=thread,
                author=request.user,
                text=form.cleaned_data["text"],
            )
        send_once_async(
            user=thread.teacher,
            kind="feedback_new",
            target_type="feedback_message",
            target_id=first_message.pk,
            subject="Nova devolutiva na TRILHA",
            route_name="accounts:feedback_list",
        )
        log_event("feedback_created", actor=request.user, object_type="feedback_thread", object_id=thread.pk)
        messages.success(request, "Devolutiva enviada ao professor.")
        return redirect("accounts:feedback_detail", thread_id=thread.pk)
    return render(request, "accounts/feedback_form.html", {"form": form})


@login_required
def feedback_detail_view(request, thread_id):
    thread = get_object_or_404(
        FeedbackThread.objects.select_related("school", "teacher", "coordinator").prefetch_related("messages__author"),
        pk=thread_id,
    )
    user = request.user
    _ensure_active_account(user)
    if thread.school_id != user.school_id or user.pk not in {thread.coordinator_id, thread.teacher_id}:
        raise Http404
    form = FeedbackMessageForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        message = FeedbackMessage.objects.create(thread=thread, author=user, text=form.cleaned_data["text"])
        recipient = thread.teacher if user.pk == thread.coordinator_id else thread.coordinator
        send_once_async(
            user=recipient,
            kind="feedback_reply",
            target_type="feedback_message",
            target_id=message.pk,
            subject="Nova mensagem de devolutiva na TRILHA",
            route_name="accounts:feedback_list",
        )
        log_event("feedback_message_sent", actor=user, object_type="feedback_message", object_id=message.pk)
        messages.success(request, "Sua mensagem foi registrada.")
        return redirect("accounts:feedback_detail", thread_id=thread.pk)

    latest = thread.messages.order_by("-created_at", "-id").first()
    if latest is None:
        status_label = "Enviada"
    elif user.pk == thread.coordinator_id:
        status_label = "Aguardando resposta do professor" if latest.author_id == user.pk else "Professor respondeu"
    else:
        status_label = "Aguardando resposta da coordenação" if latest.author_id == user.pk else "Nova devolutiva da coordenação"
    return render(request, "accounts/feedback_detail.html", {
        "thread": thread,
        "form": form,
        "status_label": status_label,
    })


@login_required
def announcement_manage_view(request):
    school = _coordinator_school(request)
    form = AnnouncementForm(request.POST or None, school=school)
    if request.method == "POST" and form.is_valid():
        with transaction.atomic():
            announcement = Announcement.objects.create(
                school=school,
                author=request.user,
                title=form.cleaned_data["title"],
                body=form.cleaned_data["body"],
                scope=form.cleaned_data["scope"],
            )
            announcement.classrooms.set(
                form.cleaned_data["classrooms"] if announcement.scope == Announcement.Scope.CLASSROOMS else []
            )
            announcement.students.set(
                form.cleaned_data["students"] if announcement.scope == Announcement.Scope.STUDENTS else []
            )

        if announcement.scope == Announcement.Scope.ALL:
            recipients = User.objects.filter(
                school=school, role=User.Role.STUDENT, status=User.Status.ACTIVE,
                is_active=True, email_verified=True,
            )
        elif announcement.scope == Announcement.Scope.CLASSROOMS:
            recipients = User.objects.filter(
                enrollments__classroom__in=announcement.classrooms.all(),
                school=school, role=User.Role.STUDENT, status=User.Status.ACTIVE,
                is_active=True, email_verified=True,
            ).distinct()
        else:
            recipients = announcement.students.filter(
                status=User.Status.ACTIVE, is_active=True, email_verified=True,
            )
        for recipient in recipients.iterator(chunk_size=200):
            send_once_async(
                user=recipient,
                kind="announcement_new",
                target_type="announcement",
                target_id=announcement.pk,
                subject="Novo aviso na TRILHA",
                route_name="accounts:announcement_list",
            )
        log_event("announcement_published", actor=request.user, object_type="announcement", object_id=announcement.pk)
        messages.success(request, "Aviso publicado. Os destinatários também podem consultá-lo dentro da TRILHA.")
        return redirect("accounts:announcement_manage")

    announcements = Announcement.objects.filter(school=school).annotate(read_count=Count("reads")).order_by("-published_at", "-pk")
    context = {
        "form": form,
        "announcements": announcements,
        "open_modal": "aviso" if request.GET.get("novo") == "1" or (request.method == "POST" and form.errors) else "",
    }
    edit_id = request.GET.get("editar", "")
    if edit_id.isdigit():
        announcement = get_object_or_404(Announcement, pk=int(edit_id), school=school)
        context.update({
            "open_modal": "aviso-editar",
            "editing_announcement": announcement,
            "edit_form": AnnouncementEditForm(instance=announcement),
        })
    return render(request, "accounts/announcement_manage.html", context)


@login_required
def announcement_edit_view(request, announcement_id):
    school = _coordinator_school(request)
    announcement = get_object_or_404(Announcement, pk=announcement_id, school=school)
    form = AnnouncementEditForm(request.POST or None, instance=announcement)
    if request.method == "POST" and form.is_valid():
        form.save()
        log_event("announcement_updated", actor=request.user, object_type="announcement", object_id=announcement.pk)
        messages.success(request, "Aviso atualizado.")
        return redirect("accounts:announcement_manage")
    announcements = Announcement.objects.filter(school=school).annotate(read_count=Count("reads")).order_by("-published_at", "-pk")
    return render(request, "accounts/announcement_manage.html", {
        "form": AnnouncementForm(school=school),
        "announcements": announcements,
        "open_modal": "aviso-editar",
        "editing_announcement": announcement,
        "edit_form": form,
    })


@login_required
def announcement_delete_view(request, announcement_id):
    if request.method != "POST":
        raise Http404
    school = _coordinator_school(request)
    announcement = get_object_or_404(Announcement, pk=announcement_id, school=school)
    title = announcement.title
    announcement.delete()
    log_event("announcement_deleted", actor=request.user, object_type="announcement", object_id=announcement_id)
    messages.success(request, f"O aviso “{title}” foi excluído.")
    return redirect("accounts:announcement_manage")


@login_required
def announcement_list_view(request):
    user = request.user
    _ensure_active_account(user)
    if user.role != User.Role.STUDENT or not user.school_id:
        raise Http404
    reads = AnnouncementRead.objects.filter(student=user)
    announcements = list(student_announcements(user).prefetch_related(
        Prefetch("reads", queryset=reads, to_attr="viewer_reads"),
    ))
    return render(request, "accounts/announcement_list.html", {
        "announcements": announcements,
        "unread_count": sum(1 for item in announcements if not item.viewer_reads),
    })


@login_required
def announcement_read_view(request, announcement_id):
    user = request.user
    _ensure_active_account(user)
    if request.method != "POST" or user.role != User.Role.STUDENT:
        raise Http404
    announcement = get_object_or_404(student_announcements(user), pk=announcement_id)
    _, created = AnnouncementRead.objects.get_or_create(announcement=announcement, student=user)
    if is_ajax(request):
        unread = student_announcements(user).exclude(reads__student=user).count()
        return JsonResponse({
            "ok": True,
            "message": "Aviso marcado como lido." if created else "Este aviso já estava marcado como lido.",
            "unread": unread,
        })
    return redirect("accounts:announcement_list")
