# Audit QA chatbot — 2026-10-10 14:24

- **67572 requêtes** auditées (4 lot(s), 6 reformulations par FAQ)
- Latence find_best_faq : p50 **2.6 ms**, p95 **5.8 ms**
- Bonne FAQ en tête : **67203/67572** (99.5 %), top-3 : **99.9 %**
- Bonne FAQ en tête mais score < 0.68 (bloquée côté front) : **834/67203**

## Métriques par reformulation

| variante | n | bonne_affichée | rien_affiché | mauvaise_affichée | rule_hijack | top1 | top3 |
|---|---|---|---|---|---|---|---|
| exact | 11262 | 11238 | 10 | 14 | 0 | 99.9% | 100.0% |
| informal | 11262 | 10535 | 695 | 7 | 25 | 99.6% | 99.7% |
| keywords | 11262 | 11019 | 93 | 146 | 4 | 98.5% | 99.7% |
| norm | 11262 | 11238 | 10 | 14 | 0 | 99.9% | 100.0% |
| polite | 11262 | 11238 | 10 | 14 | 0 | 99.9% | 100.0% |
| typo | 11262 | 11101 | 68 | 91 | 2 | 99.1% | 99.9% |

## Catégories (verdicts non conformes)

| catégorie | n | bonne | rien | mauvaise | hijack |
|---|---|---|---|---|---|
| Introduction & Historique | 6702 | 6476 | 162 | 59 | 5 |
| Vie Pratique | 6636 | 6507 | 80 | 47 | 2 |
| Inscriptions et Admissions | 6882 | 6731 | 103 | 45 | 3 |
| Services Administratifs | 6774 | 6673 | 58 | 41 | 2 |
| Vie Étudiante | 6528 | 6419 | 73 | 34 | 2 |
| Communication et Vie Institutionnelle | 6828 | 6739 | 65 | 19 | 5 |
| Programmes Académiques | 6912 | 6826 | 64 | 18 | 4 |
| Carrières et Insertion Professionnelle | 6762 | 6658 | 92 | 9 | 3 |
| Examens & Évaluations | 6702 | 6631 | 60 | 11 | 0 |
| Infrastructures et Ressources | 6738 | 6613 | 119 | 2 | 4 |
| Introduction | 108 | 96 | 10 | 1 | 1 |

## Détournements par règle conversationnelle (25 extraits)

- **typo** « Où trouver le lpan d'accès ? »
  - attendu : Où trouver le plan d'accès ?
  - obtenu : [conversationnel] Où trouver le lpan d'accès ? (1.0)
- **informal** « j'ai une question : quelle est la periode typique des internships chez sup ptic cameroun »
  - attendu : Quelle est la période typique des internships chez SUP'PTIC Cameroun ?
  - obtenu : [conversationnel] j'ai une question : quelle est la periode typique des internships chez sup ptic  (1.0)
- **keywords** « acces archives messages communications sup ptic, ? »
  - attendu : Accès aux archives des messages et communications de SUP'PTIC, comment faire ?
  - obtenu : [conversationnel] acces archives messages communications sup ptic, ? (1.0)
- **informal** « j'ai une question : bibliotheque sup ptic : mode d acces pour les etudiants »
  - attendu : Bibliothèque SUP'PTIC : mode d'accès pour les étudiants ?
  - obtenu : [conversationnel] j'ai une question : bibliotheque sup ptic : mode d acces pour les etudiants (1.0)
- **informal** « j'ai une question : les cours sup ptic sont-ils accompagnes de materiel en ligne »
  - attendu : Les cours SUP'PTIC sont-ils accompagnés de matériel en ligne ?
  - obtenu : [conversationnel] j'ai une question : les cours sup ptic sont-ils accompagnes de materiel en ligne (1.0)
- **informal** « j'ai une question : quelle est l histoire de sup ptic »
  - attendu : Quelle est l'histoire de SUP'PTIC ?
  - obtenu : [conversationnel] j'ai une question : quelle est l histoire de sup ptic (1.0)
- **informal** « j'ai une question : comment sup ptic aide-t-il a developper le leadership chez les etudian »
  - attendu : Comment SUP'PTIC aide-t-il à développer le leadership chez les étudiants ?
  - obtenu : [conversationnel] j'ai une question : comment sup ptic aide-t-il a developper le leadership chez l (1.0)
- **informal** « j'ai une question : capacite d accueil des salles d amphi sur le campus sup ptic cameroun »
  - attendu : Capacité d’accueil des salles d’amphi sur le campus SUP'PTIC Cameroun ?
  - obtenu : [conversationnel] j'ai une question : capacite d accueil des salles d amphi sur le campus sup ptic (1.0)
- **informal** « j'ai une question : comment acceder a la bibliotheque de sup ptic cameroun »
  - attendu : Comment accéder à la bibliothèque de SUP'PTIC Cameroun ?
  - obtenu : [conversationnel] j'ai une question : comment acceder a la bibliotheque de sup ptic cameroun (1.0)
- **informal** « j'ai une question : quels types d evaluations pour etre accepte a sup ptic »
  - attendu : Quels types d'évaluations pour être accepté à SUP'PTIC ?
  - obtenu : [conversationnel] j'ai une question : quels types d evaluations pour etre accepte a sup ptic (1.0)
- **informal** « j'ai une question : comment postuler a plusieurs programmes a sup ptic »
  - attendu : Comment postuler à plusieurs programmes à SUP'PTIC ?
  - obtenu : [conversationnel] j'ai une question : comment postuler a plusieurs programmes a sup ptic (1.0)
- **informal** « j'ai une question : quels types de formation propose sup ptic cameroun »
  - attendu : Quels types de formation propose SUP'PTIC Cameroun ?
  - obtenu : [conversationnel] j'ai une question : quels types de formation propose sup ptic cameroun (1.0)
- **informal** « j'ai une question : duree typique des cours a sup ptic cameroun »
  - attendu : Durée typique des cours à SUP'PTIC Cameroun
  - obtenu : [conversationnel] j'ai une question : duree typique des cours a sup ptic cameroun (1.0)
- **informal** « j'ai une question : programme sup ptic : formation en ethique professionnelle »
  - attendu : Programme SUP'PTIC : formation en éthique professionnelle ?
  - obtenu : [conversationnel] j'ai une question : programme sup ptic : formation en ethique professionnelle (1.0)
- **keywords** « obtenir attestation ? »
  - attendu : Comment obtenir une attestation ?
  - obtenu : [conversationnel] obtenir attestation ? (1.0)
- **keywords** « leadership etudiant : role sup ptic accompagnement competences. »
  - attendu : Leadership étudiant : rôle de SUP'PTIC dans l’accompagnement vers ces compétence
  - obtenu : [conversationnel] leadership etudiant : role sup ptic accompagnement competences. (1.0)
- **keywords** « acceder documents communications archives sup ptic ? »
  - attendu : Comment accéder aux documents et communications archivés de SUP'PTIC ?
  - obtenu : [conversationnel] acceder documents communications archives sup ptic ? (1.0)
- **typo** « Comment accéder aux documents et comumnications archivés de SUP'PTIC ? »
  - attendu : Comment accéder aux documents et communications archivés de SUP'PTIC ?
  - obtenu : [conversationnel] Comment accéder aux documents et comumnications archivés de SUP'PTIC ? (1.0)
- **informal** « j'ai une question : comment acceder aux documents et communications archives de sup ptic »
  - attendu : Comment accéder aux documents et communications archivés de SUP'PTIC ?
  - obtenu : [conversationnel] j'ai une question : comment acceder aux documents et communications archives de  (1.0)
- **informal** « j'ai une question : quelle est la capacite d accueil des amphitheatres de sup ptic »
  - attendu : Quelle est la capacité d'accueil des amphithéâtres de SUP'PTIC ?
  - obtenu : [conversationnel] j'ai une question : quelle est la capacite d accueil des amphitheatres de sup pt (1.0)
- **informal** « j'ai une question : accompagnement professionnel des etudiants chez sup ptic cameroun »
  - attendu : Accompagnement professionnel des étudiants chez SUP'PTIC Cameroun
  - obtenu : [conversationnel] j'ai une question : accompagnement professionnel des etudiants chez sup ptic cam (1.0)
- **informal** « j'ai une question : origines geographiques des etudiants de sup ptic cameroun. »
  - attendu : Origines géographiques des étudiants de SUP'PTIC Cameroun.
  - obtenu : [conversationnel] j'ai une question : origines geographiques des etudiants de sup ptic cameroun. (1.0)
- **informal** « j'ai une question : evenements historiques sup ptic cameroun »
  - attendu : Evénements historiques SUP'PTIC Cameroun
  - obtenu : [conversationnel] j'ai une question : evenements historiques sup ptic cameroun (1.0)
- **informal** « j'ai une question : sup ptic a-t-elle des accords avec des entreprises pour enrichir les f »
  - attendu : SUP'PTIC a-t-elle des accords avec des entreprises pour enrichir les formations 
  - obtenu : [conversationnel] j'ai une question : sup ptic a-t-elle des accords avec des entreprises pour enri (1.0)
- **informal** « j'ai une question : y a-t-il des sessions d orientation ou de mentorship pour les nouveaux »
  - attendu : Y a-t-il des sessions d’orientation ou de mentorship pour les nouveaux à SUP'PTI
  - obtenu : [conversationnel] j'ai une question : y a-t-il des sessions d orientation ou de mentorship pour le (1.0)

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
- **keywords** « types entreprises collaborent sup ptic insertion professionnelle ? »
  - attendu : Types d’entreprises qui collaborent avec SUP'PTIC pour l’insertion professionnel
  - obtenu : [Carrières et Insertion Professionnelle] Quels types d’entreprises collaborent avec SUP'PTIC pour l’insertion professionn (0.8424)
- **typo** « Quels moyens de communication SUP'PTIC uitlise-t-il pour informer les étudiants ? »
  - attendu : Quels moyens de communication SUP'PTIC utilise-t-il pour informer les étudiants 
  - obtenu : [Introduction & Historique] SUP'PTIC Cameroun : moyens de communication pour informer les étudiants (0.9233)
- **keywords** « demande autorisation sortie pedagogique ? »
  - attendu : Comment faire une demande d’autorisation pour une sortie pédagogique ?
  - obtenu : [Communication et Vie Institutionnelle] Autorisation sortie pédagogique : comment faire la demande ? (0.9144)
- **keywords** « sont horaires ouverture service vie institutionnelle ? »
  - attendu : Quels sont les horaires d'ouverture du service de la vie institutionnelle ?
  - obtenu : [Communication et Vie Institutionnelle] Horaires d’ouverture du service vie institutionnelle SUP'PTIC ? (0.9187)
- **keywords** « sup ptic propose-t-il soutien psychologique acceder ? »
  - attendu : SUP'PTIC propose-t-il un soutien psychologique et comment y accéder ?
  - obtenu : [Communication et Vie Institutionnelle] SUP'PTIC propose-t-il un soutien psychologique aux étudiants ? (0.8811)
- **keywords** « sont delais publication resultats apres examens ? »
  - attendu : Quels sont les délais pour la publication des résultats après les examens ?
  - obtenu : [Examens & Évaluations] Délais de publication des résultats après les examens SUP'PTIC. (0.928)
- **keywords** « fonctionnement controle continu sup ptic ? »
  - attendu : Quel est le fonctionnement du contrôle continu à SUP'PTIC ?
  - obtenu : [Examens & Évaluations] Fonctionnement du contrôle continu chez SUP'PTIC Cameroun. (0.8991)
- **exact** « Quelles sont les conditions d'admission à SUP'PTIC Cameroun ? »
  - attendu : Quelles sont les conditions d'admission à SUP'PTIC Cameroun ?
  - obtenu : [Introduction & Historique] Quelles sont les conditions d’admission à SUP'PTIC Cameroun ? (1.0)
- **norm** « quelles sont les conditions d admission a sup ptic cameroun »
  - attendu : Quelles sont les conditions d'admission à SUP'PTIC Cameroun ?
  - obtenu : [Introduction & Historique] Quelles sont les conditions d’admission à SUP'PTIC Cameroun ? (1.0)
- **keywords** « sont conditions admission sup ptic cameroun ? »
  - attendu : Quelles sont les conditions d'admission à SUP'PTIC Cameroun ?
  - obtenu : [Introduction & Historique] SUP'PTIC Cameroun admission conditions (0.9407)
- **polite** « bonjour, quelles sont les conditions d'admission à SUP'PTIC Cameroun ? »
  - attendu : Quelles sont les conditions d'admission à SUP'PTIC Cameroun ?
  - obtenu : [Introduction & Historique] Quelles sont les conditions d’admission à SUP'PTIC Cameroun ? (1.0)
- **typo** « Quelles sont les conditions d'damission à SUP'PTIC Cameroun ? »
  - attendu : Quelles sont les conditions d'admission à SUP'PTIC Cameroun ?
  - obtenu : [Introduction & Historique] Quelles sont les conditions d’admission à SUP'PTIC Cameroun ? (0.8365)
- **keywords** « service inscriptions, sup ptic, ouvert ? »
  - attendu : Le service inscriptions, SUP'PTIC, ouvert de quand à quand ?
  - obtenu : [Inscriptions et Admissions] À quelles heures le service inscriptions de SUP'PTIC est-il ouvert ? (0.7705)
- **keywords** « sont etapes entretien admission sup ptic ? »
  - attendu : Quelles sont les étapes de l’entretien d’admission chez SUP'PTIC ?
  - obtenu : [Inscriptions et Admissions] Quelles sont les étapes de l'entretien d'admission à SUP'PTIC Cameroun ? (0.8925)
- **keywords** « procedure obtenir certificat scolarite sup ptic ? »
  - attendu : Quelle est la procédure pour obtenir un certificat de scolarité à SUP'PTIC ?
  - obtenu : [Services Administratifs] Procédure pour obtenir un certificat de scolarité à SUP'PTIC Cameroun. (0.9011)
- **exact** « SUP'PTIC formations : quels profils sont acceptés ou recommandés ? »
  - attendu : SUP'PTIC formations : quels profils sont acceptés ou recommandés ?
  - obtenu : [Inscriptions et Admissions] Quels sont les profils recommandés pour les formations à SUP'PTIC ? (0.8985)
- **norm** « sup ptic formations : quels profils sont acceptes ou recommandes »
  - attendu : SUP'PTIC formations : quels profils sont acceptés ou recommandés ?
  - obtenu : [Inscriptions et Admissions] Quels sont les profils recommandés pour les formations à SUP'PTIC ? (0.8985)
- **keywords** « sup ptic formations : profils sont acceptes recommandes ? »
  - attendu : SUP'PTIC formations : quels profils sont acceptés ou recommandés ?
  - obtenu : [Inscriptions et Admissions] Quels sont les profils recommandés pour les formations à SUP'PTIC ? (0.899)
- **polite** « bonjour, sUP'PTIC formations : quels profils sont acceptés ou recommandés ? »
  - attendu : SUP'PTIC formations : quels profils sont acceptés ou recommandés ?
  - obtenu : [Inscriptions et Admissions] Quels sont les profils recommandés pour les formations à SUP'PTIC ? (0.8985)
- **typo** « SUP'PTIC formations : quels profisl sont acceptés ou recommandés ? »
  - attendu : SUP'PTIC formations : quels profils sont acceptés ou recommandés ?
  - obtenu : [Inscriptions et Admissions] Quels sont les profils recommandés pour les formations à SUP'PTIC ? (0.7409)
- **keywords** « sont justificatifs demandes sup ptic cameroun inscription ? »
  - attendu : Quels sont les justificatifs demandés par SUP'PTIC Cameroun pour l'inscription ?
  - obtenu : [Services Administratifs] Quels sont les justificatifs demandés pour l'inscription à SUP'PTIC ? (0.9138)
- **typo** « En cas de perte du mot de passe, comment ertrouver son accès à l’espace candidat ? »
  - attendu : En cas de perte du mot de passe, comment retrouver son accès à l’espace candidat
  - obtenu : [Inscriptions et Admissions] Comment procéder en cas de perte du mot de passe pour accéder à son espace candi (0.8602)
- **typo** « SUP'PTIC accueille-t-elle les perosnnes en situation de handicap ? »
  - attendu : SUP'PTIC accueille-t-elle les personnes en situation de handicap ?
  - obtenu : [Vie Pratique] SUP'PTIC propose-t-elle des aménagements pour les étudiants en situation de hand (0.7403)
- **typo** « Étapes à suivre pour dséinscription SUP'PTIC »
  - attendu : Étapes à suivre pour désinscription SUP'PTIC
  - obtenu : [Examens & Évaluations] Inscription aux examens SUP'PTIC Cameroun : étapes à suivre. (0.6878)
- **typo** « Demande d'équivalence de diplôme pour netrer à SUP'PTIC : comment faire ? »
  - attendu : Demande d'équivalence de diplôme pour entrer à SUP'PTIC : comment faire ?
  - obtenu : [Services Administratifs] Comment faire une demande d'équivalence de diplôme à SUP'PTIC Cameroun ? (0.9289)
- **keywords** « sup ptic cameroun a-t-il ete cree ? »
  - attendu : Pourquoi SUP'PTIC Cameroun a-t-il été créé ?
  - obtenu : [Introduction & Historique] Quand SUP'PTIC Cameroun a-t-il été créé ? (0.8955)
- **typo** « Créateur et origine de l'céole SUP'PTIC au Cameroun »
  - attendu : Créateur et origine de l'école SUP'PTIC au Cameroun
  - obtenu : [Introduction & Historique] Origine et créateur de SUP'PTIC au Cameroun ? (1.0)
- **typo** « SUP'PTIC Cameroun, histoire et véolution depuis sa création. »
  - attendu : SUP'PTIC Cameroun, histoire et évolution depuis sa création.
  - obtenu : [Introduction & Historique] SUP'PTIC Cameroun, défis depuis sa création (0.8097)
- **typo** « Quels diplômes peut-on obtenir en téudiant à SUP'PTIC Cameroun ? »
  - attendu : Quels diplômes peut-on obtenir en étudiant à SUP'PTIC Cameroun ?
  - obtenu : [Services Administratifs] Quels diplômes peut-on obtenir à SUP'PTIC Cameroun ? (0.9599)
- **typo** « Quels types de formateurs interveinnent chez SUP'PTIC Cameroun ? »
  - attendu : Quels types de formateurs interviennent chez SUP'PTIC Cameroun ?
  - obtenu : [Introduction & Historique] Formateurs SUP'PTIC Cameroun (0.8369)
- **keywords** « sup ptic cameroun accompagne-t-il etudiants leur insertion professionnelle ? »
  - attendu : Comment SUP'PTIC Cameroun accompagne-t-il ses étudiants dans leur insertion prof
  - obtenu : [Carrières et Insertion Professionnelle] Comment SUP'PTIC Cameroun accompagne-t-il les étudiants dans leur insertion prof (0.7778)
- **keywords** « sup ptic cameroun propose soutien psychologique etudiants ? »
  - attendu : Est-ce que SUP'PTIC Cameroun propose un soutien psychologique pour ses étudiants
  - obtenu : [Communication et Vie Institutionnelle] SUP'PTIC propose-t-il un soutien psychologique aux étudiants ? (0.8602)
- **keywords** « fondateur sup ptic cameroun ? »
  - attendu : Qui est le fondateur de SUP'PTIC Cameroun ?
  - obtenu : [Introduction & Historique] Fondateur SUP'PTIC Cameroun (1.0)
- **keywords** « structure administrative sup ptic cameroun ? »
  - attendu : Quelle est la structure administrative de SUP'PTIC Cameroun ?
  - obtenu : [Introduction & Historique] Structure administrative de SUP'PTIC Cameroun (0.9788)
- **keywords** « conditions admission sup ptic cameroun : faut-il savoir ? »
  - attendu : Conditions d’admission pour SUP'PTIC Cameroun : que faut-il savoir ?
  - obtenu : [Inscriptions et Admissions] Conditions d'admission SUP'PTIC Cameroun : que faut-il savoir ? (0.9469)
- **typo** « SUP'PTIC Cameroun tsages étudiants »
  - attendu : SUP'PTIC Cameroun stages étudiants
  - obtenu : [Introduction & Historique] SUP'PTIC Cameroun inscription étudiants (0.7353)
- **keywords** « sont langues enseignement sup ptic cameroun ? »
  - attendu : Quelles sont les langues d'enseignement à SUP'PTIC Cameroun ?
  - obtenu : [Introduction & Historique] Langues d'enseignement à SUP'PTIC Cameroun ? (0.9528)

## FAQ jamais en top-3 (échecs) (60 extraits)

- **keywords** « sup ptic ? »
  - attendu : C'est quoi SUP'PTIC ?
  - obtenu : [Introduction & Historique] SUP'PTIC Cameroun (0.5861)
- **informal** « j'ai une question : c est quoi sup ptic »
  - attendu : C'est quoi SUP'PTIC ?
  - obtenu : [None] — (None)
- **typo** « Comment intégerr SUP'PTIC ? »
  - attendu : Comment intégrer SUP'PTIC ?
  - obtenu : [None] — (None)
- **informal** « j'ai une question : comment integrer sup ptic »
  - attendu : Comment intégrer SUP'PTIC ?
  - obtenu : [None] — (None)
- **informal** « j'ai une question : quelles infrastructures y a-t-il a sup ptic »
  - attendu : Quelles infrastructures y a-t-il à SUP'PTIC ?
  - obtenu : [None] — (None)
- **typo** « Comment contacetr SUP'PTIC ? »
  - attendu : Comment contacter SUP'PTIC ?
  - obtenu : [None] — (None)
- **informal** « j'ai une question : comment contacter sup ptic »
  - attendu : Comment contacter SUP'PTIC ?
  - obtenu : [None] — (None)
- **typo** « Où trouver le lpan d'accès ? »
  - attendu : Où trouver le plan d'accès ?
  - obtenu : [conversationnel] Où trouver le lpan d'accès ? (1.0)
- **keywords** « periode typique internships sup ptic cameroun ? »
  - attendu : Quelle est la période typique des internships chez SUP'PTIC Cameroun ?
  - obtenu : [Examens & Évaluations] Gestion du stress en période d’examens à SUP'PTIC Cameroun. (0.5846)
- **informal** « j'ai une question : quelle est la periode typique des internships chez sup ptic cameroun »
  - attendu : Quelle est la période typique des internships chez SUP'PTIC Cameroun ?
  - obtenu : [conversationnel] j'ai une question : quelle est la periode typique des internships chez sup ptic  (1.0)
- **keywords** « reconversion sup ptic, accessible ? »
  - attendu : Faire une reconversion chez SUP'PTIC, est-ce accessible ?
  - obtenu : [Carrières et Insertion Professionnelle] Est-il possible de faire une reconversion professionnelle à SUP'PTIC ? (0.6347)
- **keywords** « acces archives messages communications sup ptic, ? »
  - attendu : Accès aux archives des messages et communications de SUP'PTIC, comment faire ?
  - obtenu : [conversationnel] acces archives messages communications sup ptic, ? (1.0)
- **keywords** « demande autorisation sortie pedagogique ? »
  - attendu : Comment faire une demande d’autorisation pour une sortie pédagogique ?
  - obtenu : [Communication et Vie Institutionnelle] Autorisation sortie pédagogique : comment faire la demande ? (0.9144)
- **keywords** « places accueillir amphitheatres sup ptic cameroun ? »
  - attendu : Combien de places peuvent accueillir les amphithéâtres de SUP'PTIC Cameroun ?
  - obtenu : [Inscriptions et Admissions] Admission professionnelle en cours d’emploi : y a-t-il des places à SUP'PTIC ? (0.545)
- **informal** « j'ai une question : bibliotheque sup ptic : mode d acces pour les etudiants »
  - attendu : Bibliothèque SUP'PTIC : mode d'accès pour les étudiants ?
  - obtenu : [conversationnel] j'ai une question : bibliotheque sup ptic : mode d acces pour les etudiants (1.0)
- **keywords** « savoir sup ptic cameroun, ? »
  - attendu : Je voudrais en savoir plus sur SUP'PTIC Cameroun, c'est quoi ?
  - obtenu : [Inscriptions et Admissions] Conditions d'admission SUP'PTIC Cameroun : que faut-il savoir ? (0.5361)
- **informal** « j'ai une question : sup ptic cameroun stages etudiants »
  - attendu : SUP'PTIC Cameroun stages étudiants
  - obtenu : [None] — (None)
- **keywords** « accepte premier cycle sup ptic ? »
  - attendu : Comment être accepté en premier cycle à SUP'PTIC ?
  - obtenu : [Programmes Académiques] Formations disponibles en premier cycle à SUP'PTIC Cameroun ? (0.6676)
- **informal** « j'ai une question : les cours sup ptic sont-ils accompagnes de materiel en ligne »
  - attendu : Les cours SUP'PTIC sont-ils accompagnés de matériel en ligne ?
  - obtenu : [conversationnel] j'ai une question : les cours sup ptic sont-ils accompagnes de materiel en ligne (1.0)
- **keywords** « signaler perte carte etudiant sup ptic, ? »
  - attendu : Je veux signaler la perte de ma carte d'étudiant à SUP'PTIC, comment faire ?
  - obtenu : [Vie Étudiante] Quelle procédure pour signaler la perte de ma carte d’étudiant à SUP'PTIC ? (0.7761)
- **keywords** « histoire sup ptic ? »
  - attendu : Quelle est l'histoire de SUP'PTIC ?
  - obtenu : [Introduction & Historique] SUP'PTIC Cameroun (0.5861)
- **informal** « j'ai une question : quelle est l histoire de sup ptic »
  - attendu : Quelle est l'histoire de SUP'PTIC ?
  - obtenu : [conversationnel] j'ai une question : quelle est l histoire de sup ptic (1.0)
- **typo** « Comment SUP'PTIC aide-t-il à développre le leadership chez les étudiants ? »
  - attendu : Comment SUP'PTIC aide-t-il à développer le leadership chez les étudiants ?
  - obtenu : [Carrières et Insertion Professionnelle] Quels sont les outils ou programmes SUP'PTIC utilise pour former des leaders che (0.5296)
- **informal** « j'ai une question : comment sup ptic aide-t-il a developper le leadership chez les etudian »
  - attendu : Comment SUP'PTIC aide-t-il à développer le leadership chez les étudiants ?
  - obtenu : [conversationnel] j'ai une question : comment sup ptic aide-t-il a developper le leadership chez l (1.0)
- **keywords** « scolarite sup ptic accessible ? »
  - attendu : Quand est-ce que la scolarité de SUP'PTIC est accessible ?
  - obtenu : [Inscriptions et Admissions] Quels sont les frais de scolarité à SUP'PTIC ? (0.6019)
- **informal** « j'ai une question : capacite d accueil des salles d amphi sur le campus sup ptic cameroun »
  - attendu : Capacité d’accueil des salles d’amphi sur le campus SUP'PTIC Cameroun ?
  - obtenu : [conversationnel] j'ai une question : capacite d accueil des salles d amphi sur le campus sup ptic (1.0)
- **informal** « j'ai une question : comment acceder a la bibliotheque de sup ptic cameroun »
  - attendu : Comment accéder à la bibliothèque de SUP'PTIC Cameroun ?
  - obtenu : [conversationnel] j'ai une question : comment acceder a la bibliotheque de sup ptic cameroun (1.0)
- **typo** « Quels sont les critères de sélectoin pour l’admission à SUP'PTIC ? »
  - attendu : Quels sont les critères de sélection pour l’admission à SUP'PTIC ?
  - obtenu : [Vie Pratique] Quels sont les critères d’admission à SUP'PTIC Cameroun ? (0.9106)
- **keywords** « double diplome sup ptic ? »
  - attendu : Comment avoir un double diplôme avec SUP'PTIC ?
  - obtenu : [Inscriptions et Admissions] SUP'PTIC offre-t-il un double diplôme ? (0.7889)
- **keywords** « types evaluations accepte sup ptic ? »
  - attendu : Quels types d'évaluations pour être accepté à SUP'PTIC ?
  - obtenu : [Examens & Évaluations] Évaluations en équipe à SUP'PTIC, quelles sont les modalités ? (0.5339)
- **informal** « j'ai une question : quels types d evaluations pour etre accepte a sup ptic »
  - attendu : Quels types d'évaluations pour être accepté à SUP'PTIC ?
  - obtenu : [conversationnel] j'ai une question : quels types d evaluations pour etre accepte a sup ptic (1.0)
- **informal** « j'ai une question : comment postuler a plusieurs programmes a sup ptic »
  - attendu : Comment postuler à plusieurs programmes à SUP'PTIC ?
  - obtenu : [conversationnel] j'ai une question : comment postuler a plusieurs programmes a sup ptic (1.0)
- **informal** « j'ai une question : quels types de formation propose sup ptic cameroun »
  - attendu : Quels types de formation propose SUP'PTIC Cameroun ?
  - obtenu : [conversationnel] j'ai une question : quels types de formation propose sup ptic cameroun (1.0)
- **informal** « j'ai une question : sup ptic cameroun inscription etudiants »
  - attendu : SUP'PTIC Cameroun inscription étudiants
  - obtenu : [None] — (None)
- **informal** « j'ai une question : sup ptic cameroun »
  - attendu : SUP'PTIC Cameroun
  - obtenu : [None] — (None)
- **informal** « j'ai une question : duree typique des cours a sup ptic cameroun »
  - attendu : Durée typique des cours à SUP'PTIC Cameroun
  - obtenu : [conversationnel] j'ai une question : duree typique des cours a sup ptic cameroun (1.0)
- **informal** « j'ai une question : programme sup ptic : formation en ethique professionnelle »
  - attendu : Programme SUP'PTIC : formation en éthique professionnelle ?
  - obtenu : [conversationnel] j'ai une question : programme sup ptic : formation en ethique professionnelle (1.0)
- **keywords** « demande bourse sup ptic, ? »
  - attendu : Je veux faire une demande de bourse chez SUP'PTIC, comment faire ?
  - obtenu : [Vie Étudiante] Comment faire une demande de bourse à SUP'PTIC ? (0.7933)
- **informal** « j'ai une question : sup ptic cameroun : comment acceder a l attestation de scolarite »
  - attendu : SUP'PTIC Cameroun : comment accéder à l'attestation de scolarité ?
  - obtenu : [Vie Pratique] Comment obtenir une attestation de scolarité à SUP'PTIC Cameroun? (0.5612)
- **keywords** « service administratif sup ptic accompagne-t-il etudiants visa ? »
  - attendu : Comment le service administratif de SUP'PTIC accompagne-t-il les étudiants pour 
  - obtenu : [Services Administratifs] Accompagnement service administratif pour visa étudiant à SUP'PTIC (0.7435)
- **keywords** « securite sociale etudiante : service administratif occupe inscription ? »
  - attendu : Sécurité sociale étudiante : est-ce que le service administratif s'occupe de l'i
  - obtenu : [Services Administratifs] Aide du service administratif pour l'inscription sécurité sociale étudiante à SU (0.8696)
- **keywords** « joindre service administratif sup ptic cameroun, ? »
  - attendu : Je veux joindre le service administratif de SUP'PTIC Cameroun, comment faire ?
  - obtenu : [Services Administratifs] Comment joindre le service administratif de SUP'PTIC ? (0.8814)
- **informal** « j'ai une question : il y a des stages a sup ptic »
  - attendu : Il y a des stages à SUP'PTIC ?
  - obtenu : [None] — (None)
- **keywords** « obtenir attestation ? »
  - attendu : Comment obtenir une attestation ?
  - obtenu : [conversationnel] obtenir attestation ? (1.0)
- **keywords** « leadership etudiant : role sup ptic accompagnement competences. »
  - attendu : Leadership étudiant : rôle de SUP'PTIC dans l’accompagnement vers ces compétence
  - obtenu : [conversationnel] leadership etudiant : role sup ptic accompagnement competences. (1.0)
- **keywords** « obtenir certificat scolarite sup ptic ? »
  - attendu : Où et comment obtenir son certificat de scolarité chez SUP'PTIC ?
  - obtenu : [Vie Étudiante] Comment obtenir un certificat de scolarité pour SUP'PTIC Cameroun ? (0.8487)
- **keywords** « acceder documents communications archives sup ptic ? »
  - attendu : Comment accéder aux documents et communications archivés de SUP'PTIC ?
  - obtenu : [conversationnel] acceder documents communications archives sup ptic ? (1.0)
- **typo** « Comment accéder aux documents et comumnications archivés de SUP'PTIC ? »
  - attendu : Comment accéder aux documents et communications archivés de SUP'PTIC ?
  - obtenu : [conversationnel] Comment accéder aux documents et comumnications archivés de SUP'PTIC ? (1.0)
- **informal** « j'ai une question : comment acceder aux documents et communications archives de sup ptic »
  - attendu : Comment accéder aux documents et communications archivés de SUP'PTIC ?
  - obtenu : [conversationnel] j'ai une question : comment acceder aux documents et communications archives de  (1.0)
- **keywords** « capacite accueil amphitheatres sup ptic ? »
  - attendu : Quelle est la capacité d'accueil des amphithéâtres de SUP'PTIC ?
  - obtenu : [Infrastructures et Ressources] Parking campus SUP'PTIC – accès et capacité (0.6085)
- **informal** « j'ai une question : quelle est la capacite d accueil des amphitheatres de sup ptic »
  - attendu : Quelle est la capacité d'accueil des amphithéâtres de SUP'PTIC ?
  - obtenu : [conversationnel] j'ai une question : quelle est la capacite d accueil des amphitheatres de sup pt (1.0)
- **keywords** « ete accepte sup ptic cameroun ? »
  - attendu : Comment être sûr d’avoir été accepté à SUP'PTIC Cameroun ?
  - obtenu : [Introduction & Historique] SUP'PTIC Cameroun a été fondé en ... ? (0.6444)
- **keywords** « histoire sup ptic cameroun : annee creation »
  - attendu : Histoire de SUP'PTIC Cameroun : année de sa création
  - obtenu : [Introduction & Historique] Année de création SUP'PTIC Cameroun (0.9714)
- **informal** « j'ai une question : accompagnement professionnel des etudiants chez sup ptic cameroun »
  - attendu : Accompagnement professionnel des étudiants chez SUP'PTIC Cameroun
  - obtenu : [conversationnel] j'ai une question : accompagnement professionnel des etudiants chez sup ptic cam (1.0)
- **informal** « j'ai une question : origines geographiques des etudiants de sup ptic cameroun. »
  - attendu : Origines géographiques des étudiants de SUP'PTIC Cameroun.
  - obtenu : [conversationnel] j'ai une question : origines geographiques des etudiants de sup ptic cameroun. (1.0)
- **keywords** « fondateur historique sup ptic cameroun, ? »
  - attendu : Le fondateur historique de SUP'PTIC Cameroun, c'est qui ?
  - obtenu : [Introduction & Historique] Fondateur SUP'PTIC Cameroun (1.0)
- **informal** « j'ai une question : evenements historiques sup ptic cameroun »
  - attendu : Evénements historiques SUP'PTIC Cameroun
  - obtenu : [conversationnel] j'ai une question : evenements historiques sup ptic cameroun (1.0)
- **informal** « j'ai une question : sup ptic a-t-elle des accords avec des entreprises pour enrichir les f »
  - attendu : SUP'PTIC a-t-elle des accords avec des entreprises pour enrichir les formations 
  - obtenu : [conversationnel] j'ai une question : sup ptic a-t-elle des accords avec des entreprises pour enri (1.0)
- **keywords** « conge academique, sont conditions sup ptic ? »
  - attendu : Je voudrais faire un congé académique, quelles sont les conditions à SUP'PTIC ?
  - obtenu : [Services Administratifs] Quelles sont les conditions pour obtenir un congé académique ? (0.807)
- **typo** « Quels sont les horaires d’ouverture du dépatrement administratif de SUP'PTIC Cameroun ? »
  - attendu : Quels sont les horaires d’ouverture du département administratif de SUP'PTIC Cam
  - obtenu : [Services Administratifs] Quels sont les horaires d'ouverture du service administratif de SUP'PTIC Camerou (0.9376)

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
| bonjour je voudrais des infos sur les examens s'il vous plaît | contains exam | règle (score 1.0) | ❌ |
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
| je ne comprends pas, peux-tu m'expliquer les frais ? | contains frais | règle (score 1.0) | ❌ |
| 💰 c'est combien les frais d'inscription | contains frais | [Inscriptions et Admissions] À combien s'élèvent les frais d'inscripti | ✅ |
| quel est le président des États-Unis | abstain  | [None] — | ✅ |
| comment faire une tarte au citron | abstain  | [None] — | ✅ |
| how much does it cost to enroll in university | abstain  | [Programmes Académiques] Quelles sont les spécialités du Master IT ? | ✅ |
| azertyuiop qsdfgh jklm | abstain  | règle (score 1.0) | ✅ |
| aaaaaaaa bbbbbbbb cccccccc | abstain  | règle (score 1.0) | ✅ |

**Conformité edge : 24/31**
