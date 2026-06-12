import random
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models import Count, Avg

from .models import Quiz, Question, Option, Participant, QuizAttempt
from .forms import RegistrationForm, LoginForm, ParticipantForm


def register_view(request):
    if request.user.is_authenticated:
        return redirect('dashboard')
    if request.method == 'POST':
        reg_form = RegistrationForm(request.POST)
        par_form = ParticipantForm(request.POST)
        if reg_form.is_valid() and par_form.is_valid():
            user = reg_form.save()
            participant = par_form.save(commit=False)
            participant.user = user
            participant.save()
            login(request, user)
            messages.success(request, f'Welcome, {participant.name}! Your account has been created.')
            return redirect('dashboard')
    else:
        reg_form = RegistrationForm()
        par_form = ParticipantForm()
    return render(request, 'quiz/register.html', {'reg_form': reg_form, 'par_form': par_form})


def login_view(request):
    if request.user.is_authenticated:
        return redirect('dashboard')
    if request.method == 'POST':
        form = LoginForm(request.POST)
        if form.is_valid():
            username = form.cleaned_data['username']
            password = form.cleaned_data['password']
            user = authenticate(request, username=username, password=password)
            if user:
                login(request, user)
                messages.success(request, 'Logged in successfully!')
                return redirect('dashboard')
            else:
                messages.error(request, 'Invalid username or password.')
    else:
        form = LoginForm()
    return render(request, 'quiz/login.html', {'form': form})


def logout_view(request):
    logout(request)
    messages.info(request, 'You have been logged out.')
    return redirect('login')


@login_required
def dashboard(request):
    try:
        participant = request.user.participant
    except Participant.DoesNotExist:
        messages.warning(request, 'Please complete your profile first.')
        return redirect('complete_profile')

    quizzes = Quiz.objects.filter(is_active=True).annotate(
        question_count=Count('questions')
    )
    attempts = QuizAttempt.objects.filter(participant=participant).select_related('quiz')
    attempted_ids = attempts.values_list('quiz_id', flat=True)

    return render(request, 'quiz/dashboard.html', {
        'participant': participant,
        'quizzes': quizzes,
        'attempts': attempts,
        'attempted_ids': attempted_ids,
    })


@login_required
def complete_profile(request):
    if request.method == 'POST':
        form = ParticipantForm(request.POST)
        if form.is_valid():
            participant = form.save(commit=False)
            participant.user = request.user
            participant.save()
            messages.success(request, 'Profile completed!')
            return redirect('dashboard')
    else:
        form = ParticipantForm()
    return render(request, 'quiz/complete_profile.html', {'form': form})


@login_required
def take_quiz(request, quiz_id):
    quiz = get_object_or_404(Quiz, id=quiz_id, is_active=True)
    try:
        participant = request.user.participant
    except Participant.DoesNotExist:
        return redirect('complete_profile')

    # Prevent re-taking
    if QuizAttempt.objects.filter(participant=participant, quiz=quiz).exists():
        messages.warning(request, 'You have already attempted this quiz.')
        return redirect('quiz_result', quiz_id=quiz.id)

    questions = list(quiz.questions.prefetch_related('options').all())
    random.shuffle(questions)

    # Shuffle options for each question and attach as attribute
    for q in questions:
        q.shuffled_options = list(q.options.all())
        random.shuffle(q.shuffled_options)

    if request.method == 'POST':
        score = 0
        for question in questions:
            selected_id = request.POST.get(f'question_{question.id}')
            if selected_id:
                try:
                    selected_option = Option.objects.get(id=selected_id, question=question)
                    if selected_option.is_correct:
                        score += 1
                except Option.DoesNotExist:
                    pass

        QuizAttempt.objects.create(
            participant=participant,
            quiz=quiz,
            score=score,
            total_questions=len(questions)
        )
        messages.success(request, f'Quiz submitted! Your score: {score}/{len(questions)}')
        return redirect('quiz_result', quiz_id=quiz.id)

    return render(request, 'quiz/take_quiz.html', {
        'quiz': quiz,
        'questions': questions,
    })


@login_required
def quiz_result(request, quiz_id):
    quiz = get_object_or_404(Quiz, id=quiz_id)
    try:
        participant = request.user.participant
    except Participant.DoesNotExist:
        return redirect('complete_profile')

    attempt = get_object_or_404(QuizAttempt, participant=participant, quiz=quiz)

    # Leaderboard for this quiz
    leaderboard = QuizAttempt.objects.filter(quiz=quiz).select_related(
        'participant'
    ).order_by('-score', 'completed_at')

    position = list(leaderboard.values_list('id', flat=True)).index(attempt.id) + 1

    return render(request, 'quiz/result.html', {
        'quiz': quiz,
        'attempt': attempt,
        'leaderboard': leaderboard,
        'position': position,
    })
