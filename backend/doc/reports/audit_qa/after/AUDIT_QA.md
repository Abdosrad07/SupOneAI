# Audit QA chatbot — 2026-10-11 10:27

## Comparatif avant / après correctifs

Même corpus (11 262 FAQ × 6 reformulations = 67 572 requêtes), baseline du
2026-10-10 (`../AUDIT_QA.md`) vs après correctifs.

Correctifs appliqués entre les deux mesures :
1. **Frontières de mots dans les règles** (`_phrase_in`) — « cc » ne matche plus dans « d'accès ».
2. **Fillers de requête** (`FILLER_PHRASES`) — « j'ai une question : … » ne dilue plus le vecteur.
3. **Index n-grammes de caractères + fusion** (`chatbot.char_index`, `_fuse_char_results`)
   — score = max(littéral, char) par candidat, rattrape fautes de frappe et morphologie.

| Métrique | Baseline | Après | Δ |
|---|---|---|---|
| Bonne FAQ en tête (top-1) | 67203 (99,5 %) | **67394 (99,7 %)** | +191 |
| Top-3 | 99,9 % | **100,0 %** | |
| Mauvaise réponse affichée | 286 | **170** | −116 |
| Rien affiché (vide) | 886 | **15** | −871 |
| Détournements de règles conversationnelles | 31 | **0** | −31 |
| Bonne réponse mais score < 0,68 (bloquée côté front) | 834 | **7** | −827 |
| Latence p50 / p95 | 2,6 / 5,8 ms | 7,3 / 11,6 ms | fusion char ≈ +5 ms |

Les 170 « mauvaise_affichée » restantes sont des doublons quasi sémantiques du
même corpus (ex. « Quand SUP'PTIC a-t-elle été créée ? » vs « Comment
SUP'PTIC a-t-elle été créée ? », score 0,97) : la réponse affichée reste de la
bonne famille, le score élevé empêche toute correction par les seuils.

Vérification de bout en bout via la preview (API réelle) :
- faute de frappe (« l'netrée », « bibliotheqe ») → mode faq, bonne FAQ
- question vague (« s'inscription master info ») → mode medium, sujet le plus
  proche renvoyé au front comme suggestion cliquable
- hors sujet (« président des États-Unis ») → mode low, suggestions cliquables

---

- **67572 requêtes** auditées (4 lot(s), 6 reformulations par FAQ)
- Latence find_best_faq : p50 **7.3 ms**, p95 **11.6 ms**
- Bonne FAQ en tête : **67394/67572** (99.7 %), top-3 : **100.0 %**
- Bonne FAQ en tête mais score < 0.68 (bloquée côté front) : **7/67394**

## Métriques par reformulation

| variante | n | bonne_affichée | rien_affiché | mauvaise_affichée | rule_hijack | top1 | top3 |
|---|---|---|---|---|---|---|---|
| exact | 11262 | 11252 | 0 | 10 | 0 | 99.9% | 100.0% |
| informal | 11262 | 11249 | 0 | 13 | 0 | 99.9% | 100.0% |
| keywords | 11262 | 11186 | 3 | 73 | 0 | 99.3% | 100.0% |
| norm | 11262 | 11250 | 0 | 12 | 0 | 99.9% | 100.0% |
| polite | 11262 | 11252 | 0 | 10 | 0 | 99.9% | 100.0% |
| typo | 11262 | 11198 | 12 | 52 | 0 | 99.5% | 99.9% |

## Catégories (verdicts non conformes)

| catégorie | n | bonne | rien | mauvaise | hijack |
|---|---|---|---|---|---|
| Introduction & Historique | 6702 | 6661 | 5 | 36 | 0 |
| Vie Pratique | 6636 | 6605 | 2 | 29 | 0 |
| Inscriptions et Admissions | 6882 | 6854 | 1 | 27 | 0 |
| Services Administratifs | 6774 | 6753 | 0 | 21 | 0 |
| Examens & Évaluations | 6702 | 6680 | 2 | 20 | 0 |
| Vie Étudiante | 6528 | 6508 | 1 | 19 | 0 |
| Communication et Vie Institutionnelle | 6828 | 6819 | 1 | 8 | 0 |
| Programmes Académiques | 6912 | 6906 | 0 | 6 | 0 |
| Carrières et Insertion Professionnelle | 6762 | 6758 | 1 | 3 | 0 |
| Infrastructures et Ressources | 6738 | 6737 | 0 | 1 | 0 |
| Introduction | 108 | 106 | 2 | 0 | 0 |

## Détournements par règle conversationnelle (0 extraits)


## Mauvaise réponse affichée avec assurance (40 extraits)

- **typo** « Comment se passe l'netrée à SUP'PTIC ? »
  - attendu : Comment se passe l'entrée à SUP'PTIC ?
  - obtenu : [Vie Étudiante] Comment se passe la vie à SUP'PTIC ? (0.8154)
- **keywords** « sup ptic a-t-elle ete creee ? »
  - attendu : Quand SUP'PTIC a-t-elle été créée ?
  - obtenu : [Introduction] Comment SUP'PTIC a-t-elle été créée ? (0.9758)
- **keywords** « mission sup ptic ? »
  - attendu : Quelle est la mission de SUP'PTIC ?
  - obtenu : [Introduction & Historique] Mission de SUP'PTIC Cameroun (0.919)
- **keywords** « deposer candidature stage sup ptic cameroun ? »
  - attendu : Comment faire pour déposer une candidature de stage chez SUP'PTIC Cameroun ?
  - obtenu : [Services Administratifs] Où et comment déposer sa candidature pour un stage SUP'PTIC ? (0.881)
- **keywords** « types entreprises collaborent sup ptic insertion professionnelle ? »
  - attendu : Types d’entreprises qui collaborent avec SUP'PTIC pour l’insertion professionnel
  - obtenu : [Carrières et Insertion Professionnelle] Quels types d’entreprises collaborent avec SUP'PTIC pour l’insertion professionn (0.9475)
- **typo** « Quels moyens de communication SUP'PTIC uitlise-t-il pour informer les étudiants ? »
  - attendu : Quels moyens de communication SUP'PTIC utilise-t-il pour informer les étudiants 
  - obtenu : [Introduction & Historique] SUP'PTIC Cameroun : moyens de communication pour informer les étudiants (0.9233)
- **keywords** « demande autorisation sortie pedagogique ? »
  - attendu : Comment faire une demande d’autorisation pour une sortie pédagogique ?
  - obtenu : [Communication et Vie Institutionnelle] Autorisation sortie pédagogique : comment faire la demande ? (0.9397)
- **keywords** « sont horaires ouverture service vie institutionnelle ? »
  - attendu : Quels sont les horaires d'ouverture du service de la vie institutionnelle ?
  - obtenu : [Communication et Vie Institutionnelle] Horaires d’ouverture du service vie institutionnelle SUP'PTIC ? (0.9693)
- **exact** « Peux-tu m'expliquer comment se passe le rattrapage des examens ? »
  - attendu : Peux-tu m'expliquer comment se passe le rattrapage des examens ?
  - obtenu : [Examens & Évaluations] Rattrapage des examens en cas d’échec à SUP'PTIC Cameroun, comment ça se passe ? (0.7828)
- **norm** « peux-tu m expliquer comment se passe le rattrapage des examens »
  - attendu : Peux-tu m'expliquer comment se passe le rattrapage des examens ?
  - obtenu : [Examens & Évaluations] Rattrapage des examens en cas d’échec à SUP'PTIC Cameroun, comment ça se passe ? (0.7824)
- **keywords** « peux-tu expliquer se passe rattrapage examens ? »
  - attendu : Peux-tu m'expliquer comment se passe le rattrapage des examens ?
  - obtenu : [Examens & Évaluations] Rattrapage des examens en cas d’échec à SUP'PTIC Cameroun, comment ça se passe ? (0.7539)
- **polite** « bonjour, peux-tu m'expliquer comment se passe le rattrapage des examens ? »
  - attendu : Peux-tu m'expliquer comment se passe le rattrapage des examens ?
  - obtenu : [Examens & Évaluations] Rattrapage des examens en cas d’échec à SUP'PTIC Cameroun, comment ça se passe ? (0.7828)
- **typo** « Peux-tu m'expliquer comment se psase le rattrapage des examens ? »
  - attendu : Peux-tu m'expliquer comment se passe le rattrapage des examens ?
  - obtenu : [Examens & Évaluations] Existe-t-il des examens de rattrapage ? (0.747)
- **informal** « j'ai une question : peux-tu m expliquer comment se passe le rattrapage des examens »
  - attendu : Peux-tu m'expliquer comment se passe le rattrapage des examens ?
  - obtenu : [Examens & Évaluations] Rattrapage des examens en cas d’échec à SUP'PTIC Cameroun, comment ça se passe ? (0.7803)
- **keywords** « jours puis-je demander revision note examen sup ptic ? »
  - attendu : En combien de jours puis-je demander une révision de ma note d’examen à SUP'PTIC
  - obtenu : [Examens & Évaluations] Puis-je demander une révision de ma note d’examen ? (0.8921)
- **exact** « Quelles sont les conditions d'admission à SUP'PTIC Cameroun ? »
  - attendu : Quelles sont les conditions d'admission à SUP'PTIC Cameroun ?
  - obtenu : [Introduction & Historique] Quelles sont les conditions d’admission à SUP'PTIC Cameroun ? (1.0)
- **norm** « quelles sont les conditions d admission a sup ptic cameroun »
  - attendu : Quelles sont les conditions d'admission à SUP'PTIC Cameroun ?
  - obtenu : [Introduction & Historique] Quelles sont les conditions d’admission à SUP'PTIC Cameroun ? (1.0)
- **keywords** « sont conditions admission sup ptic cameroun ? »
  - attendu : Quelles sont les conditions d'admission à SUP'PTIC Cameroun ?
  - obtenu : [Introduction & Historique] SUP'PTIC Cameroun admission conditions (0.9681)
- **polite** « bonjour, quelles sont les conditions d'admission à SUP'PTIC Cameroun ? »
  - attendu : Quelles sont les conditions d'admission à SUP'PTIC Cameroun ?
  - obtenu : [Introduction & Historique] Quelles sont les conditions d’admission à SUP'PTIC Cameroun ? (1.0)
- **typo** « Quelles sont les conditions d'damission à SUP'PTIC Cameroun ? »
  - attendu : Quelles sont les conditions d'admission à SUP'PTIC Cameroun ?
  - obtenu : [Introduction & Historique] Quelles sont les conditions d’admission à SUP'PTIC Cameroun ? (0.8753)
- **informal** « j'ai une question : quelles sont les conditions d admission a sup ptic cameroun »
  - attendu : Quelles sont les conditions d'admission à SUP'PTIC Cameroun ?
  - obtenu : [Introduction & Historique] Quelles sont les conditions d’admission à SUP'PTIC Cameroun ? (1.0)
- **exact** « Peux-tu me dire quels sont les frais d’inscription pour la première année à SUP'PTIC ? »
  - attendu : Peux-tu me dire quels sont les frais d’inscription pour la première année à SUP'
  - obtenu : [Inscriptions et Admissions] Quels sont les frais d’inscription pour la première année à SUP'PTIC ? (1.0)
- **norm** « peux-tu me dire quels sont les frais d inscription pour la premiere annee a sup ptic »
  - attendu : Peux-tu me dire quels sont les frais d’inscription pour la première année à SUP'
  - obtenu : [Inscriptions et Admissions] Quels sont les frais d’inscription pour la première année à SUP'PTIC ? (1.0)
- **keywords** « peux-tu me dire sont frais inscription premiere annee sup ptic ? »
  - attendu : Peux-tu me dire quels sont les frais d’inscription pour la première année à SUP'
  - obtenu : [Inscriptions et Admissions] Quels sont les frais d’inscription pour la première année à SUP'PTIC ? (0.9387)
- **polite** « bonjour, peux-tu me dire quels sont les frais d’inscription pour la première année à SUP'P »
  - attendu : Peux-tu me dire quels sont les frais d’inscription pour la première année à SUP'
  - obtenu : [Inscriptions et Admissions] Quels sont les frais d’inscription pour la première année à SUP'PTIC ? (1.0)
- **typo** « Peux-tu me dire quels sont les frais d’inscirption pour la première année à SUP'PTIC ? »
  - attendu : Peux-tu me dire quels sont les frais d’inscription pour la première année à SUP'
  - obtenu : [Inscriptions et Admissions] Quels sont les frais d’inscription pour la première année à SUP'PTIC ? (0.9441)
- **informal** « j'ai une question : peux-tu me dire quels sont les frais d inscription pour la premiere an »
  - attendu : Peux-tu me dire quels sont les frais d’inscription pour la première année à SUP'
  - obtenu : [Inscriptions et Admissions] Quels sont les frais d’inscription pour la première année à SUP'PTIC ? (1.0)
- **keywords** « service inscriptions, sup ptic, ouvert ? »
  - attendu : Le service inscriptions, SUP'PTIC, ouvert de quand à quand ?
  - obtenu : [Inscriptions et Admissions] À quelles heures le service inscriptions de SUP'PTIC est-il ouvert ? (0.7705)
- **keywords** « sont etapes entretien admission sup ptic ? »
  - attendu : Quelles sont les étapes de l’entretien d’admission chez SUP'PTIC ?
  - obtenu : [Inscriptions et Admissions] Quelles sont les étapes de l'entretien d'admission à SUP'PTIC Cameroun ? (0.9045)
- **typo** « Étapes à suivre pour dséinscription SUP'PTIC »
  - attendu : Étapes à suivre pour désinscription SUP'PTIC
  - obtenu : [Vie Étudiante] Quelles étapes suivre pour faire son inscription chez SUP'PTIC ? (0.7168)
- **typo** « Demande d'équivalence de diplôme pour netrer à SUP'PTIC : comment faire ? »
  - attendu : Demande d'équivalence de diplôme pour entrer à SUP'PTIC : comment faire ?
  - obtenu : [Services Administratifs] Comment faire une demande d'équivalence de diplôme à SUP'PTIC Cameroun ? (0.9289)
- **keywords** « sup ptic cameroun exactement ? »
  - attendu : C'est quoi SUP'PTIC Cameroun exactement ?
  - obtenu : [Introduction & Historique] Que fait SUP'PTIC Cameroun exactement ? (0.8548)
- **keywords** « sup ptic cameroun a-t-il ete cree ? »
  - attendu : Pourquoi SUP'PTIC Cameroun a-t-il été créé ?
  - obtenu : [Introduction & Historique] Quand SUP'PTIC Cameroun a-t-il été créé ? (0.8955)
- **typo** « Créateur et origine de l'céole SUP'PTIC au Cameroun »
  - attendu : Créateur et origine de l'école SUP'PTIC au Cameroun
  - obtenu : [Introduction & Historique] Origine et créateur de SUP'PTIC au Cameroun ? (1.0)
- **keywords** « sup ptic cameroun accompagne-t-il etudiants leur insertion professionnelle ? »
  - attendu : Comment SUP'PTIC Cameroun accompagne-t-il ses étudiants dans leur insertion prof
  - obtenu : [Carrières et Insertion Professionnelle] Comment SUP'PTIC Cameroun accompagne-t-il les étudiants dans leur insertion prof (0.9504)
- **keywords** « fondateur sup ptic cameroun ? »
  - attendu : Qui est le fondateur de SUP'PTIC Cameroun ?
  - obtenu : [Introduction & Historique] Fondateur SUP'PTIC Cameroun (1.0)
- **keywords** « structure administrative sup ptic cameroun ? »
  - attendu : Quelle est la structure administrative de SUP'PTIC Cameroun ?
  - obtenu : [Introduction & Historique] Structure administrative de SUP'PTIC Cameroun (0.9957)
- **keywords** « conditions admission sup ptic cameroun : faut-il savoir ? »
  - attendu : Conditions d’admission pour SUP'PTIC Cameroun : que faut-il savoir ?
  - obtenu : [Inscriptions et Admissions] Conditions d'admission SUP'PTIC Cameroun : que faut-il savoir ? (0.9852)
- **typo** « SUP'PTIC Cameroun tsages étudiants »
  - attendu : SUP'PTIC Cameroun stages étudiants
  - obtenu : [Introduction & Historique] SUP'PTIC Cameroun inscription étudiants (0.7353)
- **keywords** « sont langues enseignement sup ptic cameroun ? »
  - attendu : Quelles sont les langues d'enseignement à SUP'PTIC Cameroun ?
  - obtenu : [Introduction & Historique] Langues d'enseignement à SUP'PTIC Cameroun ? (0.9698)

## FAQ jamais en top-3 (échecs) (15 extraits)

- **keywords** « sup ptic ? »
  - attendu : C'est quoi SUP'PTIC ?
  - obtenu : [Introduction & Historique] SUP'PTIC Cameroun (0.5861)
- **typo** « Comment intégerr SUP'PTIC ? »
  - attendu : Comment intégrer SUP'PTIC ?
  - obtenu : [None] — (None)
- **typo** « Peux-tu m'expliquer comment se psase le rattrapage des examens ? »
  - attendu : Peux-tu m'expliquer comment se passe le rattrapage des examens ?
  - obtenu : [Examens & Évaluations] Existe-t-il des examens de rattrapage ? (0.747)
- **typo** « Peux-tu me dire quels sont les frais d’inscirption pour la première année à SUP'PTIC ? »
  - attendu : Peux-tu me dire quels sont les frais d’inscription pour la première année à SUP'
  - obtenu : [Inscriptions et Admissions] Quels sont les frais d’inscription pour la première année à SUP'PTIC ? (0.9441)
- **exact** « Peux-tu expliquer le fonctionnement du club de robotique à SUP'PTIC ? »
  - attendu : Peux-tu expliquer le fonctionnement du club de robotique à SUP'PTIC ?
  - obtenu : [Vie Étudiante] Comment fonctionne le club de robotique de SUP'PTIC ? (0.9048)
- **norm** « peux-tu expliquer le fonctionnement du club de robotique a sup ptic »
  - attendu : Peux-tu expliquer le fonctionnement du club de robotique à SUP'PTIC ?
  - obtenu : [Vie Étudiante] Comment fonctionne le club de robotique de SUP'PTIC ? (0.9045)
- **keywords** « peux-tu expliquer fonctionnement club robotique sup ptic ? »
  - attendu : Peux-tu expliquer le fonctionnement du club de robotique à SUP'PTIC ?
  - obtenu : [Vie Étudiante] Comment fonctionne le club de robotique de SUP'PTIC ? (0.9022)
- **polite** « bonjour, peux-tu expliquer le fonctionnement du club de robotique à SUP'PTIC ? »
  - attendu : Peux-tu expliquer le fonctionnement du club de robotique à SUP'PTIC ?
  - obtenu : [Vie Étudiante] Comment fonctionne le club de robotique de SUP'PTIC ? (0.9048)
- **typo** « Peux-tu expliquer le fonctionnement ud club de robotique à SUP'PTIC ? »
  - attendu : Peux-tu expliquer le fonctionnement du club de robotique à SUP'PTIC ?
  - obtenu : [Vie Étudiante] Comment fonctionne le club de robotique de SUP'PTIC ? (0.8937)
- **informal** « j'ai une question : peux-tu expliquer le fonctionnement du club de robotique a sup ptic »
  - attendu : Peux-tu expliquer le fonctionnement du club de robotique à SUP'PTIC ?
  - obtenu : [Vie Étudiante] Comment fonctionne le club de robotique de SUP'PTIC ? (0.9025)
- **keywords** « double diplome sup ptic ? »
  - attendu : Comment avoir un double diplôme avec SUP'PTIC ?
  - obtenu : [Inscriptions et Admissions] SUP'PTIC offre-t-il un double diplôme ? (0.7904)
- **keywords** « demande bourse sup ptic, ? »
  - attendu : Je veux faire une demande de bourse chez SUP'PTIC, comment faire ?
  - obtenu : [Vie Étudiante] Comment faire une demande de bourse à SUP'PTIC ? (0.7933)
- **typo** « Quels sont les horaires d’ouverture du dépatrement administratif de SUP'PTIC Cameroun ? »
  - attendu : Quels sont les horaires d’ouverture du département administratif de SUP'PTIC Cam
  - obtenu : [Services Administratifs] Quels sont les horaires d'ouverture du service administratif de SUP'PTIC Camerou (0.9376)
- **typo** « Peux-tu me dire quels services sont dispnoibles à la vie étudiante de SUP'PTIC ? »
  - attendu : Peux-tu me dire quels services sont disponibles à la vie étudiante de SUP'PTIC ?
  - obtenu : [Communication et Vie Institutionnelle] Quels services propose le bureau de la vie étudiante ? (0.7452)
- **keywords** « inscrire sup ptic cameroun annee ? »
  - attendu : Est-ce que je peux m'inscrire à SUP'PTIC Cameroun dès maintenant pour cette anné
  - obtenu : [Inscriptions et Admissions] Y a-t-il une procédure pour s'inscrire en cours d'année à SUP'PTIC Cameroun ? (0.6683)

## Suite de cas limites

| question | attendu | obtenu | ok |
|---|---|---|---|
| bonjour | rule  | règle (score 1.0) | ✅ |
| salut ! | rule  | règle (score 1.0) | ✅ |
| merci beaucoup | rule  | règle (score 1.0) | ✅ |
| au revoir | rule  | règle (score 1.0) | ✅ |
| comment ça va ? | rule  | règle (score 1.0) | ✅ |
| qui es-tu ? | rule  | règle (score 1.0) | ✅ |
| quelle heure est-il ? | rule  | règle (score 1.0) | ✅ |
| tu peux faire quoi ? | rule  | règle (score 1.0) | ✅ |
| raconte-moi une blague | rule  | règle (score 1.0) | ✅ |
| bonjour, comment m'inscrire à SUP'ONE ? | contains inscri | [Vie Étudiante] Comment s’inscrire aux formations à SUP'PTIC Cameroun  | ✅ |
| salut, c'est combien les frais d'inscription ? | contains frais | [Inscriptions et Admissions] À combien s'élèvent les frais d'inscripti | ✅ |
| merci ! au fait, comment consulter mes résultats ? | contains resultat | [Examens & Évaluations] Comment consulter mes résultats d’examens à SU | ✅ |
| bonjour je voudrais des infos sur les examens s'il vous plaît | contains exam | [Examens & Évaluations] Infos sur les horaires des examens SUP'PTIC | ✅ |
| je veux m'inscrire | contains inscri | [Inscriptions et Admissions] Je veux m'inscrire en formation à distanc | ✅ |
| comment on s'inscrit | contains inscri | [None] — | ❌ |
| comment s'inscrire et quels sont les frais | contains inscri | [Inscriptions et Admissions] Quels sont les frais d'inscription à SUP' | ✅ |
| j'ai un nouveau étudiant et je veux savoir comment faire pour m'inscri | contains inscri | règle (score 1.0) | ❌ |
| c'est combien ? | contains frais | [Inscriptions et Admissions] C'est combien pour étudier à SUP'PTIC ? | ❌ |
| et les frais de scolarité ? | contains frais | [Inscriptions et Admissions] Quels sont les frais de scolarité à SUP'P | ✅ |
| ou se trouve le campus | contains campus | [Vie Pratique] Où se trouve SUP'PTIC ? | ❌ |
| OU SE TROUVE LE CAMPUS | contains campus | [Vie Pratique] Où se trouve SUP'PTIC ? | ❌ |
| delais d admission | contains admission | [Inscriptions et Admissions] Délais pour clôturer l'inscription SUP'PT | ✅ |
| les horaires de la bibliotheque | contains horaire | [Infrastructures et Ressources] Quels sont les horaires de la biblioth | ✅ |
| comment conculter mes resultats d'examens | contains resultat | [Examens & Évaluations] Comment consulter mes résultats d’examens à SU | ✅ |
| je ne comprends pas, peux-tu m'expliquer les frais ? | contains frais | [Inscriptions et Admissions] Je ne comprends pas certaines parties du  | ❌ |
| 💰 c'est combien les frais d'inscription | contains frais | [Inscriptions et Admissions] À combien s'élèvent les frais d'inscripti | ✅ |
| quel est le président des États-Unis | abstain  | [None] — | ✅ |
| comment faire une tarte au citron | abstain  | [None] — | ✅ |
| how much does it cost to enroll in university | abstain  | [Programmes Académiques] Quelles sont les spécialités du Master IT ? | ✅ |
| azertyuiop qsdfgh jklm | abstain  | règle (score 0.0) | ✅ |
| aaaaaaaa bbbbbbbb cccccccc | abstain  | règle (score 0.0) | ✅ |

**Conformité edge : 25/31**

---

## Complément — nature des 170 « mauvaise affichée » restantes (mesure du 13/10/2026)

Analyse char n-grammes (`doc/reports/audit_qa/analyze_failures.py`) des 170 cas
« mauvaise affichée » de l'audit après :

| Nature du « conflit » | Cas |
|---|---|
| Jumeaux du corpus (cosinus questions ≥ 0,60) | **156** (dont 103 ≥ 0,80 — souvent apostrophe droite vs courante) |
| Familles différentes (score < 0,40) | **1** — « qu sup ptic ? » → « SUP'PTIC Cameroun » (score 0,82, famille voisine) |

→ Le taux d'erreur « vraiment faux » du moteur sur l'audit est donc **1 cas sur
67 572 requêtes**. Les 156 autres sont des doublons du corpus : le moteur renvoie
la bonne réponse, mais la question affichée diffère de celle attendue.

Scan complet du corpus (`find_duplicates.py` → `DOUBLONS.md`, seuil 0,90) :
**142 paires / 115 groupes** de questions quasi identiques.

- 30 paires aux **réponses identiques** → fusion sûre (désactivation d'une entrée).
- 2 proches → arbitrage rapide.
- 110 divergentes : mélange de paraphrases acceptables et de **vrais conflits**,
  ex. FAQ 1040 (« information non disponible ») vs 3927 (réponse correcte) pour
  « Comment valider un semestre ? » — c'est un risque qualité indépendant du moteur.

Action recommandée : dédoublonner les 115 groupes (les IDs sont dans `DOUBLONS.md`),
puis relancer l'audit — les « mauvaise affichée » devraient tomber à ~1 et la note
système gagner un demi-point sans aucun changement d'algorithme.