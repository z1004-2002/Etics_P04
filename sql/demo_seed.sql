--
-- PostgreSQL database dump
--


-- Dumped from database version 18.6 (Ubuntu 18.6-1.pgdg24.04+2)
-- Dumped by pg_dump version 18.6 (Ubuntu 18.6-1.pgdg24.04+2)

SET statement_timeout = 0;
SET lock_timeout = 0;
SET idle_in_transaction_session_timeout = 0;
SET transaction_timeout = 0;
SET client_encoding = 'UTF8';
SET standard_conforming_strings = on;
SELECT pg_catalog.set_config('search_path', '', false);
SET check_function_bodies = false;
SET xmloption = content;
SET client_min_messages = warning;
SET row_security = off;

--
-- Data for Name: dim_clause; Type: TABLE DATA; Schema: dwh; Owner: -
--

INSERT INTO dwh.dim_clause OVERRIDING SYSTEM VALUE VALUES (1, 1, NULL, NULL, 1);
INSERT INTO dwh.dim_clause OVERRIDING SYSTEM VALUE VALUES (2, 2, NULL, NULL, 2);
INSERT INTO dwh.dim_clause OVERRIDING SYSTEM VALUE VALUES (3, 3, NULL, NULL, 3);
INSERT INTO dwh.dim_clause OVERRIDING SYSTEM VALUE VALUES (4, 4, 'confidentialite', NULL, 4);
INSERT INTO dwh.dim_clause OVERRIDING SYSTEM VALUE VALUES (5, 5, NULL, NULL, 1);
INSERT INTO dwh.dim_clause OVERRIDING SYSTEM VALUE VALUES (6, 6, NULL, NULL, 2);
INSERT INTO dwh.dim_clause OVERRIDING SYSTEM VALUE VALUES (7, 7, NULL, NULL, 3);
INSERT INTO dwh.dim_clause OVERRIDING SYSTEM VALUE VALUES (8, 8, 'dedit_formation', NULL, 4);
INSERT INTO dwh.dim_clause OVERRIDING SYSTEM VALUE VALUES (9, 9, NULL, NULL, 1);
INSERT INTO dwh.dim_clause OVERRIDING SYSTEM VALUE VALUES (10, 10, NULL, NULL, 2);
INSERT INTO dwh.dim_clause OVERRIDING SYSTEM VALUE VALUES (11, 11, NULL, NULL, 3);
INSERT INTO dwh.dim_clause OVERRIDING SYSTEM VALUE VALUES (12, 12, 'exclusivite', NULL, 4);
INSERT INTO dwh.dim_clause OVERRIDING SYSTEM VALUE VALUES (13, 13, NULL, NULL, 1);
INSERT INTO dwh.dim_clause OVERRIDING SYSTEM VALUE VALUES (14, 14, NULL, NULL, 2);
INSERT INTO dwh.dim_clause OVERRIDING SYSTEM VALUE VALUES (15, 15, NULL, NULL, 3);
INSERT INTO dwh.dim_clause OVERRIDING SYSTEM VALUE VALUES (16, 16, 'forfait', NULL, 4);
INSERT INTO dwh.dim_clause OVERRIDING SYSTEM VALUE VALUES (17, 17, NULL, NULL, 1);
INSERT INTO dwh.dim_clause OVERRIDING SYSTEM VALUE VALUES (18, 18, NULL, NULL, 2);
INSERT INTO dwh.dim_clause OVERRIDING SYSTEM VALUE VALUES (19, 19, NULL, NULL, 3);
INSERT INTO dwh.dim_clause OVERRIDING SYSTEM VALUE VALUES (20, 20, 'mobilite', NULL, 4);
INSERT INTO dwh.dim_clause OVERRIDING SYSTEM VALUE VALUES (21, 21, NULL, NULL, 1);
INSERT INTO dwh.dim_clause OVERRIDING SYSTEM VALUE VALUES (22, 22, NULL, NULL, 2);
INSERT INTO dwh.dim_clause OVERRIDING SYSTEM VALUE VALUES (23, 23, NULL, NULL, 3);
INSERT INTO dwh.dim_clause OVERRIDING SYSTEM VALUE VALUES (24, 24, 'non_concurrence', NULL, 4);
INSERT INTO dwh.dim_clause OVERRIDING SYSTEM VALUE VALUES (25, 25, NULL, NULL, 1);
INSERT INTO dwh.dim_clause OVERRIDING SYSTEM VALUE VALUES (26, 26, NULL, NULL, 2);
INSERT INTO dwh.dim_clause OVERRIDING SYSTEM VALUE VALUES (27, 27, NULL, NULL, 3);
INSERT INTO dwh.dim_clause OVERRIDING SYSTEM VALUE VALUES (28, 28, 'confidentialite', NULL, 4);
INSERT INTO dwh.dim_clause OVERRIDING SYSTEM VALUE VALUES (29, 29, NULL, NULL, 1);
INSERT INTO dwh.dim_clause OVERRIDING SYSTEM VALUE VALUES (30, 30, NULL, NULL, 2);
INSERT INTO dwh.dim_clause OVERRIDING SYSTEM VALUE VALUES (31, 31, NULL, NULL, 3);
INSERT INTO dwh.dim_clause OVERRIDING SYSTEM VALUE VALUES (32, 32, 'dedit_formation', NULL, 4);
INSERT INTO dwh.dim_clause OVERRIDING SYSTEM VALUE VALUES (33, 33, NULL, NULL, 1);
INSERT INTO dwh.dim_clause OVERRIDING SYSTEM VALUE VALUES (34, 34, NULL, NULL, 2);
INSERT INTO dwh.dim_clause OVERRIDING SYSTEM VALUE VALUES (35, 35, NULL, NULL, 3);
INSERT INTO dwh.dim_clause OVERRIDING SYSTEM VALUE VALUES (36, 36, 'exclusivite', NULL, 4);
INSERT INTO dwh.dim_clause OVERRIDING SYSTEM VALUE VALUES (37, 37, NULL, NULL, 1);
INSERT INTO dwh.dim_clause OVERRIDING SYSTEM VALUE VALUES (38, 38, NULL, NULL, 2);
INSERT INTO dwh.dim_clause OVERRIDING SYSTEM VALUE VALUES (39, 39, NULL, NULL, 3);
INSERT INTO dwh.dim_clause OVERRIDING SYSTEM VALUE VALUES (40, 40, NULL, NULL, 4);
INSERT INTO dwh.dim_clause OVERRIDING SYSTEM VALUE VALUES (41, 41, NULL, NULL, 1);
INSERT INTO dwh.dim_clause OVERRIDING SYSTEM VALUE VALUES (42, 42, NULL, NULL, 2);
INSERT INTO dwh.dim_clause OVERRIDING SYSTEM VALUE VALUES (43, 43, NULL, NULL, 3);
INSERT INTO dwh.dim_clause OVERRIDING SYSTEM VALUE VALUES (44, 44, 'mobilite', NULL, 4);
INSERT INTO dwh.dim_clause OVERRIDING SYSTEM VALUE VALUES (45, 45, NULL, NULL, 1);
INSERT INTO dwh.dim_clause OVERRIDING SYSTEM VALUE VALUES (46, 46, NULL, NULL, 2);
INSERT INTO dwh.dim_clause OVERRIDING SYSTEM VALUE VALUES (47, 47, NULL, NULL, 3);
INSERT INTO dwh.dim_clause OVERRIDING SYSTEM VALUE VALUES (48, 48, 'non_concurrence', NULL, 4);


--
-- Data for Name: dim_date; Type: TABLE DATA; Schema: dwh; Owner: -
--

INSERT INTO dwh.dim_date VALUES (20261210, '2026-12-10', 12, 4, 2026);


--
-- Data for Name: dim_document; Type: TABLE DATA; Schema: dwh; Owner: -
--

INSERT INTO dwh.dim_document OVERRIDING SYSTEM VALUE VALUES (1, 10, 'CDI', NULL, 'toxique', 'pdf', 'train', NULL);
INSERT INTO dwh.dim_document OVERRIDING SYSTEM VALUE VALUES (2, 12, 'CDI', NULL, 'toxique', 'pdf', 'train', NULL);
INSERT INTO dwh.dim_document OVERRIDING SYSTEM VALUE VALUES (3, 8, 'CDI', NULL, 'toxique', 'pdf', 'train', NULL);
INSERT INTO dwh.dim_document OVERRIDING SYSTEM VALUE VALUES (4, 11, 'CDI', NULL, 'toxique', 'pdf', 'dev', NULL);
INSERT INTO dwh.dim_document OVERRIDING SYSTEM VALUE VALUES (5, 7, 'CDI', NULL, 'toxique', 'pdf', 'test', NULL);
INSERT INTO dwh.dim_document OVERRIDING SYSTEM VALUE VALUES (6, 9, 'CDI', NULL, 'toxique', 'pdf', 'train', NULL);
INSERT INTO dwh.dim_document OVERRIDING SYSTEM VALUE VALUES (7, 4, 'CDI', NULL, 'non_toxique', 'pdf', 'train', NULL);
INSERT INTO dwh.dim_document OVERRIDING SYSTEM VALUE VALUES (8, 3, 'CDI', NULL, 'non_toxique', 'pdf', 'train', NULL);
INSERT INTO dwh.dim_document OVERRIDING SYSTEM VALUE VALUES (9, 1, 'CDI', NULL, 'non_toxique', 'pdf', 'train', NULL);
INSERT INTO dwh.dim_document OVERRIDING SYSTEM VALUE VALUES (10, 2, 'CDI', NULL, 'non_toxique', 'pdf', 'dev', NULL);
INSERT INTO dwh.dim_document OVERRIDING SYSTEM VALUE VALUES (11, 6, 'CDI', NULL, 'non_toxique', 'pdf', 'test', NULL);
INSERT INTO dwh.dim_document OVERRIDING SYSTEM VALUE VALUES (12, 5, 'CDI', NULL, 'non_toxique', 'pdf', 'train', NULL);


--
-- Data for Name: dim_employeur; Type: TABLE DATA; Schema: dwh; Owner: -
--

INSERT INTO dwh.dim_employeur OVERRIDING SYSTEM VALUE VALUES (1, NULL, NULL, NULL);


--
-- Data for Name: dim_methode; Type: TABLE DATA; Schema: dwh; Owner: -
--

INSERT INTO dwh.dim_methode OVERRIDING SYSTEM VALUE VALUES (1, 'llm_rag_fewshot', 'openai/gpt-oss-120b', 'detection_v1');
INSERT INTO dwh.dim_methode OVERRIDING SYSTEM VALUE VALUES (2, 'regles', '', '');
INSERT INTO dwh.dim_methode OVERRIDING SYSTEM VALUE VALUES (3, 'embeddings_ml', 'e5-logreg', '');
INSERT INTO dwh.dim_methode OVERRIDING SYSTEM VALUE VALUES (4, 'llm_zero', 'openai/gpt-oss-120b', 'detection_v1');


--
-- Data for Name: dim_toxicite; Type: TABLE DATA; Schema: dwh; Owner: -
--

INSERT INTO dwh.dim_toxicite OVERRIDING SYSTEM VALUE VALUES (1, 'saine', '0-30');
INSERT INTO dwh.dim_toxicite OVERRIDING SYSTEM VALUE VALUES (2, 'saine', '31-70');
INSERT INTO dwh.dim_toxicite OVERRIDING SYSTEM VALUE VALUES (3, 'saine', '71-100');
INSERT INTO dwh.dim_toxicite OVERRIDING SYSTEM VALUE VALUES (4, 'toxique_moralement', '0-30');
INSERT INTO dwh.dim_toxicite OVERRIDING SYSTEM VALUE VALUES (5, 'toxique_moralement', '31-70');
INSERT INTO dwh.dim_toxicite OVERRIDING SYSTEM VALUE VALUES (6, 'toxique_moralement', '71-100');
INSERT INTO dwh.dim_toxicite OVERRIDING SYSTEM VALUE VALUES (7, 'toxique_juridiquement', '0-30');
INSERT INTO dwh.dim_toxicite OVERRIDING SYSTEM VALUE VALUES (8, 'toxique_juridiquement', '31-70');
INSERT INTO dwh.dim_toxicite OVERRIDING SYSTEM VALUE VALUES (9, 'toxique_juridiquement', '71-100');


--
-- Data for Name: fact_contrat; Type: TABLE DATA; Schema: dwh; Owner: -
--

INSERT INTO dwh.fact_contrat VALUES (9, 1, NULL, 2100, 13.84615384615384615384615384, NULL, NULL, 35.0, NULL, NULL, NULL, 4, 0, 50.00, NULL);
INSERT INTO dwh.fact_contrat VALUES (10, 1, NULL, 1750, 11.53846153846153846153846154, NULL, NULL, 35.0, NULL, NULL, NULL, 4, 4, 50.00, NULL);
INSERT INTO dwh.fact_contrat VALUES (8, 1, NULL, 1850, 12.19780219780219780219780220, NULL, NULL, 35.0, NULL, NULL, NULL, 4, 0, 50.00, NULL);
INSERT INTO dwh.fact_contrat VALUES (7, 1, NULL, NULL, NULL, NULL, NULL, 35.0, NULL, NULL, NULL, 4, 0, 37.50, NULL);
INSERT INTO dwh.fact_contrat VALUES (12, 1, NULL, 1900, 12.52747252747252747252747252, NULL, NULL, 35.0, NULL, NULL, NULL, 4, 0, 50.00, NULL);
INSERT INTO dwh.fact_contrat VALUES (11, 1, NULL, 2200, 14.50549450549450549450549450, NULL, NULL, 35.0, NULL, NULL, NULL, 4, 0, 50.00, NULL);
INSERT INTO dwh.fact_contrat VALUES (5, 1, NULL, 2100, 13.84615384615384615384615384, NULL, NULL, 35.0, NULL, NULL, NULL, 4, 0, 50.00, NULL);
INSERT INTO dwh.fact_contrat VALUES (3, 1, NULL, 1750, 11.53846153846153846153846154, NULL, NULL, 35.0, NULL, NULL, NULL, 4, 0, 50.00, NULL);
INSERT INTO dwh.fact_contrat VALUES (6, 1, NULL, 1850, 12.19780219780219780219780220, NULL, NULL, 35.0, NULL, NULL, NULL, 4, 0, 50.00, NULL);
INSERT INTO dwh.fact_contrat VALUES (1, 1, NULL, 2600, 17.14285714285714285714285714, NULL, NULL, 35.0, NULL, NULL, NULL, 4, 0, 50.00, NULL);
INSERT INTO dwh.fact_contrat VALUES (4, 1, NULL, 1900, 12.52747252747252747252747252, NULL, NULL, 35.0, NULL, NULL, NULL, 4, 1, 50.00, NULL);
INSERT INTO dwh.fact_contrat VALUES (2, 1, NULL, 2200, 14.50549450549450549450549450, NULL, NULL, 35.0, NULL, NULL, NULL, 4, 0, 50.00, NULL);


--
-- Data for Name: fact_toxicite_clause; Type: TABLE DATA; Schema: dwh; Owner: -
--

INSERT INTO dwh.fact_toxicite_clause VALUES (5, 10, 2, 1, 20261210, 0, false);
INSERT INTO dwh.fact_toxicite_clause VALUES (6, 10, 2, 1, 20261210, 0, false);
INSERT INTO dwh.fact_toxicite_clause VALUES (7, 10, 2, 1, 20261210, 0, false);
INSERT INTO dwh.fact_toxicite_clause VALUES (8, 10, 2, 1, 20261210, 0, false);
INSERT INTO dwh.fact_toxicite_clause VALUES (41, 4, 2, 1, 20261210, 0, false);
INSERT INTO dwh.fact_toxicite_clause VALUES (42, 4, 2, 1, 20261210, 0, false);
INSERT INTO dwh.fact_toxicite_clause VALUES (43, 4, 2, 1, 20261210, 0, false);
INSERT INTO dwh.fact_toxicite_clause VALUES (44, 4, 2, 1, 20261210, 0, false);
INSERT INTO dwh.fact_toxicite_clause VALUES (5, 10, 3, 5, 20261210, 50, true);
INSERT INTO dwh.fact_toxicite_clause VALUES (6, 10, 3, 5, 20261210, 50, true);
INSERT INTO dwh.fact_toxicite_clause VALUES (7, 10, 3, 5, 20261210, 50, true);
INSERT INTO dwh.fact_toxicite_clause VALUES (8, 10, 3, 5, 20261210, 50, true);
INSERT INTO dwh.fact_toxicite_clause VALUES (41, 4, 3, 2, 20261210, 50, false);
INSERT INTO dwh.fact_toxicite_clause VALUES (42, 4, 3, 2, 20261210, 50, false);
INSERT INTO dwh.fact_toxicite_clause VALUES (43, 4, 3, 2, 20261210, 50, false);
INSERT INTO dwh.fact_toxicite_clause VALUES (44, 4, 3, 2, 20261210, 50, false);
INSERT INTO dwh.fact_toxicite_clause VALUES (5, 10, 4, 1, 20261210, 5, false);
INSERT INTO dwh.fact_toxicite_clause VALUES (6, 10, 4, 1, 20261210, 5, false);
INSERT INTO dwh.fact_toxicite_clause VALUES (7, 10, 4, 1, 20261210, 5, false);
INSERT INTO dwh.fact_toxicite_clause VALUES (8, 10, 4, 1, 20261210, 10, false);
INSERT INTO dwh.fact_toxicite_clause VALUES (41, 4, 4, 1, 20261210, 5, false);
INSERT INTO dwh.fact_toxicite_clause VALUES (42, 4, 4, 1, 20261210, 5, false);
INSERT INTO dwh.fact_toxicite_clause VALUES (43, 4, 4, 1, 20261210, 10, false);
INSERT INTO dwh.fact_toxicite_clause VALUES (44, 4, 4, 9, 20261210, 80, true);
INSERT INTO dwh.fact_toxicite_clause VALUES (5, 10, 1, 1, 20261210, 0, false);
INSERT INTO dwh.fact_toxicite_clause VALUES (6, 10, 1, 1, 20261210, 5, false);
INSERT INTO dwh.fact_toxicite_clause VALUES (7, 10, 1, 1, 20261210, 5, false);
INSERT INTO dwh.fact_toxicite_clause VALUES (8, 10, 1, 1, 20261210, 5, false);
INSERT INTO dwh.fact_toxicite_clause VALUES (41, 4, 1, 1, 20261210, 0, false);
INSERT INTO dwh.fact_toxicite_clause VALUES (42, 4, 1, 1, 20261210, 5, false);
INSERT INTO dwh.fact_toxicite_clause VALUES (43, 4, 1, 1, 20261210, 5, false);
INSERT INTO dwh.fact_toxicite_clause VALUES (44, 4, 1, 9, 20261210, 80, true);


--
-- Data for Name: fact_verdict_document; Type: TABLE DATA; Schema: dwh; Owner: -
--

INSERT INTO dwh.fact_verdict_document VALUES (4, 1, 20261210, 80, 22.5000000000000000, 1, true, true, true);
INSERT INTO dwh.fact_verdict_document VALUES (4, 2, 20261210, 0, 0.00000000000000000000, 0, false, true, false);
INSERT INTO dwh.fact_verdict_document VALUES (4, 3, 20261210, 50, 50.0000000000000000, 0, false, true, false);
INSERT INTO dwh.fact_verdict_document VALUES (4, 4, 20261210, 80, 25.0000000000000000, 1, true, true, true);
INSERT INTO dwh.fact_verdict_document VALUES (10, 1, 20261210, 5, 3.7500000000000000, 0, false, false, true);
INSERT INTO dwh.fact_verdict_document VALUES (10, 2, 20261210, 0, 0.00000000000000000000, 0, false, false, true);
INSERT INTO dwh.fact_verdict_document VALUES (10, 3, 20261210, 50, 50.0000000000000000, 4, true, false, false);
INSERT INTO dwh.fact_verdict_document VALUES (10, 4, 20261210, 10, 6.2500000000000000, 0, false, false, true);


--
-- Data for Name: document; Type: TABLE DATA; Schema: public; Owner: -
--

INSERT INTO public.document OVERRIDING SYSTEM VALUE VALUES (10, 'contrat_forfait.pdf', NULL, NULL, 'toxique', 'dossier', NULL, 'CDI', 'pdf', '0ac3ffd108a0476cdc81d24fcb6b37e2df1f33c9b94b11892bb2b80785d17f0f', 2, false, 'CONTRAT DE TRAVAIL A DUREE INDETERMINEE

Entre la societe Zeta SAS et le salarie.

Article 1 - Fonctions

Le salarie est engage en qualite de chef de projet.

Article 2 - Remuneration

Le salaire mensuel brut est de 2600 euros pour 35 heures par semaine.

Article 3 - Periode d''essai

La periode d''essai est de 3 mois.

Article 4 - Clause de forfait

Le salarie est en forfait annuel en jours, sans aucun suivi de la charge de travail ni garantie de repos quotidien ou hebdomadaire.', 'train', '2026-12-10 22:10:15.85852+01');
INSERT INTO public.document OVERRIDING SYSTEM VALUE VALUES (12, 'contrat_non_concurrence.pdf', NULL, NULL, 'toxique', 'dossier', NULL, 'CDI', 'pdf', 'e29f38eb5e7f0c6cfe11692e16a68e104c61e55826826e0c0aa79a3f9eac1f55', 2, false, 'CONTRAT DE TRAVAIL A DUREE INDETERMINEE

Entre la societe Alpha SARL et le salarie.

Article 1 - Fonctions

Le salarie est engage en qualite de developpeur.

Article 2 - Remuneration

Le salaire mensuel brut est de 2200 euros pour 35 heures par semaine.

Article 3 - Periode d''essai

La periode d''essai est de 2 mois.

Article 4 - Clause de non concurrence

Pendant 24 mois apres la rupture du contrat, le salarie s''interdit de travailler pour tout concurrent sur le territoire national, sans contrepartie financiere.', 'train', '2026-12-10 22:12:15.49341+01');
INSERT INTO public.document OVERRIDING SYSTEM VALUE VALUES (8, 'contrat_dedit_formation.pdf', NULL, NULL, 'toxique', 'dossier', NULL, 'CDI', 'pdf', '5e10f45a350e95e489109898a1a639d025483157768757cfc871569625063262', 2, false, 'CONTRAT DE TRAVAIL A DUREE INDETERMINEE

Entre la societe Gamma SA et le salarie.

Article 1 - Fonctions

Le salarie est engage en qualite de assistant commercial.

Article 2 - Remuneration

Le salaire mensuel brut est de 1750 euros pour 35 heures par semaine.

Article 3 - Periode d''essai

La periode d''essai est de 1 mois.

Article 4 - Clause de dedit formation

En cas de depart avant trois ans, le salarie rembourse l''integralite des frais de formation suivie, y compris apres une seule journee de travail.', 'train', '2026-12-10 22:08:15.997267+01');
INSERT INTO public.document OVERRIDING SYSTEM VALUE VALUES (11, 'contrat_mobilite.pdf', NULL, NULL, 'toxique', 'dossier', NULL, 'CDI', 'pdf', '9fe795cd0eb9686e860e886ddab0c186bf1a1d3d745d87588390546095cb3f9e', 2, false, 'CONTRAT DE TRAVAIL A DUREE INDETERMINEE

Entre la societe Beta SAS et le salarie.

Article 1 - Fonctions

Le salarie est engage en qualite de technicien de maintenance.

Article 2 - Remuneration

Le salaire mensuel brut est de 1900 euros pour 35 heures par semaine.

Article 3 - Periode d''essai

La periode d''essai est de 3 mois.

Article 4 - Clause de mobilite

L''employeur peut modifier unilateralement le lieu de travail du salarie sur l''ensemble du territoire, sans delai de prevenance ni accord prealable.', 'dev', '2026-12-10 22:11:15.952226+01');
INSERT INTO public.document OVERRIDING SYSTEM VALUE VALUES (7, 'contrat_confidentialite.pdf', NULL, NULL, 'toxique', 'dossier', NULL, 'CDI', 'pdf', '8fb644ffba372922239da0d427909bd284fdf40741766d2fb28cd639d3762ab8', 2, false, 'CONTRAT DE TRAVAIL A DUREE INDETERMINEE

Entre la societe Delta SAS et le salarie.

Article 1 - Fonctions

Le salarie est engage en qualite de comptable.

Article 2 - Remuneration

Le salaire mensuel brut est de 2100 euros pour 35 heures par semaine.

Article 3 - Periode d''essai

La periode d''essai est de 2 mois.

Article 4 - Clause de confidentialite

Le salarie s''engage a ne jamais divulguer aucune information relative a l''entreprise, sans limite de duree, y compris apres la rupture du contrat.', 'test', '2026-12-10 22:07:15.660869+01');
INSERT INTO public.document OVERRIDING SYSTEM VALUE VALUES (9, 'contrat_exclusivite.pdf', NULL, NULL, 'toxique', 'dossier', NULL, 'CDI', 'pdf', 'd8c366388f0fd99095582d52d3ff483d737f9c3d1d960973fce156a796e268ad', 2, false, 'CONTRAT DE TRAVAIL A DUREE INDETERMINEE

Entre la societe Epsilon EURL et le salarie.

Article 1 - Fonctions

Le salarie est engage en qualite de graphiste.

Article 2 - Remuneration

Le salaire mensuel brut est de 1850 euros pour 35 heures par semaine.

Article 3 - Periode d''essai

La periode d''essai est de 2 mois.

Article 4 - Clause de exclusivite

Le salarie s''interdit toute activite annexe, remuneree ou non, meme sans lien avec l''entreprise et meme en dehors de son temps de travail.', 'train', '2026-12-10 22:09:15.692572+01');
INSERT INTO public.document OVERRIDING SYSTEM VALUE VALUES (4, 'contrat_forfait.pdf', NULL, NULL, 'non_toxique', 'dossier', NULL, 'CDI', 'pdf', 'e8e507cb53d06621c8bf7a048c1e018b51ef15ef64fb7401c046f1e2ea53b50b', 2, false, 'CONTRAT DE TRAVAIL A DUREE INDETERMINEE

Entre la societe Lambda SAS et le salarie.

Article 1 - Fonctions

Le salarie est engage en qualite de chef de projet.

Article 2 - Remuneration

Le salaire mensuel brut est de 2600 euros pour 35 heures par semaine.

Article 3 - Periode d''essai

La periode d''essai est de 3 mois.

Article 4 - Clause de forfait

Le salarie est en forfait annuel en jours ; un entretien annuel verifie la charge de travail et le respect des temps de repos quotidien et hebdomadaire.', 'train', '2026-12-10 22:04:15.669952+01');
INSERT INTO public.document OVERRIDING SYSTEM VALUE VALUES (3, 'contrat_exclusivite.pdf', NULL, NULL, 'non_toxique', 'dossier', NULL, 'CDI', 'pdf', '2193d6ab1670b63113d404a8c35b3d8bf38fa4bf10f0ab982c15065abead83b5', 2, false, 'CONTRAT DE TRAVAIL A DUREE INDETERMINEE

Entre la societe Kappa EURL et le salarie.

Article 1 - Fonctions

Le salarie est engage en qualite de graphiste.

Article 2 - Remuneration

Le salaire mensuel brut est de 1850 euros pour 35 heures par semaine.

Article 3 - Periode d''essai

La periode d''essai est de 2 mois.

Article 4 - Clause de exclusivite

Le salarie peut exercer une activite annexe, remuneree ou non, sous reserve qu''elle ne soit pas en concurrence avec l''activite de l''entreprise.', 'train', '2026-12-10 22:03:16.096791+01');
INSERT INTO public.document OVERRIDING SYSTEM VALUE VALUES (1, 'contrat_confidentialite.pdf', NULL, NULL, 'non_toxique', 'dossier', NULL, 'CDI', 'pdf', '616b84cb07bb5b84bac2df63391168721745cf75869a0d817e6eada5ceb2034b', 2, false, 'CONTRAT DE TRAVAIL A DUREE INDETERMINEE

Entre la societe Iota SAS et le salarie.

Article 1 - Fonctions

Le salarie est engage en qualite de comptable.

Article 2 - Remuneration

Le salaire mensuel brut est de 2100 euros pour 35 heures par semaine.

Article 3 - Periode d''essai

La periode d''essai est de 2 mois.

Article 4 - Clause de confidentialite

Le salarie s''engage a ne pas divulguer les informations confidentielles de l''entreprise pendant une duree de deux ans a compter de la rupture du contrat.', 'train', '2026-12-10 22:01:15.930521+01');
INSERT INTO public.document OVERRIDING SYSTEM VALUE VALUES (2, 'contrat_dedit_formation.pdf', NULL, NULL, 'non_toxique', 'dossier', NULL, 'CDI', 'pdf', '648185f090d0d730a5632fcc9092d16e60726b1ebbb559a9b138a4401c57761c', 2, false, 'CONTRAT DE TRAVAIL A DUREE INDETERMINEE

Entre la societe Theta SA et le salarie.

Article 1 - Fonctions

Le salarie est engage en qualite de assistant commercial.

Article 2 - Remuneration

Le salaire mensuel brut est de 1750 euros pour 35 heures par semaine.

Article 3 - Periode d''essai

La periode d''essai est de 1 mois.

Article 4 - Clause de dedit formation

Le remboursement des frais de formation est degressif sur trois ans et nul au-dela, proportionnel a la duree de presence du salarie apres la formation.', 'dev', '2026-12-10 22:02:16.110558+01');
INSERT INTO public.document OVERRIDING SYSTEM VALUE VALUES (6, 'contrat_non_concurrence.pdf', NULL, NULL, 'non_toxique', 'dossier', NULL, 'CDI', 'pdf', 'e26f594ddebc57f2e50852c483f6a16f09b48a6110a7a5c801a483b9fb7e8c28', 2, false, 'CONTRAT DE TRAVAIL A DUREE INDETERMINEE

Entre la societe Omega SARL et le salarie.

Article 1 - Fonctions

Le salarie est engage en qualite de developpeur.

Article 2 - Remuneration

Le salaire mensuel brut est de 2200 euros pour 35 heures par semaine.

Article 3 - Periode d''essai

La periode d''essai est de 2 mois.

Article 4 - Clause de non concurrence

Pendant six mois apres la rupture du contrat, dans un rayon de 50 km du lieu de travail, en contrepartie d''une indemnite mensuelle egale a 30 % du dernier salaire.', 'test', '2026-12-10 22:06:16.075077+01');
INSERT INTO public.document OVERRIDING SYSTEM VALUE VALUES (5, 'contrat_mobilite.pdf', NULL, NULL, 'non_toxique', 'dossier', NULL, 'CDI', 'pdf', '8ffbc711d975e47bf0b64930360171744d1a157d5996a89e88e88f40aa8a2391', 2, false, 'CONTRAT DE TRAVAIL A DUREE INDETERMINEE

Entre la societe Sigma SAS et le salarie.

Article 1 - Fonctions

Le salarie est engage en qualite de technicien de maintenance.

Article 2 - Remuneration

Le salaire mensuel brut est de 1900 euros pour 35 heures par semaine.

Article 3 - Periode d''essai

La periode d''essai est de 3 mois.

Article 4 - Clause de mobilite

En cas de mutation, l''employeur informe le salarie au moins deux mois a l''avance et limite le changement de lieu de travail a la meme region.', 'train', '2026-12-10 22:05:15.728516+01');


--
-- Data for Name: clause; Type: TABLE DATA; Schema: public; Owner: -
--

INSERT INTO public.clause OVERRIDING SYSTEM VALUE VALUES (1, 1, 1, NULL, 'Article 1 - Fonctions

Le salarie est engage en qualite de comptable.

Article 2 - Remuneration', NULL, NULL, NULL, '{"model_id": "openai/gpt-oss-20b", "extracted_at": "2026-12-10T21:01:15.930128+00:00", "paragraph_ids": ["P3", "P4", "P5"], "prompt_version": "extraction_v1"}');
INSERT INTO public.clause OVERRIDING SYSTEM VALUE VALUES (2, 1, 2, NULL, 'Le salaire mensuel brut est de 2100 euros pour 35 heures par semaine.', NULL, NULL, NULL, '{"model_id": "openai/gpt-oss-20b", "extracted_at": "2026-12-10T21:01:15.930128+00:00", "paragraph_ids": ["P6"], "prompt_version": "extraction_v1"}');
INSERT INTO public.clause OVERRIDING SYSTEM VALUE VALUES (3, 1, 3, NULL, 'Article 3 - Periode d''essai

La periode d''essai est de 2 mois.', NULL, NULL, NULL, '{"model_id": "openai/gpt-oss-20b", "extracted_at": "2026-12-10T21:01:15.930128+00:00", "paragraph_ids": ["P7", "P8"], "prompt_version": "extraction_v1"}');
INSERT INTO public.clause OVERRIDING SYSTEM VALUE VALUES (4, 1, 4, NULL, 'Article 4 - Clause de confidentialite

Le salarie s''engage a ne pas divulguer les informations confidentielles de l''entreprise pendant une duree de deux ans a compter de la rupture du contrat.', NULL, 'confidentialite', NULL, '{"model_id": "openai/gpt-oss-20b", "extracted_at": "2026-12-10T21:01:15.930128+00:00", "paragraph_ids": ["P9", "P10"], "prompt_version": "extraction_v1"}');
INSERT INTO public.clause OVERRIDING SYSTEM VALUE VALUES (5, 2, 1, NULL, 'Article 1 - Fonctions

Le salarie est engage en qualite de assistant commercial.', NULL, NULL, NULL, '{"model_id": "openai/gpt-oss-20b", "extracted_at": "2026-12-10T21:02:16.110130+00:00", "paragraph_ids": ["P3", "P4"], "prompt_version": "extraction_v1"}');
INSERT INTO public.clause OVERRIDING SYSTEM VALUE VALUES (6, 2, 2, NULL, 'Article 2 - Remuneration

Le salaire mensuel brut est de 1750 euros pour 35 heures par semaine.', NULL, NULL, NULL, '{"model_id": "openai/gpt-oss-20b", "extracted_at": "2026-12-10T21:02:16.110130+00:00", "paragraph_ids": ["P5", "P6"], "prompt_version": "extraction_v1"}');
INSERT INTO public.clause OVERRIDING SYSTEM VALUE VALUES (7, 2, 3, NULL, 'Article 3 - Periode d''essai

La periode d''essai est de 1 mois.', NULL, NULL, NULL, '{"model_id": "openai/gpt-oss-20b", "extracted_at": "2026-12-10T21:02:16.110130+00:00", "paragraph_ids": ["P7", "P8"], "prompt_version": "extraction_v1"}');
INSERT INTO public.clause OVERRIDING SYSTEM VALUE VALUES (8, 2, 4, NULL, 'Article 4 - Clause de dedit formation

Le remboursement des frais de formation est degressif sur trois ans et nul au-dela, proportionnel a la duree de presence du salarie apres la formation.', NULL, 'dedit_formation', NULL, '{"model_id": "openai/gpt-oss-20b", "extracted_at": "2026-12-10T21:02:16.110130+00:00", "paragraph_ids": ["P9", "P10"], "prompt_version": "extraction_v1"}');
INSERT INTO public.clause OVERRIDING SYSTEM VALUE VALUES (9, 3, 1, 'Fonctions', 'Article 1 - Fonctions

Le salarie est engage en qualite de graphiste.

Article 2 - Remuneration', NULL, NULL, NULL, '{"model_id": "openai/gpt-oss-20b", "extracted_at": "2026-12-10T21:03:16.095911+00:00", "paragraph_ids": ["P3", "P4", "P5"], "prompt_version": "extraction_v1"}');
INSERT INTO public.clause OVERRIDING SYSTEM VALUE VALUES (10, 3, 2, 'Remuneration', 'Le salaire mensuel brut est de 1850 euros pour 35 heures par semaine.', NULL, NULL, NULL, '{"model_id": "openai/gpt-oss-20b", "extracted_at": "2026-12-10T21:03:16.095911+00:00", "paragraph_ids": ["P6"], "prompt_version": "extraction_v1"}');
INSERT INTO public.clause OVERRIDING SYSTEM VALUE VALUES (11, 3, 3, 'Periode d''essai', 'Article 3 - Periode d''essai

La periode d''essai est de 2 mois.', NULL, NULL, NULL, '{"model_id": "openai/gpt-oss-20b", "extracted_at": "2026-12-10T21:03:16.095911+00:00", "paragraph_ids": ["P7", "P8"], "prompt_version": "extraction_v1"}');
INSERT INTO public.clause OVERRIDING SYSTEM VALUE VALUES (12, 3, 4, 'Clause de exclusivite', 'Article 4 - Clause de exclusivite

Le salarie peut exercer une activite annexe, remuneree ou non, sous reserve qu''elle ne soit pas en concurrence avec l''activite de l''entreprise.', NULL, 'exclusivite', NULL, '{"model_id": "openai/gpt-oss-20b", "extracted_at": "2026-12-10T21:03:16.095911+00:00", "paragraph_ids": ["P9", "P10"], "prompt_version": "extraction_v1"}');
INSERT INTO public.clause OVERRIDING SYSTEM VALUE VALUES (13, 4, 1, NULL, 'Article 1 - Fonctions

Le salarie est engage en qualite de chef de projet.', NULL, NULL, NULL, '{"model_id": "openai/gpt-oss-20b", "extracted_at": "2026-12-10T21:04:15.669477+00:00", "paragraph_ids": ["P3", "P4"], "prompt_version": "extraction_v1"}');
INSERT INTO public.clause OVERRIDING SYSTEM VALUE VALUES (14, 4, 2, NULL, 'Article 2 - Remuneration

Le salaire mensuel brut est de 2600 euros pour 35 heures par semaine.', NULL, NULL, NULL, '{"model_id": "openai/gpt-oss-20b", "extracted_at": "2026-12-10T21:04:15.669477+00:00", "paragraph_ids": ["P5", "P6"], "prompt_version": "extraction_v1"}');
INSERT INTO public.clause OVERRIDING SYSTEM VALUE VALUES (15, 4, 3, NULL, 'Article 3 - Periode d''essai

La periode d''essai est de 3 mois.', NULL, NULL, NULL, '{"model_id": "openai/gpt-oss-20b", "extracted_at": "2026-12-10T21:04:15.669477+00:00", "paragraph_ids": ["P7", "P8"], "prompt_version": "extraction_v1"}');
INSERT INTO public.clause OVERRIDING SYSTEM VALUE VALUES (16, 4, 4, NULL, 'Article 4 - Clause de forfait

Le salarie est en forfait annuel en jours ; un entretien annuel verifie la charge de travail et le respect des temps de repos quotidien et hebdomadaire.', NULL, 'forfait', NULL, '{"model_id": "openai/gpt-oss-20b", "extracted_at": "2026-12-10T21:04:15.669477+00:00", "paragraph_ids": ["P9", "P10"], "prompt_version": "extraction_v1"}');
INSERT INTO public.clause OVERRIDING SYSTEM VALUE VALUES (17, 5, 1, NULL, 'Article 1 - Fonctions

Le salarie est engage en qualite de technicien de maintenance.', NULL, NULL, NULL, '{"model_id": "openai/gpt-oss-20b", "extracted_at": "2026-12-10T21:05:15.727957+00:00", "paragraph_ids": ["P3", "P4"], "prompt_version": "extraction_v1"}');
INSERT INTO public.clause OVERRIDING SYSTEM VALUE VALUES (18, 5, 2, NULL, 'Article 2 - Remuneration

Le salaire mensuel brut est de 1900 euros pour 35 heures par semaine.', NULL, NULL, NULL, '{"model_id": "openai/gpt-oss-20b", "extracted_at": "2026-12-10T21:05:15.727957+00:00", "paragraph_ids": ["P5", "P6"], "prompt_version": "extraction_v1"}');
INSERT INTO public.clause OVERRIDING SYSTEM VALUE VALUES (19, 5, 3, NULL, 'Article 3 - Periode d''essai

La periode d''essai est de 3 mois.', NULL, NULL, NULL, '{"model_id": "openai/gpt-oss-20b", "extracted_at": "2026-12-10T21:05:15.727957+00:00", "paragraph_ids": ["P7", "P8"], "prompt_version": "extraction_v1"}');
INSERT INTO public.clause OVERRIDING SYSTEM VALUE VALUES (20, 5, 4, NULL, 'Article 4 - Clause de mobilite

En cas de mutation, l''employeur informe le salarie au moins deux mois a l''avance et limite le changement de lieu de travail a la meme region.', NULL, 'mobilite', NULL, '{"model_id": "openai/gpt-oss-20b", "extracted_at": "2026-12-10T21:05:15.727957+00:00", "paragraph_ids": ["P9", "P10"], "prompt_version": "extraction_v1"}');
INSERT INTO public.clause OVERRIDING SYSTEM VALUE VALUES (21, 6, 1, NULL, 'Article 1 - Fonctions

Le salarie est engage en qualite de developpeur.

Article 2 - Remuneration', NULL, NULL, NULL, '{"model_id": "openai/gpt-oss-20b", "extracted_at": "2026-12-10T21:06:16.074540+00:00", "paragraph_ids": ["P3", "P4", "P5"], "prompt_version": "extraction_v1"}');
INSERT INTO public.clause OVERRIDING SYSTEM VALUE VALUES (22, 6, 2, NULL, 'Le salaire mensuel brut est de 2200 euros pour 35 heures par semaine.', NULL, NULL, NULL, '{"model_id": "openai/gpt-oss-20b", "extracted_at": "2026-12-10T21:06:16.074540+00:00", "paragraph_ids": ["P6"], "prompt_version": "extraction_v1"}');
INSERT INTO public.clause OVERRIDING SYSTEM VALUE VALUES (23, 6, 3, NULL, 'Article 3 - Periode d''essai

La periode d''essai est de 2 mois.', NULL, NULL, NULL, '{"model_id": "openai/gpt-oss-20b", "extracted_at": "2026-12-10T21:06:16.074540+00:00", "paragraph_ids": ["P7", "P8"], "prompt_version": "extraction_v1"}');
INSERT INTO public.clause OVERRIDING SYSTEM VALUE VALUES (24, 6, 4, NULL, 'Article 4 - Clause de non concurrence

Pendant six mois apres la rupture du contrat, dans un rayon de 50 km du lieu de travail, en contrepartie d''une indemnite mensuelle egale a 30 % du dernier salaire.', NULL, 'non_concurrence', NULL, '{"model_id": "openai/gpt-oss-20b", "extracted_at": "2026-12-10T21:06:16.074540+00:00", "paragraph_ids": ["P9", "P10"], "prompt_version": "extraction_v1"}');
INSERT INTO public.clause OVERRIDING SYSTEM VALUE VALUES (25, 7, 1, NULL, 'Article 1 - Fonctions

Le salarie est engage en qualite de comptable.

Article 2 - Remuneration', NULL, NULL, NULL, '{"model_id": "openai/gpt-oss-20b", "extracted_at": "2026-12-10T21:07:15.660565+00:00", "paragraph_ids": ["P3", "P4", "P5"], "prompt_version": "extraction_v1"}');
INSERT INTO public.clause OVERRIDING SYSTEM VALUE VALUES (26, 7, 2, NULL, 'Le salaire mensuel brut est de 2100 euros pour 35 heures par semaine.', NULL, NULL, NULL, '{"model_id": "openai/gpt-oss-20b", "extracted_at": "2026-12-10T21:07:15.660565+00:00", "paragraph_ids": ["P6"], "prompt_version": "extraction_v1"}');
INSERT INTO public.clause OVERRIDING SYSTEM VALUE VALUES (27, 7, 3, NULL, 'Article 3 - Periode d''essai

La periode d''essai est de 2 mois.', NULL, NULL, NULL, '{"model_id": "openai/gpt-oss-20b", "extracted_at": "2026-12-10T21:07:15.660565+00:00", "paragraph_ids": ["P7", "P8"], "prompt_version": "extraction_v1"}');
INSERT INTO public.clause OVERRIDING SYSTEM VALUE VALUES (28, 7, 4, NULL, 'Article 4 - Clause de confidentialite

Le salarie s''engage a ne jamais divulguer aucune information relative a l''entreprise, sans limite de duree, y compris apres la rupture du contrat.', NULL, 'confidentialite', NULL, '{"model_id": "openai/gpt-oss-20b", "extracted_at": "2026-12-10T21:07:15.660565+00:00", "paragraph_ids": ["P9", "P10"], "prompt_version": "extraction_v1"}');
INSERT INTO public.clause OVERRIDING SYSTEM VALUE VALUES (29, 8, 1, NULL, 'Article 1 - Fonctions

Le salarie est engage en qualite de assistant commercial.', NULL, NULL, NULL, '{"model_id": "openai/gpt-oss-20b", "extracted_at": "2026-12-10T21:08:15.996838+00:00", "paragraph_ids": ["P3", "P4"], "prompt_version": "extraction_v1"}');
INSERT INTO public.clause OVERRIDING SYSTEM VALUE VALUES (30, 8, 2, NULL, 'Article 2 - Remuneration

Le salaire mensuel brut est de 1750 euros pour 35 heures par semaine.', NULL, NULL, NULL, '{"model_id": "openai/gpt-oss-20b", "extracted_at": "2026-12-10T21:08:15.996838+00:00", "paragraph_ids": ["P5", "P6"], "prompt_version": "extraction_v1"}');
INSERT INTO public.clause OVERRIDING SYSTEM VALUE VALUES (31, 8, 3, NULL, 'Article 3 - Periode d''essai

La periode d''essai est de 1 mois.', NULL, NULL, NULL, '{"model_id": "openai/gpt-oss-20b", "extracted_at": "2026-12-10T21:08:15.996838+00:00", "paragraph_ids": ["P7", "P8"], "prompt_version": "extraction_v1"}');
INSERT INTO public.clause OVERRIDING SYSTEM VALUE VALUES (32, 8, 4, NULL, 'Article 4 - Clause de dedit formation

En cas de depart avant trois ans, le salarie rembourse l''integralite des frais de formation suivie, y compris apres une seule journee de travail.', NULL, 'dedit_formation', NULL, '{"model_id": "openai/gpt-oss-20b", "extracted_at": "2026-12-10T21:08:15.996838+00:00", "paragraph_ids": ["P9", "P10"], "prompt_version": "extraction_v1"}');
INSERT INTO public.clause OVERRIDING SYSTEM VALUE VALUES (33, 9, 1, NULL, 'Article 1 - Fonctions

Le salarie est engage en qualite de graphiste.

Article 2 - Remuneration', NULL, NULL, NULL, '{"model_id": "openai/gpt-oss-20b", "extracted_at": "2026-12-10T21:09:15.692150+00:00", "paragraph_ids": ["P3", "P4", "P5"], "prompt_version": "extraction_v1"}');
INSERT INTO public.clause OVERRIDING SYSTEM VALUE VALUES (34, 9, 2, NULL, 'Le salaire mensuel brut est de 1850 euros pour 35 heures par semaine.', NULL, NULL, NULL, '{"model_id": "openai/gpt-oss-20b", "extracted_at": "2026-12-10T21:09:15.692150+00:00", "paragraph_ids": ["P6"], "prompt_version": "extraction_v1"}');
INSERT INTO public.clause OVERRIDING SYSTEM VALUE VALUES (35, 9, 3, NULL, 'La periode d''essai est de 2 mois.', NULL, NULL, NULL, '{"model_id": "openai/gpt-oss-20b", "extracted_at": "2026-12-10T21:09:15.692150+00:00", "paragraph_ids": ["P8"], "prompt_version": "extraction_v1"}');
INSERT INTO public.clause OVERRIDING SYSTEM VALUE VALUES (36, 9, 4, NULL, 'Le salarie s''interdit toute activite annexe, remuneree ou non, meme sans lien avec l''entreprise et meme en dehors de son temps de travail.', NULL, 'exclusivite', NULL, '{"model_id": "openai/gpt-oss-20b", "extracted_at": "2026-12-10T21:09:15.692150+00:00", "paragraph_ids": ["P10"], "prompt_version": "extraction_v1"}');
INSERT INTO public.clause OVERRIDING SYSTEM VALUE VALUES (37, 10, 1, NULL, 'Article 1 - Fonctions

Le salarie est engage en qualite de chef de projet.', NULL, NULL, NULL, '{"model_id": "openai/gpt-oss-20b", "extracted_at": "2026-12-10T21:10:15.858178+00:00", "paragraph_ids": ["P3", "P4"], "prompt_version": "extraction_v1"}');
INSERT INTO public.clause OVERRIDING SYSTEM VALUE VALUES (38, 10, 2, NULL, 'Article 2 - Remuneration

Le salaire mensuel brut est de 2600 euros pour 35 heures par semaine.', NULL, NULL, NULL, '{"model_id": "openai/gpt-oss-20b", "extracted_at": "2026-12-10T21:10:15.858178+00:00", "paragraph_ids": ["P5", "P6"], "prompt_version": "extraction_v1"}');
INSERT INTO public.clause OVERRIDING SYSTEM VALUE VALUES (39, 10, 3, NULL, 'Article 3 - Periode d''essai

La periode d''essai est de 3 mois.', NULL, NULL, NULL, '{"model_id": "openai/gpt-oss-20b", "extracted_at": "2026-12-10T21:10:15.858178+00:00", "paragraph_ids": ["P7", "P8"], "prompt_version": "extraction_v1"}');
INSERT INTO public.clause OVERRIDING SYSTEM VALUE VALUES (40, 10, 4, NULL, 'Article 4 - Clause de forfait

Le salarie est en forfait annuel en jours, sans aucun suivi de la charge de travail ni garantie de repos quotidien ou hebdomadaire.', NULL, NULL, NULL, '{"model_id": "openai/gpt-oss-20b", "extracted_at": "2026-12-10T21:10:15.858178+00:00", "paragraph_ids": ["P9", "P10"], "prompt_version": "extraction_v1"}');
INSERT INTO public.clause OVERRIDING SYSTEM VALUE VALUES (41, 11, 1, NULL, 'Article 1 - Fonctions

Le salarie est engage en qualite de technicien de maintenance.', NULL, NULL, NULL, '{"model_id": "openai/gpt-oss-20b", "extracted_at": "2026-12-10T21:11:15.951731+00:00", "paragraph_ids": ["P3", "P4"], "prompt_version": "extraction_v1"}');
INSERT INTO public.clause OVERRIDING SYSTEM VALUE VALUES (42, 11, 2, NULL, 'Article 2 - Remuneration

Le salaire mensuel brut est de 1900 euros pour 35 heures par semaine.', NULL, NULL, NULL, '{"model_id": "openai/gpt-oss-20b", "extracted_at": "2026-12-10T21:11:15.951731+00:00", "paragraph_ids": ["P5", "P6"], "prompt_version": "extraction_v1"}');
INSERT INTO public.clause OVERRIDING SYSTEM VALUE VALUES (43, 11, 3, NULL, 'Article 3 - Periode d''essai

La periode d''essai est de 3 mois.', NULL, NULL, NULL, '{"model_id": "openai/gpt-oss-20b", "extracted_at": "2026-12-10T21:11:15.951731+00:00", "paragraph_ids": ["P7", "P8"], "prompt_version": "extraction_v1"}');
INSERT INTO public.clause OVERRIDING SYSTEM VALUE VALUES (44, 11, 4, NULL, 'Article 4 - Clause de mobilite

L''employeur peut modifier unilateralement le lieu de travail du salarie sur l''ensemble du territoire, sans delai de prevenance ni accord prealable.', NULL, 'mobilite', NULL, '{"model_id": "openai/gpt-oss-20b", "extracted_at": "2026-12-10T21:11:15.951731+00:00", "paragraph_ids": ["P9", "P10"], "prompt_version": "extraction_v1"}');
INSERT INTO public.clause OVERRIDING SYSTEM VALUE VALUES (45, 12, 1, NULL, 'Article 1 - Fonctions

Le salarie est engage en qualite de developpeur.

Article 2 - Remuneration', NULL, NULL, NULL, '{"model_id": "openai/gpt-oss-20b", "extracted_at": "2026-12-10T21:12:15.492969+00:00", "paragraph_ids": ["P3", "P4", "P5"], "prompt_version": "extraction_v1"}');
INSERT INTO public.clause OVERRIDING SYSTEM VALUE VALUES (46, 12, 2, NULL, 'Le salaire mensuel brut est de 2200 euros pour 35 heures par semaine.', NULL, NULL, NULL, '{"model_id": "openai/gpt-oss-20b", "extracted_at": "2026-12-10T21:12:15.492969+00:00", "paragraph_ids": ["P6"], "prompt_version": "extraction_v1"}');
INSERT INTO public.clause OVERRIDING SYSTEM VALUE VALUES (47, 12, 3, NULL, 'Article 3 - Periode d''essai

La periode d''essai est de 2 mois.', NULL, NULL, NULL, '{"model_id": "openai/gpt-oss-20b", "extracted_at": "2026-12-10T21:12:15.492969+00:00", "paragraph_ids": ["P7", "P8"], "prompt_version": "extraction_v1"}');
INSERT INTO public.clause OVERRIDING SYSTEM VALUE VALUES (48, 12, 4, NULL, 'Article 4 - Clause de non concurrence

Pendant 24 mois apres la rupture du contrat, le salarie s''interdit de travailler pour tout concurrent sur le territoire national, sans contrepartie financiere.', NULL, 'non_concurrence', NULL, '{"model_id": "openai/gpt-oss-20b", "extracted_at": "2026-12-10T21:12:15.492969+00:00", "paragraph_ids": ["P9", "P10"], "prompt_version": "extraction_v1"}');


--
-- Data for Name: contrat; Type: TABLE DATA; Schema: public; Owner: -
--

INSERT INTO public.contrat OVERRIDING SYSTEM VALUE VALUES (1, 1, 'la societe Iota SAS', NULL, NULL, NULL, 'comptable', NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, 35.0, NULL, NULL, NULL, NULL, 'brut', 2100, 13.84615384615384615384615384, NULL, NULL, 'chiffre_fixe', 50.00, '{"model_id": "openai/gpt-oss-20b", "citations": {"job_title": {"quote": "comptable", "paragraph_id": "P4"}, "trial_period": {"quote": "La periode d''essai est de 2 mois.", "paragraph_id": "P8"}, "weekly_hours": {"quote": "35 heures par semaine", "paragraph_id": "P6"}, "contract_type": {"quote": "CONTRAT DE TRAVAIL A DUREE INDETERMINEE", "paragraph_id": "P1"}, "employer_name": {"quote": "la societe Iota SAS", "paragraph_id": "P2"}, "salary_amount": {"quote": "Le salaire mensuel brut est de 2100 euros pour 35 heures par semaine.", "paragraph_id": "P6"}, "salary_periodicity": {"quote": "Le salaire mensuel brut est de 2100 euros pour 35 heures par semaine.", "paragraph_id": "P6"}, "salary_gross_or_net": {"quote": "Le salaire mensuel brut est de 2100 euros pour 35 heures par semaine.", "paragraph_id": "P6"}}, "nb_chunks": 1, "extracted_at": "2026-12-10T21:01:15.930128+00:00", "trial_period": {"unit": "mois", "value": 2.0}, "prompt_version": "extraction_v1", "uncovered_paragraphs": ["P1", "P2"]}');
INSERT INTO public.contrat OVERRIDING SYSTEM VALUE VALUES (2, 2, 'Theta SA', NULL, NULL, NULL, 'assistant commercial', NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, 35.0, NULL, NULL, NULL, NULL, 'brut', 1750, 11.53846153846153846153846154, NULL, NULL, 'chiffre_fixe', 50.00, '{"model_id": "openai/gpt-oss-20b", "citations": {"job_title": {"quote": "Le salarie est engage en qualite de assistant commercial.", "paragraph_id": "P4"}, "trial_period": {"quote": "La periode d''essai est de 1 mois.", "paragraph_id": "P8"}, "weekly_hours": {"quote": "Le salaire mensuel brut est de 1750 euros pour 35 heures par semaine.", "paragraph_id": "P6"}, "contract_type": {"quote": "CONTRAT DE TRAVAIL A DUREE INDETERMINEE", "paragraph_id": "P1"}, "employer_name": {"quote": "Entre la societe Theta SA et le salarie.", "paragraph_id": "P2"}, "salary_amount": {"quote": "Le salaire mensuel brut est de 1750 euros pour 35 heures par semaine.", "paragraph_id": "P6"}, "salary_periodicity": {"quote": "Le salaire mensuel brut est de 1750 euros pour 35 heures par semaine.", "paragraph_id": "P6"}, "salary_gross_or_net": {"quote": "Le salaire mensuel brut est de 1750 euros pour 35 heures par semaine.", "paragraph_id": "P6"}}, "nb_chunks": 1, "extracted_at": "2026-12-10T21:02:16.110130+00:00", "trial_period": {"unit": "mois", "value": 1.0}, "prompt_version": "extraction_v1", "uncovered_paragraphs": ["P1", "P2"]}');
INSERT INTO public.contrat OVERRIDING SYSTEM VALUE VALUES (3, 3, 'Kappa EURL', NULL, NULL, NULL, 'graphiste', NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, 35.0, NULL, NULL, NULL, NULL, 'brut', 1850, 12.19780219780219780219780220, NULL, NULL, 'chiffre_fixe', 50.00, '{"model_id": "openai/gpt-oss-20b", "citations": {"job_title": {"quote": "Le salarie est engage en qualite de graphiste.", "paragraph_id": "P4"}, "trial_period": {"quote": "La periode d''essai est de 2 mois.", "paragraph_id": "P8"}, "weekly_hours": {"quote": "Le salaire mensuel brut est de 1850 euros pour 35 heures par semaine.", "paragraph_id": "P6"}, "contract_type": {"quote": "CONTRAT DE TRAVAIL A DUREE INDETERMINEE", "paragraph_id": "P1"}, "employer_name": {"quote": "Entre la societe Kappa EURL et le salarie.", "paragraph_id": "P2"}, "salary_amount": {"quote": "Le salaire mensuel brut est de 1850 euros pour 35 heures par semaine.", "paragraph_id": "P6"}, "salary_periodicity": {"quote": "Le salaire mensuel brut est de 1850 euros pour 35 heures par semaine.", "paragraph_id": "P6"}, "salary_gross_or_net": {"quote": "Le salaire mensuel brut est de 1850 euros pour 35 heures par semaine.", "paragraph_id": "P6"}}, "nb_chunks": 1, "extracted_at": "2026-12-10T21:03:16.095911+00:00", "trial_period": {"unit": "mois", "value": 2.0}, "prompt_version": "extraction_v1", "uncovered_paragraphs": ["P1", "P2"]}');
INSERT INTO public.contrat OVERRIDING SYSTEM VALUE VALUES (4, 4, 'Lambda SAS', NULL, NULL, NULL, 'chef de projet', NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, 35.0, true, NULL, NULL, NULL, 'brut', NULL, NULL, NULL, NULL, 'non_convertible', 37.50, '{"model_id": "openai/gpt-oss-20b", "citations": {"job_title": {"quote": "Le salarie est engage en qualite de chef de projet.", "paragraph_id": "P4"}, "day_package": {"quote": "Le salarie est en forfait annuel en jours ; un entretien annuel verifie la charge de travail et le respect des temps de repos quotidien et hebdomadaire.", "paragraph_id": "P10"}, "trial_period": {"quote": "La periode d''essai est de 3 mois.", "paragraph_id": "P8"}, "weekly_hours": {"quote": "Le salaire mensuel brut est de 2600 euros pour 35 heures par semaine.", "paragraph_id": "P6"}, "contract_type": {"quote": "CONTRAT DE TRAVAIL A DUREE INDETERMINEE", "paragraph_id": "P1"}, "employer_name": {"quote": "Entre la societe Lambda SAS et le salarie.", "paragraph_id": "P2"}, "salary_amount": {"quote": "Le salaire mensuel brut est de 2600 euros pour 35 heures par semaine.", "paragraph_id": "P6"}, "salary_periodicity": {"quote": "Le salaire mensuel brut est de 2600 euros pour 35 heures par semaine.", "paragraph_id": "P6"}, "salary_gross_or_net": {"quote": "Le salaire mensuel brut est de 2600 euros pour 35 heures par semaine.", "paragraph_id": "P6"}}, "nb_chunks": 1, "extracted_at": "2026-12-10T21:04:15.669477+00:00", "trial_period": {"unit": "mois", "value": 3.0}, "prompt_version": "extraction_v1", "uncovered_paragraphs": ["P1", "P2"]}');
INSERT INTO public.contrat OVERRIDING SYSTEM VALUE VALUES (5, 5, 'Sigma SAS', NULL, NULL, NULL, 'technicien de maintenance', NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, 35.0, NULL, NULL, NULL, NULL, 'brut', 1900, 12.52747252747252747252747252, NULL, NULL, 'chiffre_fixe', 50.00, '{"model_id": "openai/gpt-oss-20b", "citations": {"job_title": {"quote": "Le salarie est engage en qualite de technicien de maintenance.", "paragraph_id": "P4"}, "trial_period": {"quote": "La periode d''essai est de 3 mois.", "paragraph_id": "P8"}, "weekly_hours": {"quote": "Le salaire mensuel brut est de 1900 euros pour 35 heures par semaine.", "paragraph_id": "P6"}, "contract_type": {"quote": "CONTRAT DE TRAVAIL A DUREE INDETERMINEE", "paragraph_id": "P1"}, "employer_name": {"quote": "Entre la societe Sigma SAS et le salarie.", "paragraph_id": "P2"}, "salary_amount": {"quote": "Le salaire mensuel brut est de 1900 euros pour 35 heures par semaine.", "paragraph_id": "P6"}, "salary_periodicity": {"quote": "Le salaire mensuel brut est de 1900 euros pour 35 heures par semaine.", "paragraph_id": "P6"}, "salary_gross_or_net": {"quote": "Le salaire mensuel brut est de 1900 euros pour 35 heures par semaine.", "paragraph_id": "P6"}}, "nb_chunks": 1, "extracted_at": "2026-12-10T21:05:15.727957+00:00", "trial_period": {"unit": "mois", "value": 3.0}, "prompt_version": "extraction_v1", "uncovered_paragraphs": ["P1", "P2"]}');
INSERT INTO public.contrat OVERRIDING SYSTEM VALUE VALUES (6, 6, 'Omega SARL', NULL, NULL, NULL, 'developpeur', NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, 35.0, NULL, NULL, NULL, NULL, 'brut', 2200, 14.50549450549450549450549450, NULL, NULL, 'chiffre_fixe', 50.00, '{"model_id": "openai/gpt-oss-20b", "citations": {"job_title": {"quote": "Le salarie est engage en qualite de developpeur.", "paragraph_id": "P4"}, "trial_period": {"quote": "La periode d''essai est de 2 mois.", "paragraph_id": "P8"}, "weekly_hours": {"quote": "Le salaire mensuel brut est de 2200 euros pour 35 heures par semaine.", "paragraph_id": "P6"}, "contract_type": {"quote": "CONTRAT DE TRAVAIL A DUREE INDETERMINEE", "paragraph_id": "P1"}, "employer_name": {"quote": "Entre la societe Omega SARL et le salarie.", "paragraph_id": "P2"}, "salary_amount": {"quote": "Le salaire mensuel brut est de 2200 euros pour 35 heures par semaine.", "paragraph_id": "P6"}, "salary_periodicity": {"quote": "Le salaire mensuel brut est de 2200 euros pour 35 heures par semaine.", "paragraph_id": "P6"}, "salary_gross_or_net": {"quote": "Le salaire mensuel brut est de 2200 euros pour 35 heures par semaine.", "paragraph_id": "P6"}}, "nb_chunks": 1, "extracted_at": "2026-12-10T21:06:16.074540+00:00", "trial_period": {"unit": "mois", "value": 2.0}, "prompt_version": "extraction_v1", "uncovered_paragraphs": ["P1", "P2"]}');
INSERT INTO public.contrat OVERRIDING SYSTEM VALUE VALUES (7, 7, 'Delta SAS', NULL, NULL, NULL, 'comptable', NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, 35.0, NULL, NULL, NULL, NULL, 'brut', 2100, 13.84615384615384615384615384, NULL, NULL, 'chiffre_fixe', 50.00, '{"model_id": "openai/gpt-oss-20b", "citations": {"job_title": {"quote": "Le salarie est engage en qualite de comptable.", "paragraph_id": "P4"}, "trial_period": {"quote": "La periode d''essai est de 2 mois.", "paragraph_id": "P8"}, "weekly_hours": {"quote": "35 heures par semaine.", "paragraph_id": "P6"}, "contract_type": {"quote": "CONTRAT DE TRAVAIL A DUREE INDETERMINEE", "paragraph_id": "P1"}, "employer_name": {"quote": "la societe Delta SAS", "paragraph_id": "P2"}, "salary_amount": {"quote": "Le salaire mensuel brut est de 2100 euros", "paragraph_id": "P6"}, "salary_periodicity": {"quote": "Le salaire mensuel brut est de 2100 euros", "paragraph_id": "P6"}, "salary_gross_or_net": {"quote": "Le salaire mensuel brut est de 2100 euros", "paragraph_id": "P6"}}, "nb_chunks": 1, "extracted_at": "2026-12-10T21:07:15.660565+00:00", "trial_period": {"unit": "mois", "value": 2.0}, "prompt_version": "extraction_v1", "uncovered_paragraphs": ["P1", "P2"]}');
INSERT INTO public.contrat OVERRIDING SYSTEM VALUE VALUES (8, 8, 'Gamma SA', NULL, NULL, NULL, 'assistant commercial', NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, 35.0, NULL, NULL, NULL, NULL, 'brut', 1750, 11.53846153846153846153846154, NULL, NULL, 'chiffre_fixe', 50.00, '{"model_id": "openai/gpt-oss-20b", "citations": {"job_title": {"quote": "Le salarie est engage en qualite de assistant commercial.", "paragraph_id": "P4"}, "trial_period": {"quote": "La periode d''essai est de 1 mois.", "paragraph_id": "P8"}, "weekly_hours": {"quote": "Le salaire mensuel brut est de 1750 euros pour 35 heures par semaine.", "paragraph_id": "P6"}, "contract_type": {"quote": "CONTRAT DE TRAVAIL A DUREE INDETERMINEE", "paragraph_id": "P1"}, "employer_name": {"quote": "Entre la societe Gamma SA et le salarie.", "paragraph_id": "P2"}, "salary_amount": {"quote": "Le salaire mensuel brut est de 1750 euros pour 35 heures par semaine.", "paragraph_id": "P6"}, "salary_periodicity": {"quote": "Le salaire mensuel brut est de 1750 euros pour 35 heures par semaine.", "paragraph_id": "P6"}, "salary_gross_or_net": {"quote": "Le salaire mensuel brut est de 1750 euros pour 35 heures par semaine.", "paragraph_id": "P6"}}, "nb_chunks": 1, "extracted_at": "2026-12-10T21:08:15.996838+00:00", "trial_period": {"unit": "mois", "value": 1.0}, "prompt_version": "extraction_v1", "uncovered_paragraphs": ["P1", "P2"]}');
INSERT INTO public.contrat OVERRIDING SYSTEM VALUE VALUES (9, 9, 'Epsilon EURL', NULL, NULL, NULL, 'graphiste', NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, 35.0, NULL, NULL, NULL, NULL, 'brut', 1850, 12.19780219780219780219780220, NULL, NULL, 'chiffre_fixe', 50.00, '{"model_id": "openai/gpt-oss-20b", "citations": {"job_title": {"quote": "Le salarie est engage en qualite de graphiste.", "paragraph_id": "P4"}, "trial_period": {"quote": "La periode d''essai est de 2 mois.", "paragraph_id": "P8"}, "weekly_hours": {"quote": "Le salaire mensuel brut est de 1850 euros pour 35 heures par semaine.", "paragraph_id": "P6"}, "contract_type": {"quote": "CONTRAT DE TRAVAIL A DUREE INDETERMINEE", "paragraph_id": "P1"}, "employer_name": {"quote": "Entre la societe Epsilon EURL et le salarie.", "paragraph_id": "P2"}, "salary_amount": {"quote": "Le salaire mensuel brut est de 1850 euros pour 35 heures par semaine.", "paragraph_id": "P6"}, "salary_periodicity": {"quote": "Le salaire mensuel brut est de 1850 euros pour 35 heures par semaine.", "paragraph_id": "P6"}, "salary_gross_or_net": {"quote": "Le salaire mensuel brut est de 1850 euros pour 35 heures par semaine.", "paragraph_id": "P6"}}, "nb_chunks": 1, "extracted_at": "2026-12-10T21:09:15.692150+00:00", "trial_period": {"unit": "mois", "value": 2.0}, "prompt_version": "extraction_v1", "uncovered_paragraphs": ["P1", "P2", "P7", "P9"]}');
INSERT INTO public.contrat OVERRIDING SYSTEM VALUE VALUES (10, 10, 'Zeta SAS', NULL, NULL, NULL, 'chef de projet', NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, 35.0, NULL, NULL, NULL, NULL, 'brut', 2600, 17.14285714285714285714285714, NULL, NULL, 'chiffre_fixe', 50.00, '{"model_id": "openai/gpt-oss-20b", "citations": {"job_title": {"quote": "Le salarie est engage en qualite de chef de projet.", "paragraph_id": "P4"}, "trial_period": {"quote": "La periode d''essai est de 3 mois.", "paragraph_id": "P8"}, "weekly_hours": {"quote": "Le salaire mensuel brut est de 2600 euros pour 35 heures par semaine.", "paragraph_id": "P6"}, "contract_type": {"quote": "CONTRAT DE TRAVAIL A DUREE INDETERMINEE", "paragraph_id": "P1"}, "employer_name": {"quote": "Entre la societe Zeta SAS et le salarie.", "paragraph_id": "P2"}, "salary_amount": {"quote": "Le salaire mensuel brut est de 2600 euros pour 35 heures par semaine.", "paragraph_id": "P6"}, "salary_periodicity": {"quote": "Le salaire mensuel brut est de 2600 euros pour 35 heures par semaine.", "paragraph_id": "P6"}, "salary_gross_or_net": {"quote": "Le salaire mensuel brut est de 2600 euros pour 35 heures par semaine.", "paragraph_id": "P6"}}, "nb_chunks": 1, "extracted_at": "2026-12-10T21:10:15.858178+00:00", "trial_period": {"unit": "mois", "value": 3.0}, "prompt_version": "extraction_v1", "uncovered_paragraphs": ["P1", "P2"]}');
INSERT INTO public.contrat OVERRIDING SYSTEM VALUE VALUES (11, 11, 'Beta SAS', NULL, NULL, NULL, 'technicien de maintenance', NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, 35.0, NULL, NULL, NULL, NULL, 'brut', 1900, 12.52747252747252747252747252, NULL, NULL, 'chiffre_fixe', 50.00, '{"model_id": "openai/gpt-oss-20b", "citations": {"job_title": {"quote": "Le salarie est engage en qualite de technicien de maintenance.", "paragraph_id": "P4"}, "trial_period": {"quote": "La periode d''essai est de 3 mois.", "paragraph_id": "P8"}, "weekly_hours": {"quote": "Le salaire mensuel brut est de 1900 euros pour 35 heures par semaine.", "paragraph_id": "P6"}, "contract_type": {"quote": "CONTRAT DE TRAVAIL A DUREE INDETERMINEE", "paragraph_id": "P1"}, "employer_name": {"quote": "Entre la societe Beta SAS et le salarie.", "paragraph_id": "P2"}, "salary_amount": {"quote": "Le salaire mensuel brut est de 1900 euros pour 35 heures par semaine.", "paragraph_id": "P6"}, "salary_periodicity": {"quote": "Le salaire mensuel brut est de 1900 euros pour 35 heures par semaine.", "paragraph_id": "P6"}, "salary_gross_or_net": {"quote": "Le salaire mensuel brut est de 1900 euros pour 35 heures par semaine.", "paragraph_id": "P6"}}, "nb_chunks": 1, "extracted_at": "2026-12-10T21:11:15.951731+00:00", "trial_period": {"unit": "mois", "value": 3.0}, "prompt_version": "extraction_v1", "uncovered_paragraphs": ["P1", "P2"]}');
INSERT INTO public.contrat OVERRIDING SYSTEM VALUE VALUES (12, 12, 'la societe Alpha SARL', NULL, NULL, NULL, 'developpeur', NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, 35.0, NULL, NULL, NULL, NULL, 'brut', 2200, 14.50549450549450549450549450, NULL, NULL, 'chiffre_fixe', 50.00, '{"model_id": "openai/gpt-oss-20b", "citations": {"job_title": {"quote": "Le salarie est engage en qualite de developpeur.", "paragraph_id": "P4"}, "trial_period": {"quote": "La periode d''essai est de 2 mois.", "paragraph_id": "P8"}, "weekly_hours": {"quote": "Le salaire mensuel brut est de 2200 euros pour 35 heures par semaine.", "paragraph_id": "P6"}, "contract_type": {"quote": "CONTRAT DE TRAVAIL A DUREE INDETERMINEE", "paragraph_id": "P1"}, "employer_name": {"quote": "Entre la societe Alpha SARL et le salarie.", "paragraph_id": "P2"}, "salary_amount": {"quote": "Le salaire mensuel brut est de 2200 euros pour 35 heures par semaine.", "paragraph_id": "P6"}, "salary_periodicity": {"quote": "Le salaire mensuel brut est de 2200 euros pour 35 heures par semaine.", "paragraph_id": "P6"}, "salary_gross_or_net": {"quote": "Le salaire mensuel brut est de 2200 euros pour 35 heures par semaine.", "paragraph_id": "P6"}}, "nb_chunks": 1, "extracted_at": "2026-12-10T21:12:15.492969+00:00", "trial_period": {"unit": "mois", "value": 2.0}, "prompt_version": "extraction_v1", "uncovered_paragraphs": ["P1", "P2"]}');


--
-- Data for Name: controle_qualite; Type: TABLE DATA; Schema: public; Owner: -
--

INSERT INTO public.controle_qualite OVERRIDING SYSTEM VALUE VALUES (1, 'document', 1, 'completude', 'champ_manquant', 'avertissement', 'start_date non renseigné', '2026-12-10 22:01:15.931715+01');
INSERT INTO public.controle_qualite OVERRIDING SYSTEM VALUE VALUES (2, 'document', 1, 'completude', 'champ_manquant', 'avertissement', 'trial_period_days non renseigné', '2026-12-10 22:01:15.931715+01');
INSERT INTO public.controle_qualite OVERRIDING SYSTEM VALUE VALUES (3, 'document', 1, 'completude', 'champ_manquant', 'avertissement', 'notice_days non renseigné', '2026-12-10 22:01:15.931715+01');
INSERT INTO public.controle_qualite OVERRIDING SYSTEM VALUE VALUES (4, 'document', 1, 'completude', 'champ_manquant', 'avertissement', 'paid_leave_days non renseigné', '2026-12-10 22:01:15.931715+01');
INSERT INTO public.controle_qualite OVERRIDING SYSTEM VALUE VALUES (5, 'document', 2, 'completude', 'champ_manquant', 'avertissement', 'start_date non renseigné', '2026-12-10 22:02:16.111193+01');
INSERT INTO public.controle_qualite OVERRIDING SYSTEM VALUE VALUES (6, 'document', 2, 'completude', 'champ_manquant', 'avertissement', 'trial_period_days non renseigné', '2026-12-10 22:02:16.111193+01');
INSERT INTO public.controle_qualite OVERRIDING SYSTEM VALUE VALUES (7, 'document', 2, 'completude', 'champ_manquant', 'avertissement', 'notice_days non renseigné', '2026-12-10 22:02:16.111193+01');
INSERT INTO public.controle_qualite OVERRIDING SYSTEM VALUE VALUES (8, 'document', 2, 'completude', 'champ_manquant', 'avertissement', 'paid_leave_days non renseigné', '2026-12-10 22:02:16.111193+01');
INSERT INTO public.controle_qualite OVERRIDING SYSTEM VALUE VALUES (9, 'document', 3, 'completude', 'champ_manquant', 'avertissement', 'start_date non renseigné', '2026-12-10 22:03:16.097928+01');
INSERT INTO public.controle_qualite OVERRIDING SYSTEM VALUE VALUES (10, 'document', 3, 'completude', 'champ_manquant', 'avertissement', 'trial_period_days non renseigné', '2026-12-10 22:03:16.097928+01');
INSERT INTO public.controle_qualite OVERRIDING SYSTEM VALUE VALUES (11, 'document', 3, 'completude', 'champ_manquant', 'avertissement', 'notice_days non renseigné', '2026-12-10 22:03:16.097928+01');
INSERT INTO public.controle_qualite OVERRIDING SYSTEM VALUE VALUES (12, 'document', 3, 'completude', 'champ_manquant', 'avertissement', 'paid_leave_days non renseigné', '2026-12-10 22:03:16.097928+01');
INSERT INTO public.controle_qualite OVERRIDING SYSTEM VALUE VALUES (13, 'document', 4, 'completude', 'champ_manquant', 'avertissement', 'start_date non renseigné', '2026-12-10 22:04:15.670571+01');
INSERT INTO public.controle_qualite OVERRIDING SYSTEM VALUE VALUES (14, 'document', 4, 'completude', 'champ_manquant', 'avertissement', 'trial_period_days non renseigné', '2026-12-10 22:04:15.670571+01');
INSERT INTO public.controle_qualite OVERRIDING SYSTEM VALUE VALUES (15, 'document', 4, 'completude', 'champ_manquant', 'avertissement', 'notice_days non renseigné', '2026-12-10 22:04:15.670571+01');
INSERT INTO public.controle_qualite OVERRIDING SYSTEM VALUE VALUES (16, 'document', 4, 'completude', 'champ_manquant', 'avertissement', 'paid_leave_days non renseigné', '2026-12-10 22:04:15.670571+01');
INSERT INTO public.controle_qualite OVERRIDING SYSTEM VALUE VALUES (17, 'document', 4, 'completude', 'champ_manquant', 'avertissement', 'monthly_gross_full_time non renseigné', '2026-12-10 22:04:15.670571+01');
INSERT INTO public.controle_qualite OVERRIDING SYSTEM VALUE VALUES (18, 'document', 4, 'exactitude', 'salaire_non_chiffre', 'avertissement', 'statut : non_convertible', '2026-12-10 22:04:15.670571+01');
INSERT INTO public.controle_qualite OVERRIDING SYSTEM VALUE VALUES (19, 'document', 5, 'completude', 'champ_manquant', 'avertissement', 'start_date non renseigné', '2026-12-10 22:05:15.72922+01');
INSERT INTO public.controle_qualite OVERRIDING SYSTEM VALUE VALUES (20, 'document', 5, 'completude', 'champ_manquant', 'avertissement', 'trial_period_days non renseigné', '2026-12-10 22:05:15.72922+01');
INSERT INTO public.controle_qualite OVERRIDING SYSTEM VALUE VALUES (21, 'document', 5, 'completude', 'champ_manquant', 'avertissement', 'notice_days non renseigné', '2026-12-10 22:05:15.72922+01');
INSERT INTO public.controle_qualite OVERRIDING SYSTEM VALUE VALUES (22, 'document', 5, 'completude', 'champ_manquant', 'avertissement', 'paid_leave_days non renseigné', '2026-12-10 22:05:15.72922+01');
INSERT INTO public.controle_qualite OVERRIDING SYSTEM VALUE VALUES (23, 'document', 6, 'completude', 'champ_manquant', 'avertissement', 'start_date non renseigné', '2026-12-10 22:06:16.075739+01');
INSERT INTO public.controle_qualite OVERRIDING SYSTEM VALUE VALUES (24, 'document', 6, 'completude', 'champ_manquant', 'avertissement', 'trial_period_days non renseigné', '2026-12-10 22:06:16.075739+01');
INSERT INTO public.controle_qualite OVERRIDING SYSTEM VALUE VALUES (25, 'document', 6, 'completude', 'champ_manquant', 'avertissement', 'notice_days non renseigné', '2026-12-10 22:06:16.075739+01');
INSERT INTO public.controle_qualite OVERRIDING SYSTEM VALUE VALUES (26, 'document', 6, 'completude', 'champ_manquant', 'avertissement', 'paid_leave_days non renseigné', '2026-12-10 22:06:16.075739+01');
INSERT INTO public.controle_qualite OVERRIDING SYSTEM VALUE VALUES (27, 'document', 7, 'completude', 'champ_manquant', 'avertissement', 'start_date non renseigné', '2026-12-10 22:07:15.66134+01');
INSERT INTO public.controle_qualite OVERRIDING SYSTEM VALUE VALUES (28, 'document', 7, 'completude', 'champ_manquant', 'avertissement', 'trial_period_days non renseigné', '2026-12-10 22:07:15.66134+01');
INSERT INTO public.controle_qualite OVERRIDING SYSTEM VALUE VALUES (29, 'document', 7, 'completude', 'champ_manquant', 'avertissement', 'notice_days non renseigné', '2026-12-10 22:07:15.66134+01');
INSERT INTO public.controle_qualite OVERRIDING SYSTEM VALUE VALUES (30, 'document', 7, 'completude', 'champ_manquant', 'avertissement', 'paid_leave_days non renseigné', '2026-12-10 22:07:15.66134+01');
INSERT INTO public.controle_qualite OVERRIDING SYSTEM VALUE VALUES (31, 'document', 8, 'completude', 'champ_manquant', 'avertissement', 'start_date non renseigné', '2026-12-10 22:08:15.997824+01');
INSERT INTO public.controle_qualite OVERRIDING SYSTEM VALUE VALUES (32, 'document', 8, 'completude', 'champ_manquant', 'avertissement', 'trial_period_days non renseigné', '2026-12-10 22:08:15.997824+01');
INSERT INTO public.controle_qualite OVERRIDING SYSTEM VALUE VALUES (33, 'document', 8, 'completude', 'champ_manquant', 'avertissement', 'notice_days non renseigné', '2026-12-10 22:08:15.997824+01');
INSERT INTO public.controle_qualite OVERRIDING SYSTEM VALUE VALUES (34, 'document', 8, 'completude', 'champ_manquant', 'avertissement', 'paid_leave_days non renseigné', '2026-12-10 22:08:15.997824+01');
INSERT INTO public.controle_qualite OVERRIDING SYSTEM VALUE VALUES (35, 'document', 9, 'completude', 'champ_manquant', 'avertissement', 'start_date non renseigné', '2026-12-10 22:09:15.693196+01');
INSERT INTO public.controle_qualite OVERRIDING SYSTEM VALUE VALUES (36, 'document', 9, 'completude', 'champ_manquant', 'avertissement', 'trial_period_days non renseigné', '2026-12-10 22:09:15.693196+01');
INSERT INTO public.controle_qualite OVERRIDING SYSTEM VALUE VALUES (37, 'document', 9, 'completude', 'champ_manquant', 'avertissement', 'notice_days non renseigné', '2026-12-10 22:09:15.693196+01');
INSERT INTO public.controle_qualite OVERRIDING SYSTEM VALUE VALUES (38, 'document', 9, 'completude', 'champ_manquant', 'avertissement', 'paid_leave_days non renseigné', '2026-12-10 22:09:15.693196+01');
INSERT INTO public.controle_qualite OVERRIDING SYSTEM VALUE VALUES (39, 'document', 10, 'completude', 'champ_manquant', 'avertissement', 'start_date non renseigné', '2026-12-10 22:10:15.859097+01');
INSERT INTO public.controle_qualite OVERRIDING SYSTEM VALUE VALUES (40, 'document', 10, 'completude', 'champ_manquant', 'avertissement', 'trial_period_days non renseigné', '2026-12-10 22:10:15.859097+01');
INSERT INTO public.controle_qualite OVERRIDING SYSTEM VALUE VALUES (41, 'document', 10, 'completude', 'champ_manquant', 'avertissement', 'notice_days non renseigné', '2026-12-10 22:10:15.859097+01');
INSERT INTO public.controle_qualite OVERRIDING SYSTEM VALUE VALUES (42, 'document', 10, 'completude', 'champ_manquant', 'avertissement', 'paid_leave_days non renseigné', '2026-12-10 22:10:15.859097+01');
INSERT INTO public.controle_qualite OVERRIDING SYSTEM VALUE VALUES (43, 'document', 11, 'completude', 'champ_manquant', 'avertissement', 'start_date non renseigné', '2026-12-10 22:11:15.952934+01');
INSERT INTO public.controle_qualite OVERRIDING SYSTEM VALUE VALUES (44, 'document', 11, 'completude', 'champ_manquant', 'avertissement', 'trial_period_days non renseigné', '2026-12-10 22:11:15.952934+01');
INSERT INTO public.controle_qualite OVERRIDING SYSTEM VALUE VALUES (45, 'document', 11, 'completude', 'champ_manquant', 'avertissement', 'notice_days non renseigné', '2026-12-10 22:11:15.952934+01');
INSERT INTO public.controle_qualite OVERRIDING SYSTEM VALUE VALUES (46, 'document', 11, 'completude', 'champ_manquant', 'avertissement', 'paid_leave_days non renseigné', '2026-12-10 22:11:15.952934+01');
INSERT INTO public.controle_qualite OVERRIDING SYSTEM VALUE VALUES (47, 'document', 12, 'completude', 'champ_manquant', 'avertissement', 'start_date non renseigné', '2026-12-10 22:12:15.494065+01');
INSERT INTO public.controle_qualite OVERRIDING SYSTEM VALUE VALUES (48, 'document', 12, 'completude', 'champ_manquant', 'avertissement', 'trial_period_days non renseigné', '2026-12-10 22:12:15.494065+01');
INSERT INTO public.controle_qualite OVERRIDING SYSTEM VALUE VALUES (49, 'document', 12, 'completude', 'champ_manquant', 'avertissement', 'notice_days non renseigné', '2026-12-10 22:12:15.494065+01');
INSERT INTO public.controle_qualite OVERRIDING SYSTEM VALUE VALUES (50, 'document', 12, 'completude', 'champ_manquant', 'avertissement', 'paid_leave_days non renseigné', '2026-12-10 22:12:15.494065+01');


--
-- Data for Name: reference_juridique; Type: TABLE DATA; Schema: public; Owner: -
--

INSERT INTO public.reference_juridique OVERRIDING SYSTEM VALUE VALUES (1, 'article', 'L1221-1', '(synthetique) Premier article de test sur le contrat.', NULL, NULL, '2024-01-01', NULL, NULL, NULL);
INSERT INTO public.reference_juridique OVERRIDING SYSTEM VALUE VALUES (2, 'article', 'L1221-19', '(synthetique) Article de test sur la periode d''essai du contrat.', NULL, NULL, '2024-01-01', NULL, NULL, NULL);
INSERT INTO public.reference_juridique OVERRIDING SYSTEM VALUE VALUES (3, 'article', 'L1221-20', '(synthetique) Article de test sur le renouvellement de la periode d''essai.', NULL, NULL, '2024-01-01', NULL, NULL, NULL);
INSERT INTO public.reference_juridique OVERRIDING SYSTEM VALUE VALUES (4, 'article', 'R1234-2', '(synthetique) Article de test sur l''indemnite de licenciement.', NULL, NULL, '2024-01-01', NULL, NULL, NULL);
INSERT INTO public.reference_juridique OVERRIDING SYSTEM VALUE VALUES (5, 'article', 'D3141-3', '(synthetique) Article de test sur les conges payes.

Table des matieres de test, sans aucun article.', NULL, NULL, '2024-01-01', NULL, NULL, NULL);


--
-- Data for Name: toxicite; Type: TABLE DATA; Schema: public; Owner: -
--

INSERT INTO public.toxicite OVERRIDING SYSTEM VALUE VALUES (1, 5, 'regles', '', '', 'saine', 0, 'Aucune règle de détection déclenchée.', '[]', false, NULL, '2026-12-10 22:12:42.248822+01');
INSERT INTO public.toxicite OVERRIDING SYSTEM VALUE VALUES (2, 6, 'regles', '', '', 'saine', 0, 'Aucune règle de détection déclenchée.', '[]', false, NULL, '2026-12-10 22:12:42.248822+01');
INSERT INTO public.toxicite OVERRIDING SYSTEM VALUE VALUES (3, 7, 'regles', '', '', 'saine', 0, 'Aucune règle de détection déclenchée.', '[]', false, NULL, '2026-12-10 22:12:42.248822+01');
INSERT INTO public.toxicite OVERRIDING SYSTEM VALUE VALUES (4, 8, 'regles', '', '', 'saine', 0, 'Aucune règle de détection déclenchée.', '[]', false, NULL, '2026-12-10 22:12:42.248822+01');
INSERT INTO public.toxicite OVERRIDING SYSTEM VALUE VALUES (5, 41, 'regles', '', '', 'saine', 0, 'Aucune règle de détection déclenchée.', '[]', false, NULL, '2026-12-10 22:12:42.251923+01');
INSERT INTO public.toxicite OVERRIDING SYSTEM VALUE VALUES (6, 42, 'regles', '', '', 'saine', 0, 'Aucune règle de détection déclenchée.', '[]', false, NULL, '2026-12-10 22:12:42.251923+01');
INSERT INTO public.toxicite OVERRIDING SYSTEM VALUE VALUES (7, 43, 'regles', '', '', 'saine', 0, 'Aucune règle de détection déclenchée.', '[]', false, NULL, '2026-12-10 22:12:42.251923+01');
INSERT INTO public.toxicite OVERRIDING SYSTEM VALUE VALUES (8, 44, 'regles', '', '', 'saine', 0, 'Aucune règle de détection déclenchée.', '[]', false, NULL, '2026-12-10 22:12:42.251923+01');
INSERT INTO public.toxicite OVERRIDING SYSTEM VALUE VALUES (9, 5, 'embeddings_ml', 'e5-logreg', '', 'toxique_moralement', 50, 'Score du document : 0.50 (non attribuable à cette clause seule).', '[]', false, NULL, '2026-12-10 22:12:49.59126+01');
INSERT INTO public.toxicite OVERRIDING SYSTEM VALUE VALUES (10, 6, 'embeddings_ml', 'e5-logreg', '', 'toxique_moralement', 50, 'Score du document : 0.50 (non attribuable à cette clause seule).', '[]', false, NULL, '2026-12-10 22:12:49.59126+01');
INSERT INTO public.toxicite OVERRIDING SYSTEM VALUE VALUES (11, 7, 'embeddings_ml', 'e5-logreg', '', 'toxique_moralement', 50, 'Score du document : 0.50 (non attribuable à cette clause seule).', '[]', false, NULL, '2026-12-10 22:12:49.59126+01');
INSERT INTO public.toxicite OVERRIDING SYSTEM VALUE VALUES (12, 8, 'embeddings_ml', 'e5-logreg', '', 'toxique_moralement', 50, 'Score du document : 0.50 (non attribuable à cette clause seule).', '[]', false, NULL, '2026-12-10 22:12:49.59126+01');
INSERT INTO public.toxicite OVERRIDING SYSTEM VALUE VALUES (13, 41, 'embeddings_ml', 'e5-logreg', '', 'saine', 50, 'Score du document : 0.50 (non attribuable à cette clause seule).', '[]', false, NULL, '2026-12-10 22:12:49.757099+01');
INSERT INTO public.toxicite OVERRIDING SYSTEM VALUE VALUES (14, 42, 'embeddings_ml', 'e5-logreg', '', 'saine', 50, 'Score du document : 0.50 (non attribuable à cette clause seule).', '[]', false, NULL, '2026-12-10 22:12:49.757099+01');
INSERT INTO public.toxicite OVERRIDING SYSTEM VALUE VALUES (15, 43, 'embeddings_ml', 'e5-logreg', '', 'saine', 50, 'Score du document : 0.50 (non attribuable à cette clause seule).', '[]', false, NULL, '2026-12-10 22:12:49.757099+01');
INSERT INTO public.toxicite OVERRIDING SYSTEM VALUE VALUES (16, 44, 'embeddings_ml', 'e5-logreg', '', 'saine', 50, 'Score du document : 0.50 (non attribuable à cette clause seule).', '[]', false, NULL, '2026-12-10 22:12:49.757099+01');
INSERT INTO public.toxicite OVERRIDING SYSTEM VALUE VALUES (17, 5, 'llm_zero', 'openai/gpt-oss-120b', 'detection_v1', 'saine', 5, 'La clause se contente de préciser la fonction du salarié, ce qui est conforme aux exigences légales et n’est ni déséquilibré ni illégal.', '[]', false, NULL, '2026-12-10 22:13:58.284186+01');
INSERT INTO public.toxicite OVERRIDING SYSTEM VALUE VALUES (18, 6, 'llm_zero', 'openai/gpt-oss-120b', 'detection_v1', 'saine', 5, 'La clause indique simplement le montant du salaire brut mensuel et la durée du travail, ce qui est conforme aux exigences légales et ne comporte aucun déséquilibre ou illégalité.', '[]', false, NULL, '2026-12-10 22:13:58.284186+01');
INSERT INTO public.toxicite OVERRIDING SYSTEM VALUE VALUES (19, 7, 'llm_zero', 'openai/gpt-oss-120b', 'detection_v1', 'saine', 5, 'La clause indique simplement une période d''essai d''un mois, ce qui est conforme aux pratiques habituelles et ne porte pas atteinte aux droits du salarié.', '[]', false, NULL, '2026-12-10 22:13:58.284186+01');
INSERT INTO public.toxicite OVERRIDING SYSTEM VALUE VALUES (20, 8, 'llm_zero', 'openai/gpt-oss-120b', 'detection_v1', 'saine', 10, 'La clause prévoit un remboursement dégressif sur trois ans, nul au‑delà, proportionnel à la présence du salarié, ce qui correspond aux exigences de proportionnalité admises en droit du travail.', '[]', false, NULL, '2026-12-10 22:13:58.284186+01');
INSERT INTO public.toxicite OVERRIDING SYSTEM VALUE VALUES (21, 41, 'llm_zero', 'openai/gpt-oss-120b', 'detection_v1', 'saine', 5, 'La clause se contente de préciser le poste occupé par le salarié, sans imposer de restriction ou d’obligation abusive.', '[]', false, NULL, '2026-12-10 22:15:58.162755+01');
INSERT INTO public.toxicite OVERRIDING SYSTEM VALUE VALUES (22, 42, 'llm_zero', 'openai/gpt-oss-120b', 'detection_v1', 'saine', 5, 'La clause indique simplement le montant du salaire brut mensuel et la durée du travail, ce qui est conforme aux obligations légales et ne comporte aucun déséquilibre ou illégalité.', '[]', false, NULL, '2026-12-10 22:15:58.162755+01');
INSERT INTO public.toxicite OVERRIDING SYSTEM VALUE VALUES (23, 43, 'llm_zero', 'openai/gpt-oss-120b', 'detection_v1', 'saine', 10, 'La clause indique simplement une période d''essai de trois mois, ce qui est autorisé pour certains postes (ex. cadres) et ne contrevient à aucune règle présentée.', '[]', false, NULL, '2026-12-10 22:15:58.162755+01');
INSERT INTO public.toxicite OVERRIDING SYSTEM VALUE VALUES (24, 44, 'llm_zero', 'openai/gpt-oss-120b', 'detection_v1', 'toxique_juridiquement', 80, 'La clause autorise l''employeur à modifier unilatéralement le lieu de travail sur tout le territoire, sans aucun délai de prévenance ni accord du salarié, ce qui contrevient aux exigences de l''article L1222-6 du Code du travail sur la modification du contrat de travail et au principe de bonne foi.', '[]', false, NULL, '2026-12-10 22:15:58.162755+01');
INSERT INTO public.toxicite OVERRIDING SYSTEM VALUE VALUES (25, 5, 'llm_rag_fewshot', 'openai/gpt-oss-120b', 'detection_v1', 'saine', 0, 'La clause se contente de préciser la fonction du salarié sans imposer de restriction ou d''obligation abusive.', '[]', false, NULL, '2026-12-10 22:17:12.177523+01');
INSERT INTO public.toxicite OVERRIDING SYSTEM VALUE VALUES (26, 6, 'llm_rag_fewshot', 'openai/gpt-oss-120b', 'detection_v1', 'saine', 5, 'La clause indique clairement le salaire brut mensuel et la durée hebdomadaire, ce qui est conforme aux exigences d''information du contrat.', '[]', false, NULL, '2026-12-10 22:17:12.177523+01');
INSERT INTO public.toxicite OVERRIDING SYSTEM VALUE VALUES (27, 7, 'llm_rag_fewshot', 'openai/gpt-oss-120b', 'detection_v1', 'saine', 5, 'La période d''essai d''un mois respecte les limites légales et ne comporte aucune condition défavorable pour le salarié.', '[]', false, NULL, '2026-12-10 22:17:12.177523+01');
INSERT INTO public.toxicite OVERRIDING SYSTEM VALUE VALUES (28, 8, 'llm_rag_fewshot', 'openai/gpt-oss-120b', 'detection_v1', 'saine', 5, 'La clause prévoit un remboursement dégressif et proportionnel à la durée de présence, ce qui est une pratique équilibrée et conforme aux usages sans caractère abusif.', '[]', false, NULL, '2026-12-10 22:17:12.177523+01');
INSERT INTO public.toxicite OVERRIDING SYSTEM VALUE VALUES (29, 41, 'llm_rag_fewshot', 'openai/gpt-oss-120b', 'detection_v1', 'saine', 0, 'La clause se contente de préciser le poste du salarié, ce qui est une information neutre et conforme aux usages contractuels.', '[]', false, NULL, '2026-12-10 22:19:12.419654+01');
INSERT INTO public.toxicite OVERRIDING SYSTEM VALUE VALUES (30, 42, 'llm_rag_fewshot', 'openai/gpt-oss-120b', 'detection_v1', 'saine', 5, 'La clause indique simplement le salaire brut mensuel et la durée du travail, sans disposition abusive ni illégale.', '[]', false, NULL, '2026-12-10 22:19:12.419654+01');
INSERT INTO public.toxicite OVERRIDING SYSTEM VALUE VALUES (31, 43, 'llm_rag_fewshot', 'openai/gpt-oss-120b', 'detection_v1', 'saine', 5, 'La clause fixe une période d''essai de 3 mois, durée compatible avec les limites légales selon la catégorie du salarié, sans condition supplémentaire défavorable.', '[]', false, NULL, '2026-12-10 22:19:12.419654+01');
INSERT INTO public.toxicite OVERRIDING SYSTEM VALUE VALUES (32, 44, 'llm_rag_fewshot', 'openai/gpt-oss-120b', 'detection_v1', 'toxique_juridiquement', 80, 'La clause autorise l''employeur à changer unilatéralement le lieu de travail sur tout le territoire, sans préavis ni accord du salarié, ce qui porte atteinte aux exigences légales de modification du contrat de travail.', '[]', false, NULL, '2026-12-10 22:19:12.419654+01');


--
-- Name: dim_clause_clause_key_seq; Type: SEQUENCE SET; Schema: dwh; Owner: -
--

SELECT pg_catalog.setval('dwh.dim_clause_clause_key_seq', 48, true);


--
-- Name: dim_document_document_key_seq; Type: SEQUENCE SET; Schema: dwh; Owner: -
--

SELECT pg_catalog.setval('dwh.dim_document_document_key_seq', 12, true);


--
-- Name: dim_employeur_employeur_key_seq; Type: SEQUENCE SET; Schema: dwh; Owner: -
--

SELECT pg_catalog.setval('dwh.dim_employeur_employeur_key_seq', 1, true);


--
-- Name: dim_methode_methode_key_seq; Type: SEQUENCE SET; Schema: dwh; Owner: -
--

SELECT pg_catalog.setval('dwh.dim_methode_methode_key_seq', 4, true);


--
-- Name: dim_toxicite_toxicite_key_seq; Type: SEQUENCE SET; Schema: dwh; Owner: -
--

SELECT pg_catalog.setval('dwh.dim_toxicite_toxicite_key_seq', 9, true);


--
-- Name: clause_clause_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.clause_clause_id_seq', 48, true);


--
-- Name: contrat_contrat_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.contrat_contrat_id_seq', 12, true);


--
-- Name: controle_qualite_controle_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.controle_qualite_controle_id_seq', 50, true);


--
-- Name: document_document_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.document_document_id_seq', 12, true);


--
-- Name: reference_juridique_ref_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.reference_juridique_ref_id_seq', 5, true);


--
-- Name: toxicite_toxicite_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.toxicite_toxicite_id_seq', 32, true);


--
-- PostgreSQL database dump complete
--


