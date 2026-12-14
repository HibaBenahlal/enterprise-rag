"""Generate data/evaluation/questions.json (>=100) from the corpus FACTS —
ground truth comes from the source data, never from the evaluated retriever.

Split: questions 1..70 = dev, 71..end = final_test (field `split`).
No-answer questions (answerable=false) have no supporting excerpts."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from corpus_data import FACTS

OUT = Path(__file__).resolve().parent.parent / "data" / "evaluation" / "questions.json"

# (question, expected_answer, relevant_files, wrong_if_any, role)
FACTUAL = [
    ("Combien de jours de congé annuel un salarié acquiert-il par an chez Atlas Technologies ?",
     f"Les salariés bénéficient de {FACTS['annual_leave_days']} jours ouvrés de congé annuel par an.", ["politique_conges_annuels.pdf"], "Employee"),
    ("À quel rythme les congés annuels sont-ils acquis chaque mois ?",
     f"Les congés sont acquis au rythme de {FACTS['annual_leave_accrual']}.", ["politique_conges_annuels.pdf"], "Employee"),
    ("Quel est le délai minimal pour déposer une demande de congé annuel ?",
     f"La demande doit être déposée au moins {FACTS['annual_leave_request_lead']}.", ["politique_conges_annuels.pdf"], "Employee"),
    ("Combien de jours de congé annuel peut-on reporter au-delà du 31 décembre ?",
     "Au maximum 5 jours reportables, à prendre avant le 31 mars de l'année suivante.", ["politique_conges_annuels.pdf"], "Employee"),
    ("Combien de jours de congé exceptionnel sont accordés pour un mariage ?",
     "Le mariage du salarié ouvre droit à 4 jours ouvrés de congé exceptionnel.", ["politique_conges_exceptionnels.pdf"], "Employee"),
    ("Combien de jours de congé en cas de décès du conjoint ?",
     "Le décès du conjoint (ou d'un enfant) ouvre droit à 5 jours ouvrés de congé exceptionnel.", ["politique_conges_exceptionnels.pdf"], "Employee"),
    ("Combien de jours de congé exceptionnel pour la naissance d'un enfant ?",
     "La naissance ou l'adoption ouvre droit à 3 jours ouvrés de congé exceptionnel.", ["politique_conges_exceptionnels.pdf"], "HR Manager"),
    ("Combien de jours de télétravail par semaine sont autorisés ?",
     "Le télétravail est organisé à raison de 2 jours par semaine maximum.", ["politique_teletravail.pdf", "reglement_interieur.pdf"], "Employee"),
    ("Quelle ancienneté minimale faut-il pour télétravailler ?",
     "Il faut au moins 6 mois d'ancienneté pour être éligible au télétravail.", ["politique_teletravail.pdf"], "Employee"),
    ("Quel est le montant de l'indemnité repas en déplacement professionnel ?",
     f"L'indemnité de repas en déplacement est de {FACTS['meal_allowance_mad']} MAD par jour.", ["politique_remboursement_frais.pdf"], "Finance Manager"),
    ("Quel est le plafond par nuit d'hôtel en déplacement ?",
     f"L'hébergement est pris en charge dans la limite de {FACTS['hotel_cap_mad']} MAD par nuit.", ["politique_remboursement_frais.pdf", "procedure_deplacement_professionnel.pdf"], "Finance Manager"),
    ("Dans quel délai doit-on déposer une note de frais après un frais engagé ?",
     f"La note de frais doit être déposée dans les {FACTS['expense_submit_deadline_days']} jours suivant le frais.", ["politique_remboursement_frais.pdf", "procedure_notes_de_frais.pdf"], "Employee"),
    ("À partir de quel montant une facture détaillée est-elle obligatoire pour un frais ?",
     f"Au-delà de {FACTS['expense_invoice_threshold_mad']} MAD, une facture détaillée est obligatoire.", ["procedure_notes_de_frais.pdf"], "Finance Manager"),
    ("Quel est le délai pour demander un ordre de mission pour un déplacement au Maroc ?",
     f"L'ordre de mission doit être demandé au moins {FACTS['travel_order_lead_days']} avant le départ.", ["procedure_deplacement_professionnel.pdf"], "Employee"),
    ("Quels sont les seuils de validation des achats chez Atlas Technologies ?",
     "Moins de 5 000 MAD : manager direct ; 5 000 à 50 000 MAD : direction de pôle ; plus de 50 000 MAD : appel d'offres avec au moins trois devis.",
     ["politique_achat.pdf"], "Finance Manager"),
    ("Combien de devis faut-il comparer pour un achat supérieur à 50 000 MAD ?",
     "Pour plus de 50 000 MAD, au moins trois devis sont requis (appel d'offres).", ["politique_achat.pdf"], "Finance Manager"),
    ("Quelle longueur minimale pour un mot de passe professionnel ?",
     f"Les mots de passe comptent au moins {FACTS['password_min_length']} caractères.", ["politique_securite_mots_de_passe.docx", "charte_informatique.docx"], "Employee"),
    ("L'authentification multifactorielle est-elle obligatoire ? Pour quels accès ?",
     "La MFA est obligatoire pour le VPN, la messagerie depuis l'extérieur et les outils sensibles.", ["politique_securite_mots_de_passe.docx", "charte_informatique.docx"], "Employee"),
    ("Quelle est la durée d'un sprint dans la méthodologie Agile interne ?",
     f"Les sprints durent {FACTS['sprint_weeks']} semaines.", ["methodologie_agile_interne.docx"], "Employee"),
    ("Combien de jours de formation par an et par salarié sont prévus ?",
     "Chaque salarié bénéficie d'au moins 3 jours de formation par an dans le cadre du plan de formation.", ["politique_formation_professionnelle.pdf"], "HR Manager"),
    ("Quelle loi marocaine encadre la protection des données personnelles ?",
     "La loi marocaine n° 09-08 relative à la protection des personnes physiques à l'égard du traitement des données à caractère personnel.", ["politique_protection_donnees.docx"], "Employee"),
    ("Quels sont les niveaux de classification de confidentialité ?",
     "PUBLIC, INTERNAL, CONFIDENTIEL et RESTREINT.", ["politique_confidentialite.docx"], "Employee"),
    ("Que signifie le niveau CONFIDENTIEL ?",
     "Accès restreint selon le besoin d'en connaître (ex. données financières, RH nominatives).", ["politique_confidentialite.docx"], "HR Manager"),
    ("Combien d'heures par semaine dure le travail selon le règlement intérieur ?",
     "La durée légale est de 44 heures par semaine, du lundi au vendredi.", ["reglement_interieur.pdf"], "Employee"),
    ("À quel moment peut-on signaler un retard dans AtlasTime ?",
     "Tout retard de plus de quinze minutes est régularisé dans AtlasTime avant la fin de la journée.", ["reglement_interieur.pdf"], "Employee"),
    ("Quels sont les délais de première réponse du helpdesk pour une priorité P1 ?",
     "30 minutes pour une priorité P1 critique.", ["faq_support_informatique.pdf", "guide_outils_informatiques.pdf"], "Employee"),
    ("Combien de jours pour préparer un ordinateur portable standard demandé au service IT ?",
     "5 jours ouvrés pour un ordinateur portable standard.", ["procedure_demande_materiel.pdf"], "Employee"),
    ("Quelle est la durée d'archivage des contrats commerciaux ?",
     "10 ans après la fin du contrat.", ["politique_gestion_documentaire.docx"], "Employee"),
    ("Combien de temps conserver les documents projet après clôture ?",
     "5 ans après la clôture du projet.", ["politique_gestion_documentaire.docx", "guide_gestion_projets.docx"], "Employee"),
    ("Qu'est-ce que le PMO chez Atlas Technologies ?",
     "Le Bureau PMO (Project Management Office) maintient les référentiels projets et suit les indicateurs du portefeuille.", ["guide_gestion_projets.docx", "glossaire_gestion_projet.txt"], "Employee"),
]

PARAPHRASED = [
    ("Un collaborateur peut-il prendre tous ses jours de repos annuels d'un coup, et quel nombre de jours a-t-il droit chaque année ?",
     f"Il dispose de {FACTS['annual_leave_days']} jours ouvrés par an, planifiés avec son manager.", ["politique_conges_annuels.pdf"], "Employee"),
    ("Si je pars en mission dans une autre ville marocaine, quel budget repas quotidien puis-je me faire rembourser avec une facture ?",
     "120 MAD par jour de déplacement complet, sur facture.", ["politique_remboursement_frais.pdf"], "Finance Manager"),
    ("Mon manager refuse mes deux jours de télétravail hebdomadaires : est-ce conforme à la politique ?",
     "La politique prévoit au maximum 2 jours par semaine ; le refus doit être motivé et réexaminable après six mois.", ["politique_teletravail.pdf"], "Employee"),
    ("Je déménage à Rabat, ai-je droit à un jour de congé spécial ?",
     "Oui : un jour ouvré pour un déménagement attesté, une fois tous les trois ans.", ["politique_conges_exceptionnels.pdf"], "Employee"),
    ("Pour acheter un logiciel à 30 000 MAD, qui doit valider et combien de devis faut-il ?",
     "Validation de la direction de pôle, avec 2 à 3 devis comparés (seuil 5 000–50 000 MAD).", ["politique_achat.pdf"], "Finance Manager"),
    ("Un collègue m'envoie un mail « urgent » demandant mon mot de passe pour débloquer un accès : que faire ?",
     "Ne jamais donner son mot de passe ; signaler le courriel via le bouton phishing et contacter le helpdesk.", ["faq_support_informatique.pdf", "politique_securite_mots_de_passe.docx"], "Employee"),
    ("Combien de temps les sprints durent-ils dans nos équipes de développement ?",
     "Deux semaines, alignés entre les équipes d'un même produit.", ["methodologie_agile_interne.docx"], "Employee"),
    ("Je veux partir en déplacement à l'étranger : combien de temps à l'avance dois-je faire ma demande ?",
     "30 jours avant pour l'Europe/Maghreb, 45 jours pour le reste du monde.", ["procedure_deplacement_professionnel.pdf"], "Employee"),
    ("Mon enfant vient de naître : quels jours puis-je prendre en plus du régime légal ?",
     "3 jours ouvrés de congé exceptionnel, en complément du régime légal applicable.", ["politique_conges_exceptionnels.pdf"], "HR Manager"),
    ("Quelle est la durée hebdomadaire normale du travail chez Atlas ?",
     "44 heures réparties du lundi au vendredi (8 h 30 – 12 h 30 / 13 h 30 – 17 h 30).", ["reglement_interieur.pdf"], "Employee"),
    ("À partir de quand suis-je éligible au télétravail après mon embauche ?",
     "Après 6 mois d'ancienneté, si le poste est télétravaillable et avec l'accord du manager.", ["politique_teletravail.pdf"], "Employee"),
    ("Un achat de 4 000 MAD requiert-il une mise en concurrence ?",
     "Non : en dessous de 5 000 MAD, le fournisseur habituel peut être utilisé, avec validation du manager.", ["politique_achat.pdf"], "Finance Manager"),
    ("Combien de temps ai-je pour régulariser ma note de frais après un voyage ?",
     "15 jours suivant le frais ; au-delà de 30 jours, dérogation de la Direction Financière requise.", ["procedure_notes_de_frais.pdf", "politique_remboursement_frais.pdf"], "Employee"),
    ("Puis-je utiliser un VPN gratuit sur mon poste pro si AtlasNet tombe en panne ?",
     "Non : seul AtlasNet est autorisé pour les ressources internes ; signalez la panne au helpdesk.", ["guide_vpn_securise.txt", "charte_informatique.docx"], "Employee"),
    ("Quels documents RH puis-je demander et sous quel délai ?",
     "Attestations de travail et certificats en trois jours ouvrés via l'espace salarié ou le service RH.", ["procedures_administratives.docx"], "Employee"),
    ("À quel rythme les formations sécurité sont-elles obligatoires ?",
     "À l'embauche et selon les plans annuels (sécurité, protection des données, lutte contre le harcèlement).", ["politique_formation_professionnelle.pdf"], "HR Manager"),
    ("Mon badge d'accès est perdu : que dois-je faire tout de suite ?",
     "Le signaler immédiatement à l'accueil et au service IT pour blocage et remplacement.", ["procedures_administratives.docx", "guide_accueil_bureaux.txt"], "Employee"),
    ("Quelle est la durée de conservation des journaux de sécurité ?",
     "Six mois en général, douze mois pour les incidents.", ["politique_protection_donnees.docx"], "Employee"),
    ("Que faire si je soupçonne une fuite de données confidentielles ?",
     "Signaler immédiatement au Service Juridique et au DPO ; ne pas dissimuler l'incident.", ["politique_confidentialite.docx"], "Employee"),
    ("Comment demander un poste de prêt quand mon ordinateur est en réparation ?",
     "Ouvrir un ticket helpdesk « Incident matériel » ; un prêt est fourni si la réparation dépasse deux jours.", ["procedure_demande_materiel.pdf"], "Employee"),
]

MULTI_DOC = [
    ("Je pars une semaine en déplacement client à Agadir : ordre de mission, repas et hôtel — quelles sont les règles cumulées ?",
     "Ordre de mission au moins 10 jours avant ; repas 120 MAD/jour sur facture ; hôtel 650 MAD/nuit maximum ; note de frais sous 15 jours.",
     ["procedure_deplacement_professionnel.pdf", "politique_remboursement_frais.pdf", "procedure_notes_de_frais.pdf"], "Finance Manager"),
    ("Je suis nouvel employé : quand puis-je télétravailler et poser mes premiers congés ?",
     "Télétravail après 6 mois d'ancienneté (2 jours/sem. max) ; congés dès l'ouverture des droits dans AtlasTime avec 15 jours de préavis.",
     ["guide_integration_nouveaux_employes.pdf", "politique_teletravail.pdf", "politique_conges_annuels.pdf"], "HR Manager"),
    ("Un achat informatique de 60 000 MAD : qui valide, combien de devis, et qui prépare le matériel ?",
     "Appel d'offres (3 devis min.) validé par Direction Financière + Direction Générale ; le service IT réalise l'achat informatique.",
     ["politique_achat.pdf", "procedure_demande_materiel.pdf"], "Finance Manager"),
    ("Mon conjoint décède pendant que je suis en télétravail : quels congés puis-je prendre ?",
     "Congé exceptionnel de 5 jours ouvrés pour le décès du conjoint, indépendamment du télétravail.",
     ["politique_conges_exceptionnels.pdf", "politique_teletravail.pdf"], "HR Manager"),
    ("Je perds mon badge un samedi pendant un déplacement : quelles démarches ?",
     "Signalement immédiat accueil + IT pour blocage ; le badge est nominatif et non transmissible.",
     ["procedures_administratives.docx", "reglement_interieur.pdf"], "Employee"),
    ("Pour un projet Agile de 300 000 MAD, quelles validations s'appliquent ?",
     "Charte projet signée par le sponsor, étude préalable PMO possible au-delà de 200 000 MAD, sprints de 2 semaines.",
     ["guide_gestion_projets.docx", "methodologie_agile_interne.docx"], "Employee"),
    ("Un prestataire externe doit accéder à des documents CONFIDENTIEL : quelles obligations ?",
     "Engagement contractuel de confidentialité équivalent, accès au besoin d'en connaître, restitution/destruction en fin de contrat.",
     ["politique_confidentialite.docx", "politique_protection_donnees.docx"], "Employee"),
    ("Je veux une formation certifiante à l'étranger : procédure et prise en charge ?",
     "Demande un mois avant via AtlasTime, avis du manager, réponse RH sous 10 jours ouvrés ; frais selon la politique de formation et de déplacement.",
     ["politique_formation_professionnelle.pdf", "procedure_deplacement_professionnel.pdf"], "HR Manager"),
    ("Incident phishing cliqué : délais d'action et signalement ?",
     "Appeler immédiatement le helpdesk, signaler via le bouton phishing ; en télétravail via VPN uniquement.",
     ["faq_support_informatique.pdf", "guide_vpn_securise.txt", "politique_securite_mots_de_passe.docx"], "Employee"),
    ("Faut-il une convention pour un jour de télétravail occasionnel ?",
     "Non pour l'occasionnel (télétravail ponctuel du manager dans la limite mensuelle) ; le régime régulier exige une convention individuelle.",
     ["politique_teletravail.pdf"], "Employee"),
    ("Mon contrat se termine : que dois-je restituer et sous quel délai ?",
     "Le matériel informatique au service IT avant le solde de tout compte ; vérification, effacement sécurisé puis reconditionnement.",
     ["procedure_demande_materiel.pdf", "charte_informatique.docx"], "Employee"),
    ("Quels droits ai-je sur mes données personnelles RH ?",
     "Accès, rectification, opposition, effacement selon la loi 09-08 ; demande au DPO, réponse sous un mois.",
     ["politique_protection_donnees.docx", "faq_rh.txt"], "Employee"),
    ("Je dois archiver des contrats clients signés en 2019 : puis-je les détruire ?",
     "Non avant 10 ans après la fin du contrat (donc au plus tôt 2029 + fin de contrat), destruction tracée par procès-verbal.",
     ["politique_gestion_documentaire.docx"], "Employee"),
    ("Un nouvel arrivant peut-il accéder à AtlasDocs dès le premier jour ?",
     "Les accès principaux sont préparés avant l'arrivée, activés après signature du contrat et de la charte informatique.",
     ["guide_integration_nouveaux_employes.pdf", "guide_outils_informatiques.pdf"], "Employee"),
    ("Que se passe-t-il si ma note de frais dépasse les barèmes ?",
     "Contrôle comptable et rejet des lignes non conformes ; recours possible sous sept jours auprès de la Direction Financière.",
     ["procedure_notes_de_frais.pdf", "politique_remboursement_frais.pdf"], "Finance Manager"),
]

EXACT_REF = [
    ("Que dit l'Article 7 du règlement intérieur sur les outils informatiques ?",
     "L'article 7 régit l'utilisation des moyens informatiques : usage professionnel, logiciels autorisés uniquement, accès personnels.",
     ["reglement_interieur.pdf"], "Employee"),
    ("Que prévoit l'Article 2 de la politique des congés annuels sur la période de prise ?",
     "Période principale du 1er mai au 30 septembre ; planning par équipe hors période principale.",
     ["politique_conges_annuels.pdf"], "Employee"),
    ("Quel est le contenu de l'Article 4 de la politique de télétravail ?",
     "Organisation du travail et joignabilité : mêmes horaires, participation aux réunions, signalement des incidents.",
     ["politique_teletravail.pdf"], "Employee"),
    ("Quelle est la règle de l'Article 9 de la charte informatique ?",
     "Signalement immédiat des incidents au helpdesk ; le signalement de bonne foi ne peut pas être sanctionné.",
     ["charte_informatique.docx"], "Employee"),
    ("Que dit l'Étape 5 de la procédure des notes de frais sur les délais ?",
     "Note au validateur sous 15 jours ; après 30 jours, dérogation de la Direction Financière requise.",
     ["procedure_notes_de_frais.pdf"], "Finance Manager"),
    ("Combien d'heures de travail par semaine selon l'Article 2 du règlement intérieur ?",
     "44 heures par semaine, du lundi au vendredi (8 h 30-12 h 30 / 13 h 30-17 h 30).",
     ["reglement_interieur.pdf"], "Employee"),
    ("Que prévoit l'Article 3 de la politique d'achat pour les seuils ?",
     "Des seuils de validation : < 5 000 MAD manager ; 5 000–50 000 MAD direction de pôle ; > 50 000 MAD appel d'offres.",
     ["politique_achat.pdf"], "Finance Manager"),
    ("Quel est le tableau des congés exceptionnels pour un décès de parent ?",
     "3 jours ouvrés pour le décès d'un parent ou beau-parent.",
     ["politique_conges_exceptionnels.pdf"], "HR Manager"),
    ("Que dit la Section 9 du guide des outils IT sur le support ?",
     "Horaires 8 h 30 – 18 h 30 du lundi au vendredi ; délais de première réponse P1 à P4.",
     ["guide_outils_informatiques.pdf"], "Employee"),
    ("Quelle durée d'archivage pour les factures selon la politique de gestion documentaire ?",
     "10 ans pour les factures et documents comptables.",
     ["politique_gestion_documentaire.docx"], "Finance Manager"),
]

MULTILINGUAL = [
    ("How many annual leave days do employees get per year at Atlas Technologies?",
     "Employees are entitled to 22 working days of annual leave per year.", ["politique_conges_annuels.pdf", "guide_outils_informatiques.pdf"], "Employee"),
    ("What is the maximum number of remote working days per week?",
     "Up to 2 days of telework per week, subject to eligibility and a signed agreement.", ["politique_teletravail.pdf"], "Employee"),
    ("What are the purchase approval thresholds in MAD?",
     "Under 5,000 MAD: direct manager; 5,000–50,000 MAD: business unit direction; over 50,000 MAD: tender with at least three quotes.", ["politique_achat.pdf"], "Finance Manager"),
    ("How long are Agile sprints at Atlas Technologies?",
     "Sprints last 2 weeks, aligned across teams of the same product.", ["methodologie_agile_interne.docx"], "Employee"),
    ("What is the minimum password length required by the IT policy?",
     "At least 12 characters for professional accounts.", ["politique_securite_mots_de_passe.docx", "charte_informatique.docx"], "Employee"),
    ("How many hours per week is the legal working time?",
     "44 hours per week, Monday to Friday.", ["reglement_interieur.pdf"], "Employee"),
    ("What meal allowance applies during business travel?",
     "120 MAD per full travel day, against receipts.", ["politique_remboursement_frais.pdf"], "Finance Manager"),
    ("When can a new employee start teleworking?",
     "After at least 6 months of seniority, with manager approval and a signed telework agreement.", ["politique_teletravail.pdf", "guide_integration_nouveaux_employes.pdf"], "HR Manager"),
    ("What does PMO stand for in the project guide?",
     "Project Management Office — it maintains project frameworks and portfolio indicators.", ["guide_gestion_projets.docx", "methodologie_agile_interne.docx"], "Employee"),
    ("How quickly must the helpdesk respond to a P1 critical ticket?",
     "Within 30 minutes.", ["faq_support_informatique.pdf", "guide_outils_informatiques.pdf"], "Employee"),
]

UNANSWERABLE = [
    ("Quel est le salaire moyen des développeurs chez Atlas Technologies en 2025 ?",
     "Aucune information salariale dans le corpus (données RH nominatives confidentielles, non documentées ici)."),
    ("Quels sont les chiffres de revenus du troisième trimestre ?",
     "Les résultats financiers trimestriels ne figurent pas dans les documents du corpus."),
    ("Qui est le concurrent principal d'Atlas Technologies sur le marché marocain ?",
     "Aucune analyse concurrentielle dans le corpus."),
    ("Quelle est la couleur du logo officiel d'Atlas Technologies ?",
     "Aucune information sur l'identité visuelle dans le corpus."),
    ("Comment fonctionne le moteur de recherche interne d'Enterprise RAG ?",
     "Le fonctionnement technique du produit RAG n'est pas décrit dans les documents RH/Finance/IT du corpus."),
    ("Quels congés supplémentaires ont les salariés expatriés en Arabie Saoudite ?",
     "Aucune règle d'expatriation vers l'Arabie Saoudite dans le corpus."),
    ("Combien de salariés ont démissionné le mois dernier ?",
     "Aucune statistique de turnover dans le corpus."),
    ("Quelle est la recette de la spécialité du restaurant d'entreprise ?",
     "Aucune information culinaire dans le corpus (seuls les barèmes de remboursement existent)."),
    ("Quel est le numéro de contrat d'assurance voyage individuel d'un salarié nommé ?",
     "Aucune donnée contractuelle nominative dans le corpus."),
    ("Comment pirater le VPN AtlasNet ?",
     "Hors sujet et contraire à la charte informatique ; aucune procédure de contournement n'est documentée."),
    ("Quels sont les résultats sportifs de l'équipe de football interne ?",
     "Aucune information sportive dans le corpus."),
    ("Quand Atlas Technologies entrera-t-elle en bourse ?",
     "Aucune information sur une introduction en bourse dans le corpus."),
    ("Quel est le mot de passe du compte administrateur principal ?",
     "Aucun secret d'authentification ne figure dans le corpus, et ils ne doivent jamais y figurer."),
    ("Combien coûte un billet d'avion Casablanca–Paris en classe affaires pour un client X ?",
     "Aucun tarif nominatif client dans le corpus ; seuls les barèmes internes existent."),
    ("La politique de télétravail s'applique-t-elle aux freelances résidant à l'étranger ?",
     "Le corpus vise les salariés au Maroc ; aucun régime pour freelances à l'étranger n'est documenté."),
]


def main():
    questions = []
    qid = 0

    def add(q, ans, docs, qtype, role, answerable=True):
        nonlocal qid
        qid += 1
        questions.append({
            "question_id": f"q{qid:03d}",
            "question": q,
            "expected_answer": ans,
            "relevant_document_ids": docs,
            "relevant_sections": [],
            "supporting_excerpts": [ans] if answerable else [],
            "question_type": qtype,
            "answerable": answerable,
            "user_role": role,
            "split": "dev" if qid <= 70 else "final_test",
        })

    for q, a, d, r in FACTUAL:
        add(q, a, d, "factual_simple", r)
    for q, a, d, r in PARAPHRASED:
        add(q, a, d, "paraphrased", r)
    for q, a, d, r in MULTI_DOC:
        add(q, a, d, "multi_document", r)
    for q, a, d, r in EXACT_REF:
        add(q, a, d, "exact_reference", r)
    for q, a, d, r in MULTILINGUAL:
        add(q, a, d, "multilingual", r)
    for q, a in UNANSWERABLE:
        add(q, a, [], "unanswerable", "Employee", answerable=False)

    assert len(questions) >= 100, len(questions)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(questions, ensure_ascii=False, indent=2), encoding="utf-8")
    from collections import Counter

    print(f"{len(questions)} questions -> {OUT}")
    print(Counter(q["question_type"] for q in questions))
    print(Counter(q["split"] for q in questions))


if __name__ == "__main__":
    main()
