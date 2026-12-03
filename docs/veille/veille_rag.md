# Veille Technologique : Bonnes Pratiques des Systèmes RAG Multimodaux

**Projet :** MaintiDoc — Assistant documentaire multimodal pour la maintenance (Atlas Arena)  
**Équipe :** BENLAAMA · **Livrable 2 (Semaine 2)** · **Décembre 2026**

---

## 1. Méthode de veille

Pour orienter les choix d'implémentation du Livrable 2, nous nous sommes posé quatre questions opérationnelles :
1. Comment découper des manuels et tableaux techniques sans casser le sens des procédures ni perdre les numéros de page ?
2. Comment retrouver à la fois des passages textuels en français, des codes d'alarme exacts et des photographies de voyants ?
3. Où appliquer le contrôle d'accès par groupe pour garantir zéro fuite documentaire sans dégrader le rappel ?
4. Comment évaluer quantitativement la recherche avant même d'intégrer le modèle vision-langage (Semaine 3) ?

La veille a été conduite entre novembre et décembre 2026 en croisant les documentations officielles (Qdrant), des prépublications arXiv récentes (2023–2024) et des retours d'ingénierie (NVIDIA Technical Blog), complétés par des recherches ciblées pour identifier les articles de référence. Chaque source retenue ([S1]–[S6]) a été ouverte, lue et recensée dans `sources_veille.csv`.

---

## 2. Fiches thématiques

### Fiche 1 — Découpage des documents (*Chunking*)

- **Problème résolu :** Les manuels techniques contiennent des procédures numérotées, des tableaux de codes d'alarme (`E10`, `C101`, `D02`) et des schémas. Un découpage naïf à taille fixe coupe une consigne de sécurité ou sépare un code d'alarme de sa signification, ce qui fausse la recherche et empêche de citer la bonne page.
- **Approches courantes :** (a) Découpage à taille fixe avec chevauchement (*overlap*) ; (b) Découpage par structure documentaire (titres, paragraphes, tableaux) ; (c) Découpage par page entière ou *semantic chunking* par similarité d'embeddings [S6].
- **Avantages et limites :** Les benchmarks NVIDIA [S6] montrent que les requêtes factuelles précises profitent de passages courts (256–512 tokens), tandis que le découpage par page préserve le contexte global des PDF structurés au prix d'un bruit plus élevé. Le *semantic chunking* améliore la cohésion thématique mais augmente fortement le coût d'ingestion.
- **Décision pour MaintiDoc :** Nous appliquons un découpage structurel par paragraphes plafonné à **512 caractères** avec un chevauchement de **50 caractères** (`src/ingestion/chunker.py`), en conservant systématiquement `document_id`, `page`, `element_id` et `equipement_id`. Ce compromis garde chaque entrée de tableau ou étape de procédure dans une unité dense, légère et traçable à la page exacte.

---

### Fiche 2 — Recherche hybride et fusion de classements

- **Problème résolu :** Les embeddings denses excellent sur les reformulations en langage naturel (« voyant qui clignote sur le boîtier »), mais peinent parfois sur les identifiants exacts (`C101`, `SRV-MERGE-01`, `18 N·m`). Par ailleurs, dans un système multimodal, il faut combiner des classements issus de modèles différents (BGE-M3 et CLIP) dont les scores cosinus ne sont pas directement comparables.
- **Approches courantes :** (a) Recherche hybride dense + lexicale (BM25 / vecteurs creux BGE-M3) [S3] ; (b) Fusion tardive par *Reciprocal Rank Fusion* (RRF) ou normalisation de distribution (DBSF) [S2]. BGE-M3 produit nativement des représentations denses, creuses et multi-vecteurs sur plus de 100 langues jusqu'à 8 192 tokens [S3].
- **Avantages et limites :** La RRF (`1 / (k + rang)` avec `k = 60`) ne requiert aucune calibration de scores hétérogènes et reste simple à déboguer [S2]. Toutefois, elle dépend de la qualité des listes candidates en amont (*prefetch*) et n'exploite pas les écarts fins de similarité comme un reranker croisé.
- **Décision pour MaintiDoc :** Nous **appliquons dès le Livrable 2** la fusion RRF (`k = 60`, `limit = 20` par voie) dans `src/recherche/multimodal_search.py` pour combiner recherche textuelle (BGE-M3), recherche image-par-texte et recherche image-par-image (CLIP). L'ajout d'une voie lexicale creuse/BM25 et d'un reranker multilingue adapté est **reporté aux Semaines 4–5** conformément au cahier des charges.

---

### Fiche 3 — Recherche multimodale (texte, figures et photos)

- **Problème résolu :** Un technicien sur le terrain prend souvent en photo un voyant orange ou un écran `SYNC ERROR` sans connaître le terme exact du manuel. Or les pipelines purement textuels ignorent le contenu visuel des schémas et des photographies de référence.
- **Approches courantes :** (a) Extraction des figures + OCR des scans + indexation duale par encodeur contrastif multilingue compatible CLIP/SigLIP ; (b) Génération préalable de légendes textuelles via un VLM ; (c) Indexation directe des pages en images par VLM à interaction tardive (*ColPali*) [S4].
- **Avantages et limites :** ColPali évite la fragilité de l'OCR sur les tableaux et captures complexes et surpasse les bi-encodeurs classiques sur le benchmark ViDoRe [S4], mais exige un stockage multi-vecteurs important et un GPU conséquent à l'indexation. Les encodeurs contrastifs bilingues/multilingues (XLM-CLIP, SigLIP) sont légers, déployables sur CPU ou GPU modeste et permettent une requête directe texte→image et image→image, bien qu'ils distinguent parfois mal deux voyants orange visuellement proches.
- **Décision pour MaintiDoc :** Nous retenons une double collection Qdrant (`maintidoc_text` avec BGE-M3 1024d et `maintidoc_images` avec `xlm-roberta-base-ViT-B-32` 512d) complétée par la conservation des images originales pour le VLM en Semaine 3. L'OCR local (comparé entre RapidOCR et EasyOCR) assure l'extraction des PDF scannés sans dépendance cloud.

---

### Fiche 4 — Métadonnées et contrôle d'accès (*Pre-filtering*)

- **Problème résolu :** Dans un stade, un technicien capteurs (`famille_1`) ne doit jamais consulter les procédures serveurs (`famille_2`), et aucun technicien ne doit accéder aux rapports réservés aux `responsables`. Un filtrage naïf *après* la recherche (*post-filtering*) réduit le nombre de résultats retournés (voire renvoie 0 résultat si le top-k brut ne contient que des documents interdits) et expose à des fuites si une route d'ouverture d'image contourne le moteur.
- **Approches courantes :** (a) *Pre-filtering* natif lors de la traversée de l'index HNSW dans la base vectorielle [S1] ; (b) Contrôle d'accès applicatif double couche sur les points d'entrée d'ouverture de fichiers/images.
- **Avantages et limites :** Qdrant évalue les clauses `must` + `MatchAny` directement pendant la traversée du graphe HNSW (*Filterable HNSW*), préservant le rappel sur le sous-corpus autorisé sans post-traitement coûteux [S1]. Il faut toutefois stocker les groupes sous forme de liste de mots-clés (`list[str]`) et indexer le champ en production ; une chaîne concaténée non découpée ferait échouer `MatchAny`.
- **Décision pour MaintiDoc :** Nous **appliquons** le pré-filtrage natif Qdrant (`FieldCondition(key="groupes_acces", match=MatchAny(any=groupes))`) dans `src/indexation/vector_store.py`, doublé d'une vérification sur l'endpoint protégé `/element_image` (`src/api.py`) et vérifié par 6 tests automatisés (`tests/test_acces.py`).

---

### Fiche 5 — Évaluation du RAG avant génération

- **Problème résolu :** Sans jeu de test représentatif ni métriques reproductibles, il est impossible de savoir si l'ajout de la modalité image améliore réellement la pertinence ou si des échecs proviennent de l'OCR, du chunking ou des ambiguïtés du corpus.
- **Approches courantes :** (a) Métriques classiques de recherche d'information (*Recall@k*, *MRR@k*, *nDCG@k*) sur couples `(question, document_id, page)` ; (b) Évaluation automatisée par LLM-juge (*RAGAS* : *Context Precision*, *Context Recall*, *Faithfulness*, *Answer Relevancy*) [S5].
- **Avantages et limites :** *Recall@5* et *MRR@10* sont déterministes, rapides et indépendants de tout LLM générateur (non encore intégré en Semaine 2). RAGAS [S5] devient indispensable dès que le VLM génère des réponses sourcées afin de vérifier la fidélité aux passages récupérés.
- **Décision pour MaintiDoc :** Nous évaluons le moteur sur 20 questions couvrant requêtes simples, photos, ambiguïtés, contradictions et refus d'accès (`scripts/evaluer_recherche.py`), avec calcul automatisé de **Recall@5** et **MRR@10** comparant texte seul et multimodal. L'évaluation de fidélité des réponses par LLM-juge est **reportée à la Semaine 5** après intégration de Qwen2.5-VL.

---

## 3. Tableau de synthèse des décisions

| Bonne pratique | Sources | Décision | Justification pour MaintiDoc |
|---|---|---|---|
| Découpage structurel borné (512 car., overlap 50) avec métadonnées page/élément | [S6] | **Appliquée** | Préserve la granularité des procédures et codes d'alarme tout en gardant `page` et `element_id` (`src/ingestion/chunker.py`). |
| Embeddings textuels multilingues denses (BGE-M3, 1024d) | [S3] | **Appliquée** | Couvre le français et l'anglais (`fiche_securite_batteries_gilets_en`) dans un seul espace (`src/indexation/text_embedder.py`). |
| Fusion tardive par Reciprocal Rank Fusion (`k = 60`) | [S2] | **Appliquée** | Combine classements texte, texte→image et image→image sans calibration de scores (`src/recherche/multimodal_search.py`). |
| Pré-filtrage des droits d'accès dans Qdrant avant restitution | [S1] | **Appliquée** | Filtre `groupes_acces` (`MatchAny`) lors de la recherche Qdrant et protège `/element_image` (`vector_store.py`, `api.py`). |
| Évaluation quantitative déterministe (`Recall@5`, `MRR@10`) sur 20 questions | [S5] | **Appliquée** | Mesure l'apport réel du multimodal vs texte seul dès le Livrable 2 (`scripts/evaluer_recherche.py`). |
| Recherche hybride dense + vecteurs creux (BM25 / sparse BGE-M3) | [S2], [S3] | **Reportée** | Utile pour les codes alarme exacts (`E10`, `C101`), prévue avec le reranker en **Semaine 5**. |
| Indexation visuelle multi-vecteurs type ColPali sur pages entières | [S4] | **Écartée** | Trop coûteuse en mémoire/latence pour le matériel actuel ; remplacée par CLIP + conservation des figures originales pour le VLM. |
| Évaluation de fidélité générative (RAGAS Faithfulness) | [S5] | **Reportée** | Nécessite la génération VLM (Semaine 3) ; intégration prévue lors de l'évaluation globale en **Semaine 5**. |

---

## 4. Sources vérifiées

- **[S1]** Qdrant — *Filtering Documentation (Filterable HNSW & Payload Conditions)*, documentation officielle, 2025. https://qdrant.tech/documentation/concepts/filtering/
- **[S2]** Qdrant — *Hybrid Queries & Reciprocal Rank Fusion (RRF)*, documentation officielle, 2025. https://qdrant.tech/documentation/concepts/hybrid-queries/
- **[S3]** Chen, J., Xiao, S., Zhang, P., Luo, K., Lian, D., & Liu, Z. (BAAI) — *M3-Embedding: Multi-Linguality, Multi-Functionality, Multi-Granularity Text Embeddings Through Self-Knowledge Distillation*, arXiv:2402.03216, février 2024. https://arxiv.org/abs/2402.03216
- **[S4]** Faysse, M., Sibille, H., Wu, T., Omrani, B., Viaud, G., Hudelot, C., & Colombo, P. — *ColPali: Efficient Document Retrieval with Vision Language Models*, arXiv:2407.01449, juillet 2024. https://arxiv.org/abs/2407.01449
- **[S5]** Es, S., James, J., Espinosa-Anke, L., & Schockaert, S. — *Ragas: Automated Evaluation of Retrieval Augmented Generation*, arXiv:2309.15217, septembre 2023. https://arxiv.org/abs/2309.15217
- **[S6]** NVIDIA Technical Blog — *Finding the Best Chunking Strategy for Accurate AI Responses*, rapport technique, 2024. https://developer.nvidia.com/blog/finding-the-best-chunking-strategy-for-accurate-ai-responses/
