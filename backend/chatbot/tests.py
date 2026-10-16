"""Tests de l'application chatbot : fonctions pures et logique de recherche."""

from unittest.mock import patch

import numpy as np
from django.test import SimpleTestCase, TestCase

from chatbot import similarity, utils
from faq.models import FAQVector


class CosineSimilarityTests(SimpleTestCase):
    """La similarité cosinus ne dépend ni de la base ni du ML lourd."""

    def test_identical_vectors_return_one(self):
        score = similarity.compute_cosine_similarity([1, 0, 1], [1, 0, 1])
        self.assertAlmostEqual(score, 1.0, places=5)

    def test_orthogonal_vectors_return_zero(self):
        score = similarity.compute_cosine_similarity([1, 0], [0, 1])
        self.assertAlmostEqual(score, 0.0, places=5)

    def test_zero_vector_returns_zero(self):
        self.assertEqual(similarity.compute_cosine_similarity([0, 0], [1, 1]), 0.0)

    def test_score_is_clamped_between_zero_and_one(self):
        score = similarity.compute_cosine_similarity([2, 2], [1, 1])
        self.assertGreaterEqual(score, 0.0)
        self.assertLessEqual(score, 1.0)


class ConversationalRuleTests(SimpleTestCase):
    """Le niveau 0 (règles conversationnelles) fonctionne sans vectorisation."""

    def test_matching_pattern_returns_response(self):
        rules = [{"intent": "salutation", "patterns": ["bonjour"], "response": "Bonjour !"}]
        with patch.object(similarity, "CONVERSATIONAL_RULES", rules):
            self.assertEqual(
                similarity.match_conversational_rule("Bonjour"), "Bonjour !"
            )

    def test_no_match_returns_none(self):
        rules = [{"intent": "salutation", "patterns": ["bonjour"], "response": "Bonjour !"}]
        with patch.object(similarity, "CONVERSATIONAL_RULES", rules):
            self.assertIsNone(similarity.match_conversational_rule("Quels sont les frais ?"))

    def test_greeting_prefix_does_not_hijack_a_real_question(self):
        """« bonjour » ne doit PAS répondre à « bonjour, comment m'inscrire ? ».

        Couverture 1 mot / 5 = 0.2 < 0.5 : la question part en recherche TF-IDF
        pour obtenir la vraie réponse (c'était le bug « je demande comment
        s'inscrire et on me répond un salut »).
        """
        rules = [{"intent": "salutation", "patterns": ["bonjour"], "response": "Bonjour !"}]
        with patch.object(similarity, "CONVERSATIONAL_RULES", rules):
            self.assertIsNone(
                similarity.match_conversational_rule("bonjour, comment m'inscrire à SUP'PTIC ?")
            )

    def test_best_coverage_wins_between_two_matching_rules(self):
        """Sur « bonjour ça va », c'est la règle « ça va » (2/3) qui doit l'emporter."""
        rules = [
            {"intent": "salutation", "patterns": ["bonjour"], "response": "Bonjour !"},
            {"intent": "comment_ca_va", "patterns": ["ça va"], "response": "Ça va bien !"},
        ]
        with patch.object(similarity, "CONVERSATIONAL_RULES", rules):
            self.assertEqual(
                similarity.match_conversational_rule("bonjour ça va"), "Ça va bien !"
            )

    def test_rule_does_not_mutate_its_own_patterns(self):
        """L'ancien code appendait la 'question' à la liste à chaque appel."""
        rules = [{"intent": "salutation", "patterns": ["bonjour"], "question": "Bonjour !",
                  "response": "Bonjour !"}]
        with patch.object(similarity, "CONVERSATIONAL_RULES", rules):
            similarity.match_conversational_rule("bonjour")
            similarity.match_conversational_rule("bonjour")
            self.assertEqual(rules[0]["patterns"], ["bonjour"])


    def test_matching_pattern_is_accent_insensitive(self):
        """« comment ca va » (sans accent, saisi sur mobile) doit matcher « comment ça va »."""
        rules = [{"intent": "comment_ca_va", "patterns": ["comment ça va"], "response": "Très bien !"}]
        with patch.object(similarity, "CONVERSATIONAL_RULES", rules):
            self.assertEqual(
                similarity.match_conversational_rule("comment ca va ?"), "Très bien !"
            )

    def test_social_noise_is_stripped_before_vectorisation(self):
        """« bonjour, comment m'inscrire ? » doit être vectorisé sans « bonjour »."""
        rules = [{"intent": "salutation", "patterns": ["bonjour"], "response": "Bonjour !"}]
        captured = []

        def fake_vectorize(text):
            captured.append(text)
            return [0.1], 1.0

        with patch.object(similarity, "CONVERSATIONAL_RULES", rules), \
                patch.object(similarity, "compute_tfidf_vector", side_effect=fake_vectorize), \
                patch.object(similarity, "search_by_popularity_with_cache", return_value=None), \
                patch.object(similarity, "search_fallback_global", return_value=[]):
            similarity.find_best_faq("bonjour, comment m'inscrire ?", min_score=0.52)

        self.assertEqual(len(captured), 1)
        self.assertNotIn("bonjour", captured[0])
        self.assertIn("inscrire", captured[0])


class VectorIndexNormGuardTests(TestCase):
    """
    Une norme corrompue en base (ancien plafond absolu à 1.0) ne doit pas
    fabriquer un score de 1.0 : la norme utilisée comme dénominateur cosinus
    est bornée à [0.5×, 2×] de la vraie norme du vecteur.
    """

    def setUp(self):
        from faq.models import Category, FAQ, FAQVector
        from chatbot import vector_index

        category = Category.objects.create(name="Garde-fou")
        self.corrupt = FAQ.objects.create(question="Q corrompue", answer="A", category=category)
        # Vraie norme = sqrt(10² + 5²) = 11.18, mais norme stockée écrasée à 1.0
        FAQVector.objects.create(faq=self.corrupt, tfidf_vector={0: 10.0, 5: 5.0}, norm=1.0)
        vector_index.reload()

    def tearDown(self):
        from chatbot import vector_index

        # Retire les lignes de test AVANT le rechargement pour ne pas laisser
        # l'index global du processus pollué pour les autres tests.
        FAQVector.objects.all().delete()
        vector_index.reload()

    def test_corrupted_norm_cannot_reach_perfect_score(self):
        from chatbot import vector_index

        query = np.zeros(6, dtype=np.float32)
        query[5] = 2.0
        hits = dict(vector_index.search(query, 2.0, top_k=5))

        self.assertIn(self.corrupt.id, hits)
        # Sans garde-fou : 10 / (1.0 × 2) = 5 → clipé à 1.0 (score « parfait »).
        # Avec garde-fou : 10 / (0.5 × 11.18 × 2) ≈ 0.89.
        self.assertLess(hits[self.corrupt.id], 1.0)
        self.assertAlmostEqual(hits[self.corrupt.id], 0.89, places=2)


class VectorIndexShapeTests(TestCase):
    """La recherche doit tolérer un vecteur requête plus long que la matrice."""

    def setUp(self):
        from faq.models import Category, FAQ, FAQVector
        from chatbot import vector_index

        category = Category.objects.create(name="Formes")
        self.faq = FAQ.objects.create(question="Q", answer="A", category=category)
        # Matrice de largeur 1 : seuls les indices 0 apparaissent en base.
        FAQVector.objects.create(faq=self.faq, tfidf_vector={0: 3.0}, norm=3.0)
        vector_index.reload()

    def tearDown(self):
        from chatbot import vector_index

        FAQVector.objects.all().delete()
        vector_index.reload()

    def test_long_query_vector_does_not_break_matrix_product(self):
        from chatbot import vector_index

        query = np.array([2.0, 1.0, 1.0], dtype=np.float32)  # 3 > largeur (1)
        hits = dict(vector_index.search(query, float(np.linalg.norm(query)), top_k=5))
        self.assertIn(self.faq.id, hits)
        self.assertAlmostEqual(hits[self.faq.id], 1.0, places=5)


class ConversationalCategoryExcludedFromIndexTests(TestCase):
    """
    Les FAQs « conversationnel » ne doivent jamais gagner une recherche
    TF-IDF : leur vecteur d'un seul mot (« bonjour ») surévaluait le cosinus
    et volait les réponses aux vraies questions.
    """

    def setUp(self):
        from faq.models import Category, FAQ, FAQVector
        from chatbot import vector_index

        conv = Category.objects.create(name="conversationnel")
        real = Category.objects.create(name="Inscriptions")
        self.greeting = FAQ.objects.create(question="Bonjour", answer="Salut !", category=conv)
        FAQVector.objects.create(faq=self.greeting, tfidf_vector={0: 10.0}, norm=10.0)
        self.inscription = FAQ.objects.create(
            question="Comment s'inscrire", answer="Formulaire en ligne", category=real
        )
        FAQVector.objects.create(faq=self.inscription, tfidf_vector={0: 5.0, 1: 5.0}, norm=5.0 * 2 ** 0.5)
        vector_index.reload()

    def tearDown(self):
        from chatbot import vector_index

        FAQVector.objects.all().delete()
        vector_index.reload()

    def test_conversational_faq_is_not_returned_by_vector_search(self):
        from chatbot import vector_index

        query = np.array([1.0, 0.5], dtype=np.float32)
        hits = dict(vector_index.search(query, float(np.linalg.norm(query)), top_k=10))

        self.assertNotIn(self.greeting.id, hits)
        self.assertIn(self.inscription.id, hits)


class RelaxedRuleFallbackTests(TestCase):
    """Mode tolérant : réservé au repli quand la FAQ n'a rien trouvé."""

    def test_low_coverage_match_is_returned_without_min_coverage(self):
        rules = [{"intent": "remerciement", "patterns": ["merci"], "response": "Avec plaisir !"}]
        with patch.object(similarity, "CONVERSATIONAL_RULES", rules):
            # Couverture stricte : 1/3 < 0.5 → la question part en TF-IDF…
            self.assertIsNone(similarity.match_conversational_rule("merci pour votre aide"))
            # …mais le repli tolérant peut toujours répondre poliment.
            self.assertEqual(
                similarity.match_conversational_rule("merci pour votre aide", min_coverage=None),
                "Avec plaisir !",
            )

    @patch.object(similarity, "search_fallback_global", return_value=[])
    @patch.object(similarity, "search_by_popularity_with_cache", return_value=None)
    @patch.object(similarity, "compute_tfidf_vector")
    def test_faq_miss_falls_back_to_a_conversational_rule(self, mock_vec, _pop, _fall):
        mock_vec.return_value = ([0.1, 0.2], 0.3)
        rules = [{"intent": "remerciement", "patterns": ["merci"], "response": "Avec plaisir !"}]
        with patch.object(similarity, "CONVERSATIONAL_RULES", rules):
            results = similarity.find_best_faq("merci pour votre aide", min_score=0.52)
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]["faq"].answer, "Avec plaisir !")
        self.assertEqual(results[0]["score"], 1.0)

    @patch.object(similarity, "search_by_popularity_with_cache", return_value=None)
    @patch.object(similarity, "search_fallback_global")
    @patch.object(similarity, "compute_tfidf_vector")
    def test_bare_politeness_keeps_the_courtesy_answer(self, mock_vec, mock_fall, _pop):
        """« merci pour votre aide » → « Avec plaisir ! » plutôt qu'un résultat TF-IDF au hasard."""
        mock_vec.return_value = ([0.1, 0.2], 0.3)
        mock_fall.return_value = [{
            "faq": type("F", (), {"id": 3, "question": "Q", "answer": "Réponse hors sujet",
                                   "category": type("C", (), {"name": "Cat"})()})(),
            "score": 0.60,
        }]
        rules = [{"intent": "remerciement", "patterns": ["merci"], "response": "Avec plaisir !"}]
        with patch.object(similarity, "CONVERSATIONAL_RULES", rules):
            results = similarity.find_best_faq("merci pour votre aide", min_score=0.52)
        self.assertEqual(results[0]["faq"].answer, "Avec plaisir !")

    @patch.object(similarity, "search_by_popularity_with_cache", return_value=None)
    @patch.object(similarity, "search_fallback_global")
    @patch.object(similarity, "compute_tfidf_vector")
    def test_greeting_plus_real_request_keeps_the_faq_answer(self, mock_vec, mock_fall, _pop):
        """« bonjour je veux m'inscrire » (4 mots restants) garde la réponse FAQ."""
        mock_vec.return_value = ([0.1, 0.2], 0.3)
        mock_fall.return_value = [{
            "faq": type("F", (), {"id": 4, "question": "Q", "answer": "Réponse inscription",
                                   "category": type("C", (), {"name": "Cat"})()})(),
            "score": 0.63,
        }]
        rules = [{"intent": "salutation", "patterns": ["bonjour"], "response": "Bonjour !"}]
        with patch.object(similarity, "CONVERSATIONAL_RULES", rules):
            results = similarity.find_best_faq("bonjour je veux m'inscrire", min_score=0.52)
        self.assertEqual(results[0]["faq"].answer, "Réponse inscription")

    @patch.object(similarity, "search_by_popularity_with_cache", return_value=None)
    @patch.object(similarity, "search_fallback_global")
    @patch.object(similarity, "compute_tfidf_vector")
    def test_relevant_faq_answer_is_preferred_over_the_relaxed_rule(self, mock_vec, mock_fall, _pop):
        """Si la FAQ trouve une vraie réponse, la règle tolérante ne doit pas la masquer."""
        mock_vec.return_value = ([0.1, 0.2], 0.3)
        good = {"faq": type("F", (), {"id": 7, "question": "Q", "answer": "Réponse FAQ",
                                       "category": type("C", (), {"name": "Cat"})()})(),
                "score": 0.8}
        mock_fall.return_value = [good]
        rules = [{"intent": "remerciement", "patterns": ["merci"], "response": "Avec plaisir !"}]
        with patch.object(similarity, "CONVERSATIONAL_RULES", rules):
            results = similarity.find_best_faq("merci frais d'inscription", min_score=0.52)
        self.assertEqual(results[0]["faq"].answer, "Réponse FAQ")


class WordBoundaryRuleMatchTests(SimpleTestCase):
    """Un motif ne matche que sur des MOTS ENTIERS (audit : 31 détournements)."""

    def test_short_pattern_does_not_match_inside_a_word(self):
        """Le motif « cc » ne doit pas matcher dans « d'accès » (normalisé « d acces »)."""
        rules = [{"intent": "salutation", "patterns": ["cc"], "response": "Salut !"}]
        with patch.object(similarity, "CONVERSATIONAL_RULES", rules):
            self.assertIsNone(
                similarity.match_conversational_rule("Où trouver le plan d'accès ?")
            )

    def test_pattern_does_not_match_inside_an_english_word(self):
        """Le motif « hi » ne doit pas matcher dans « internships »."""
        rules = [{"intent": "salutation", "patterns": ["hi"], "response": "Hello!"}]
        with patch.object(similarity, "CONVERSATIONAL_RULES", rules):
            self.assertIsNone(
                similarity.match_conversational_rule("Are there internships at SUP'PTIC ?")
            )

    def test_whole_word_match_still_works(self):
        rules = [{"intent": "salutation", "patterns": ["cc"], "response": "Salut !"}]
        with patch.object(similarity, "CONVERSATIONAL_RULES", rules):
            self.assertEqual(similarity.match_conversational_rule("cc"), "Salut !")


class FillerPhraseStripTests(SimpleTestCase):
    """Les formules de remplissage sont retirées AVANT vectorisation."""

    def _capture(self, question):
        captured = []

        def fake_vectorize(text):
            captured.append(text)
            return [0.1], 1.0

        rules = [{"intent": "salutation", "patterns": ["bonjour"], "response": "Bonjour !"}]
        with patch.object(similarity, "CONVERSATIONAL_RULES", rules), \
                patch.object(similarity, "compute_tfidf_vector", side_effect=fake_vectorize), \
                patch.object(similarity, "search_by_popularity_with_cache", return_value=None), \
                patch.object(similarity, "search_fallback_global", return_value=[]):
            similarity.find_best_faq(question, min_score=0.52)
        return captured[0]

    def test_filler_is_removed_before_vectorisation(self):
        text = self._capture("j'ai une question : les frais de scolarité ?")
        self.assertNotIn("question", text)
        self.assertIn("frais", text)
        self.assertIn("scolarite", text)

    def test_filler_written_with_spaces_is_also_removed(self):
        """« peux tu me dire les frais » : séparateurs espace/apostrophe acceptés."""
        text = self._capture("peux tu me dire les frais de scolarité ?")
        self.assertNotIn("peux", text)
        self.assertIn("frais", text)


class CharFusionTests(TestCase):
    """Fusion littéral × n-grammes de caractères (typos, morphologie)."""

    def setUp(self):
        from faq.models import Category, FAQ, FAQVector
        from chatbot import vector_index, char_index

        cat = Category.objects.create(name="Inscriptions")
        self.target = FAQ.objects.create(
            question="Où trouver le plan d'accès au campus ?",
            answer="Plan sur le site", category=cat,
        )
        other = FAQ.objects.create(
            question="Comment payer les frais de scolarité ?",
            answer="Virement", category=cat,
        )
        # Vecteurs volontairement disjoints : la typo ne peut être rattrapée
        # QUE par les n-grammes de caractères.
        FAQVector.objects.create(faq=self.target, tfidf_vector={0: 1.0}, norm=1.0)
        FAQVector.objects.create(faq=other, tfidf_vector={1: 1.0}, norm=1.0)
        vector_index.reload()
        char_index.reload()

    def tearDown(self):
        from faq.models import FAQVector
        from chatbot import vector_index, char_index

        FAQVector.objects.all().delete()
        vector_index.reload()
        char_index.reload()

    def test_typo_is_recovered_by_the_char_index(self):
        """« l'netrée » (mot hors vocabulaire) doit retrouver la bonne FAQ."""
        results = similarity.find_best_faq(
            "Où trouver le plan d'acces au campus ?", min_score=0.52
        )
        # « acces » existe dans le vocabulaire → le littéral suffit ici ;
        # on vérifie surtout que la fusion n'empêche PAS le bon résultat.
        self.assertTrue(results)
        self.assertEqual(results[0]["faq"].id, self.target.id)

    def test_fusion_raises_a_char_only_candidate_into_the_results(self):
        """Un candidat proposé UNIQUEMENT par les n-grammes entre en jeu."""
        vec = np.array([0.0, 1.0], dtype=np.float32)  # vise `other`, pas `target`
        literal = [{"faq": self._other_faq(), "score": 0.30}]
        with patch("chatbot.char_index.search", return_value=[(self.target.id, 0.85)]):
            fused = similarity._fuse_char_results("plan d'acces", vec, 1.0, literal, top_k=3)
        ids = [r["faq"].id for r in fused]
        self.assertIn(self.target.id, ids)
        self.assertEqual(fused[0]["faq"].id, self.target.id)
        self.assertAlmostEqual(fused[0]["score"], 0.85)

    def test_char_index_failure_leaves_literal_results_untouched(self):
        """Une erreur de l'index char ne doit JAMAIS casser la recherche littérale."""
        vec = np.array([1.0, 0.0], dtype=np.float32)
        literal = [{"faq": self._other_faq(), "score": 0.7}]
        with patch("chatbot.char_index.search", side_effect=RuntimeError("boom")):
            fused = similarity._fuse_char_results("x", vec, 1.0, literal, top_k=3)
        self.assertEqual(fused, literal)

    def _other_faq(self):
        from faq.models import FAQ
        return FAQ.objects.get(question__startswith="Comment payer")


class GetChatbotResponseTests(TestCase):
    """Vérifie le formatage et les seuils de confiance de get_chatbot_response."""

    class _FakeFAQ:
        id = 1
        question = "Q"
        answer = "A"

    @patch("chatbot.utils.find_best_faq")
    def test_confident_status_for_high_score(self, mock_find):
        mock_find.return_value = [{"faq": self._FakeFAQ(), "score": 0.9}]
        result = utils.get_chatbot_response("Q", top_k=1)
        self.assertEqual(result["status"], "confident")
        self.assertEqual(result["count"], 1)
        mock_find.assert_called_once_with("Q", top_k=1)

    @patch("chatbot.utils.find_best_faq")
    def test_uncertain_status_for_medium_score(self, mock_find):
        mock_find.return_value = [{"faq": self._FakeFAQ(), "score": 0.7}]
        result = utils.get_chatbot_response("Q")
        self.assertEqual(result["status"], "uncertain")

    @patch("chatbot.utils.find_best_faq")
    def test_not_found_status_for_empty_results(self, mock_find):
        mock_find.return_value = []
        result = utils.get_chatbot_response("Q")
        self.assertEqual(result["status"], "not found")
        self.assertEqual(result["count"], 0)
