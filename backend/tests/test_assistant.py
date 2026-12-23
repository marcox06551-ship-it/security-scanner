"""Tests for the AI assistant service (local knowledge engine)."""

from app.services.assistant_service import answer_local, ask_assistant


class TestLocalAnswers:
    def test_csp_question(self):
        answer = answer_local("What is Content Security Policy?")
        assert "Content Security Policy" in answer
        assert "unsafe-inline" in answer  # practical guidance included

    def test_hsts_question(self):
        answer = answer_local("Explain Strict-Transport-Security")
        assert "HSTS" in answer

    def test_cookie_question(self):
        answer = answer_local("Why do cookies need SameSite?")
        assert "SameSite" in answer

    def test_score_question(self):
        answer = answer_local("How is the security score calculated?")
        assert "weights" in answer.lower() or "points" in answer.lower()

    def test_scope_question_mentions_limits(self):
        answer = answer_local("What does the scanner check?")
        assert "never" in answer.lower()

    def test_unknown_question_gets_helpful_default(self):
        answer = answer_local("zzz qqq unrelated gibberish")
        assert "Content Security Policy" in answer  # lists available topics

    def test_empty_question(self):
        assert answer_local("")  # returns default guidance, never empty


class TestAskAssistant:
    def test_default_provider_is_local_with_disclaimer(self):
        result = ask_assistant("What is CSP?")
        assert result.provider == "local"
        assert result.answer
        assert "does not prove" in result.disclaimer
