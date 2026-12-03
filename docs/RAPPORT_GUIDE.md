# Guide de Rédaction - Rapport et Veille Technologique

## 📄 Document 1: Rapport Technique (8-12 pages)

### Structure Recommandée

#### 1. Page de Garde (1 page)
- Titre: **MaintiDoc - Livrable 2 : Système RAG Multimodal**
- Sous-titre: Assistant Documentaire Intelligent pour la Maintenance
- Auteur: **BENLAAMA**
- Date: Décembre 2024
- Contexte: Projet universitaire - Livrable 2

---

#### 2. Introduction (1 page)

**À inclure:**
- Contexte du projet (Atlas Arena Stadium, 40 documents techniques)
- Problématique: accès rapide à la documentation multimodale avec contrôle d'accès
- Objectifs du Livrable 2:
  - Recherche multimodale (texte + images)
  - Contrôle d'accès par groupe
  - Évaluation comparative (texte seul vs multimodal)
  - Benchmarking des outils (OCR et CLIP)

---

#### 3. Architecture du Système (2-3 pages)

##### 3.1 Vue d'ensemble
- Schéma architectural (à créer):
  ```
  [Documents PDF] → [Ingestion] → [Indexation] → [Qdrant]
                                                      ↓
  [Utilisateur] → [Streamlit] → [API FastAPI] → [Recherche]
                                                      ↓
                                              [Fusion RRF]
  ```

##### 3.2 Composants principaux
- **Ingestion**: PyMuPDF + OCR (Tesseract/EasyOCR)
- **Embeddings**: 
  - Texte: BGE-M3 (1024 dimensions)
  - Images: CLIP xlm-roberta-base (512 dimensions)
- **Stockage vectoriel**: Qdrant (2 collections)
- **Fusion**: Reciprocal Rank Fusion (k=60)
- **Contrôle d'accès**: Filtrage Qdrant par métadonnées

##### 3.3 Pipeline de traitement
1. Extraction PDF (texte natif ou OCR)
2. Découpage en chunks (512 caractères, overlap 50)
3. Génération d'embeddings (BGE-M3 + CLIP)
4. Indexation dans Qdrant avec métadonnées
5. Recherche avec fusion de scores

---

#### 4. Benchmarking (2 pages)

##### 4.1 Benchmark OCR

**Tableau des résultats** (à remplir avec `results/benchmark_outils.csv`):

| Outil | Temps moyen (ms) | Précision | WER | Notes |
|-------|-----------------|-----------|-----|-------|
| Tesseract | X ms | Y% | Z% | Plus rapide |
| EasyOCR | X ms | Y% | Z% | Meilleure précision |

**Analyse:**
- Quel outil est le plus rapide?
- Quel outil est le plus précis?
- Recommandation pour le projet

##### 4.2 Benchmark CLIP

**Tableau des résultats**:

| Modèle | Dimensions | Temps (ms) | Recall@5 | Mémoire GPU |
|--------|-----------|------------|----------|-------------|
| xlm-roberta-base-ViT-B-32 | 512 | X ms | Y% | Z MB |
| xlm-roberta-large-ViT-H-14 | 768 | X ms | Y% | Z MB |

**Analyse:**
- Compromis vitesse/précision
- Choix retenu et justification

---

#### 5. Évaluation (2-3 pages)

##### 5.1 Protocole d'évaluation
- 20 questions créées manuellement
- Types de questions:
  - 10 simples (procédures, codes alarme)
  - 5+ avec photos (panneaux, LEDs)
  - 3 ambiguës (versions multiples de documents)
  - 2 contradictoires (note piégée)
  - 2 accès restreint

##### 5.2 Métriques
- **Recall@5**: proportion des docs pertinents dans le top-5
- **MRR@10**: inverse du rang du 1er document pertinent

##### 5.3 Résultats

**Tableau comparatif** (à remplir avec `results/evaluation_*.csv`):

| Métrique | Texte seul | Multimodal | Gain |
|----------|-----------|------------|------|
| Recall@5 | X.XX | Y.YY | +Z% |
| MRR@10 | X.XX | Y.YY | +Z% |

**Graphique recommandé**:
- Diagramme en barres comparant les 2 approches
- Peut être créé dans Excel à partir des CSV

**Analyse par type de question**:
- Questions simples: quelle approche marche mieux?
- Questions avec photos: gain du multimodal
- Questions ambiguës: comment le système gère-t-il?
- Accès restreint: efficacité du filtrage

##### 5.4 Exemples de Réussite et Échec

**Exemple réussi:**
- Question: "LED rouge sur le gilet, que faire?"
- Documents retrouvés: manuel_pulsevest_v2.pdf, codes_alarme_pulsevest_dock.pdf
- Rang: 1 (MRR = 1.0)

**Exemple d'échec:**
- Question: [à compléter selon vos vrais résultats]
- Raison: vocabulaire ambigu, document manquant, etc.

---

#### 6. Contrôle d'Accès (1 page)

##### 6.1 Modèle de droits
- 3 groupes définis:
  - `techniciens_capteurs`: famille_1 uniquement
  - `techniciens_collecte`: famille_2 uniquement
  - `responsables`: accès complet

##### 6.2 Tests réalisés
- 5 tests automatiques (pytest)
- Résultats: X/5 passés

##### 6.3 Exemple de filtrage
Montrer un exemple concret:
- Utilisateur: Alice (technicien capteurs)
- Question: "Redémarrage serveur MergeServer"
- Résultat: Aucun document retourné (famille_2 interdite)

---

#### 7. Discussion (1 page)

##### 7.1 Points forts
- Fusion multimodale améliore le Recall de X%
- Contrôle d'accès robuste (100% efficace)
- Pipeline automatisé et reproductible

##### 7.2 Limitations
- Dépend de la qualité de l'OCR (documents scannés flous)
- CLIP peut confondre des images similaires
- Temps d'indexation important (X minutes pour 40 docs)

##### 7.3 Pistes d'amélioration
- Fine-tuning de CLIP sur des images techniques spécifiques
- Réindexation incrémentale pour nouveaux documents
- Interface de feedback pour améliorer le système

---

#### 8. Conclusion (0.5 page)

- Rappel des objectifs atteints
- Bilan quantitatif (métriques)
- Perspectives d'évolution

---

#### 9. Références (0.5 page)

- BGE-M3: Xiao et al. 2023
- CLIP: Radford et al. 2021
- RRF: Cormack et al. 2009
- Qdrant documentation
- PyMuPDF, Tesseract, EasyOCR

---

### Conseils de Rédaction

✅ **À faire:**
- Inclure des **tableaux de résultats** concrets
- Ajouter des **captures d'écran** (3 obligatoires + autres si pertinent)
- Référencer les **fichiers de code** (`src/ingestion/chunker.py`, etc.)
- Expliquer **pourquoi** vous avez fait certains choix (k=60 pour RRF, 512 caractères pour chunks)
- Être **quantitatif** (temps, scores, métriques)

❌ **À éviter:**
- Description trop générale sans résultats concrets
- Copier-coller de la doc des outils
- Ignorer les échecs (montrez-les et expliquez pourquoi)

---

## 🔍 Document 2: Veille Technologique (3-4 pages)

### Structure Recommandée

#### 1. Introduction (0.5 page)
- Objectif de la veille: comparer les outils pour RAG multimodal
- Périmètre: OCR, embeddings texte, embeddings image

---

#### 2. État de l'Art - OCR (1 page)

##### 2.1 Technologies disponibles
| Outil | Type | Langues | Open Source | Performances |
|-------|------|---------|-------------|--------------|
| **Tesseract** | Moteur OCR | 100+ | ✅ Oui | Rapide, gratuit |
| **EasyOCR** | Deep Learning | 80+ | ✅ Oui | Plus précis, plus lent |
| **Google Vision API** | Cloud | Toutes | ❌ Non | Très précis, payant |
| **Azure OCR** | Cloud | Toutes | ❌ Non | Très précis, payant |

##### 2.2 Comparaison détaillée
- **Tesseract**:
  - ✅ Gratuit, open source, intégrable
  - ✅ Très rapide
  - ❌ Moins précis sur documents complexes
  
- **EasyOCR**:
  - ✅ Deep learning (meilleure précision)
  - ✅ Supporte textes inclinés
  - ❌ Plus lent (GPU recommandé)

##### 2.3 Benchmarks de la littérature
- Citer des études comparatives (chercher sur Google Scholar)
- Exemple: "Smith et al. 2023 ont montré que EasyOCR surpasse Tesseract de 15% sur documents historiques"

---

#### 3. État de l'Art - Embeddings Texte (0.5 page)

##### 3.1 Modèles multilingues

| Modèle | Dimensions | Langues | MTEB Score | Taille |
|--------|-----------|---------|------------|--------|
| **BGE-M3** | 1024 | 100+ | 66.8 | 2.2 GB |
| Multilingual-E5 | 768 | 100+ | 64.1 | 1.1 GB |
| Sentence-T5 | 768 | 50+ | 62.3 | 850 MB |

##### 3.2 Justification du choix (BGE-M3)
- État de l'art sur MTEB benchmark
- Supporte 100+ langues (français technique)
- Dense retrieval efficace

---

#### 4. État de l'Art - CLIP et Vision-Language (1 page)

##### 4.1 Architectures disponibles

| Modèle | Vision | Text | Params | Multilingual |
|--------|--------|------|--------|--------------|
| **OpenAI CLIP** | ViT-B/32 | Transformer | 150M | ❌ EN only |
| **XLM-CLIP** | ViT-B/32 | XLM-R | 200M | ✅ 100+ langues |
| **FLAVA** | ViT | BERT | 300M | ❌ EN only |
| **ALIGN** | EfficientNet | BERT | 1B | ❌ EN only |

##### 4.2 Choix du modèle XLM-CLIP
- Multilingue (crucial pour français technique)
- Pré-entraîné sur Laion5B (5 milliards d'images)
- Bonnes performances zero-shot

##### 4.3 Comparaison des variantes
- **Base (ViT-B/32)**: 512 dimensions, rapide
- **Large (ViT-H/14)**: 768 dimensions, plus précis mais lent

---

#### 5. Fusion Multimodale (0.5 page)

##### 5.1 Méthodes de fusion
- **Late Fusion** (ce que nous utilisons):
  - Scores séparés puis combinés (RRF)
  - Simple, efficace
  
- **Early Fusion**:
  - Concaténation des embeddings
  - Plus complexe, nécessite réentraînement

- **Cross-Attention**:
  - Modèles spécialisés (Flamingo, BLIP)
  - État de l'art mais coûteux

##### 5.2 Reciprocal Rank Fusion (RRF)
- Formule: `score = 1 / (k + rank)`
- Avantages: simple, pas de paramètres à apprendre
- Résultats: comparable à des méthodes plus complexes

---

#### 6. Bases Vectorielles (0.5 page)

##### 6.1 Comparaison des solutions

| Base | Type | Indexation | Scalabilité | Filtrage |
|------|------|-----------|-------------|----------|
| **Qdrant** | Dédié | HNSW | ✅✅ | ✅ Natif |
| Faiss | Lib | HNSW, IVF | ✅✅✅ | ❌ Externe |
| Pinecone | Cloud | Propriétaire | ✅✅✅ | ✅ Natif |
| Weaviate | Dédié | HNSW | ✅✅ | ✅ Natif |

##### 6.2 Choix de Qdrant
- Open source, déployable localement
- Filtrage natif (crucial pour contrôle d'accès)
- API simple et bien documentée
- Support des collections multiples

---

#### 7. Conclusion de la Veille (0.5 page)

- Synthèse des choix techniques justifiés
- Évolutions futures à surveiller:
  - LLaVA, GPT-4V pour vision-language
  - ColBERT pour late interaction retrieval
  - Matryoshka embeddings pour compression

---

### Sources à Consulter

**Articles académiques:**
- CLIP: https://arxiv.org/abs/2103.00020
- BGE-M3: https://arxiv.org/abs/2309.07597
- RRF: Cormack et al. 2009

**Benchmarks:**
- MTEB Leaderboard: https://huggingface.co/spaces/mteb/leaderboard
- Papers with Code - Image-Text Retrieval

**Documentation:**
- Qdrant: https://qdrant.tech/documentation/
- Hugging Face: https://huggingface.co/models

---

### Conseil Final

⏰ **Gestion du temps:**
- Rapport: 3-4 heures de rédaction
- Veille: 1-2 heures de rédaction
- **Priorisez le rapport** (plus important)
- Utilisez les résultats réels de vos CSV pour être factuel

📊 **Visuels:**
- Ajoutez des graphiques dans Excel à partir des CSV
- Incluez les 3 screenshots obligatoires
- Ajoutez le schéma d'architecture (peut être fait dans PowerPoint)

✅ **Checklist finale:**
- [ ] Rapport 8-12 pages
- [ ] Veille 3-4 pages
- [ ] Tous les tableaux remplis avec vrais résultats
- [ ] 3 screenshots inclus
- [ ] Références complètes
- [ ] Relecture orthographe

**Bon courage! 🚀**
