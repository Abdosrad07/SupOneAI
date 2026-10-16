"""Tests de l'application FAQ : modèles, signaux et endpoints API."""

from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework import status
from rest_framework.test import APITestCase

from faq.models import Category, FAQ, FAQVector, Feedback

User = get_user_model()


class ModelTests(TestCase):
    """Vérifie le comportement de base des modèles."""

    def setUp(self):
        self.category = Category.objects.create(name="Support")
        self.faq = FAQ.objects.create(
            question="Comment réinitialiser mon mot de passe ?",
            answer="Cliquez sur « mot de passe oublié ».",
            category=self.category,
        )

    def test_category_str(self):
        self.assertEqual(str(self.category), "Support")

    def test_faq_defaults(self):
        self.assertTrue(self.faq.is_active)
        self.assertEqual(self.faq.popularity, 0)

    def test_faq_str_is_truncated(self):
        self.assertEqual(str(self.faq), self.faq.question[:100])

    def test_feedback_str(self):
        user = User.objects.create_user(username="alice", password="secret123")
        feedback = Feedback.objects.create(
            user=user,
            faq=self.faq,
            feedback_type="positif",
            question_utilisateur="mot de passe",
        )
        self.assertIn("positif", str(feedback))


class FeedbackSignalTests(TestCase):
    """Vérifie que le signal post_save ajuste popularité et norme du vecteur."""

    def setUp(self):
        self.user = User.objects.create_user(username="bob", password="secret123")
        self.category = Category.objects.create(name="Support")
        self.faq = FAQ.objects.create(question="Q", answer="A", category=self.category)
        # Norme réaliste et COHÉRENTE avec le vecteur (L2([3, 4]) = 5.0)
        self.vector = FAQVector.objects.create(
            faq=self.faq, tfidf_vector=[3.0, 4.0], norm=5.0
        )

    def test_positive_feedback_increments_popularity_and_norm(self):
        Feedback.objects.create(
            user=self.user,
            faq=self.faq,
            feedback_type="positif",
            question_utilisateur="Q",
            score_similarite=0.9,
        )
        self.faq.refresh_from_db()
        self.vector.refresh_from_db()
        self.assertEqual(self.faq.popularity, 1)
        # ×1.1 appliqué, dans les bornes [0.5×, 2×] de la vraie norme (5.0)
        self.assertAlmostEqual(self.vector.norm, 5.0 * 1.1, places=5)

    def test_negative_feedback_reduces_norm_without_popularity(self):
        Feedback.objects.create(
            user=self.user,
            faq=self.faq,
            feedback_type="negatif",
            question_utilisateur="Q",
            score_similarite=0.8,
        )
        self.faq.refresh_from_db()
        self.vector.refresh_from_db()
        self.assertEqual(self.faq.popularity, 0)
        self.assertAlmostEqual(self.vector.norm, 5.0 * 0.9, places=5)

    def test_positive_feedback_does_not_collapse_a_real_tfidf_norm(self):
        """
        RÉGRESSION : l'ancien plafond absolu `min(norm × 1.1, 1.0)` écrasait
        les normes TF-IDF réelles (~11.7) à 1.0 dès le premier feedback
        positif → cosinus faussé → la FAQ obtenait 1.0 sur toutes les questions
        (ex. « Comment allez-vous ? » remportait « Comment m'inscrire ? »).
        """
        real_norm = (9.701013565063477 ** 2 + 6.024713039398193 ** 2 + 2.754037618637085 ** 2) ** 0.5
        faq = FAQ.objects.create(question="Q longue", answer="A longue", category=self.category)
        vector = FAQVector.objects.create(
            faq=faq,
            tfidf_vector=[9.701013565063477, 6.024713039398193, 2.754037618637085],
            norm=real_norm,
        )
        Feedback.objects.create(
            user=self.user,
            faq=faq,
            feedback_type="positif",
            question_utilisateur="Q",
            score_similarite=0.9,
        )
        vector.refresh_from_db()
        self.assertNotEqual(vector.norm, 1.0)
        self.assertAlmostEqual(vector.norm, real_norm * 1.1, places=5)
        self.assertGreater(vector.norm, 5.0)


class ApiTests(APITestCase):
    """Vérifie les endpoints publics et les protections d'accès."""

    def setUp(self):
        self.category = Category.objects.create(name="Support")
        self.faq = FAQ.objects.create(question="Q1", answer="A1", category=self.category)

    def test_health_endpoint_is_public(self):
        response = self.client.get("/api/health/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        data = response.json()
        self.assertIn("status", data)
        self.assertIn("faq_count", data)
        self.assertIn("vector_count", data)
        self.assertIn("endpoints", data)
        self.assertIn(data["phase1"], ("ready", "empty", "indexing_required"))

    def test_list_categories_is_public(self):
        response = self.client.get("/api/categories/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_list_faq_is_public(self):
        response = self.client.get("/api/faq/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_create_category_requires_authentication(self):
        response = self.client.post("/api/categories/", {"name": "Nouvelle"})
        self.assertIn(
            response.status_code,
            (status.HTTP_401_UNAUTHORIZED, status.HTTP_403_FORBIDDEN),
        )

    @patch("faq.views.find_best_faq")
    def test_chatbot_ask_returns_confident_result(self, mock_find_best_faq):
        mock_find_best_faq.return_value = [{"faq": self.faq, "score": 0.95}]
        response = self.client.post(
            "/api/chatbot/ask/",
            {"question": "Q1", "top_k": 1},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        data = response.json()
        self.assertEqual(data["count"], 1)
        self.assertEqual(data["status"], "confident")

    @patch("faq.views.find_best_faq")
    def test_chatbot_ask_validates_empty_question(self, mock_find_best_faq):
        response = self.client.post("/api/chatbot/ask/", {"top_k": 1}, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        mock_find_best_faq.assert_not_called()

    def test_anonymous_feedback_creation(self):
        response = self.client.post(
            "/api/feedback/",
            {
                "faq": self.faq.id,
                "feedback_type": "positif",
                "question_utilisateur": "Q1",
            },
            format="json",
        )
        self.assertIn(
            response.status_code,
            (status.HTTP_200_OK, status.HTTP_201_CREATED),
        )
        self.assertEqual(Feedback.objects.count(), 1)
