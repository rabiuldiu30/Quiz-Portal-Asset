from django.contrib import admin
from .models import Quiz, Question, Option, Participant, QuizAttempt


class OptionInline(admin.TabularInline):
    model = Option
    extra = 4
    min_num = 2


class QuestionInline(admin.TabularInline):
    model = Question
    extra = 1
    show_change_link = True


@admin.register(Quiz)
class QuizAdmin(admin.ModelAdmin):
    list_display = ['title', 'is_active', 'created_at']
    list_filter = ['is_active']
    inlines = [QuestionInline]


@admin.register(Question)
class QuestionAdmin(admin.ModelAdmin):
    list_display = ['question', 'quiz']
    list_filter = ['quiz']
    inlines = [OptionInline]


@admin.register(Option)
class OptionAdmin(admin.ModelAdmin):
    list_display = ['option', 'question', 'is_correct']
    list_filter = ['is_correct', 'question__quiz']


@admin.register(Participant)
class ParticipantAdmin(admin.ModelAdmin):
    list_display = ['name', 'student_class', 'age', 'gender', 'institution']
    list_filter = ['gender', 'student_class']
    search_fields = ['name', 'institution']


@admin.register(QuizAttempt)
class QuizAttemptAdmin(admin.ModelAdmin):
    list_display = ['participant', 'quiz', 'score', 'total_questions', 'completed_at']
    list_filter = ['quiz']
    readonly_fields = ['completed_at']
