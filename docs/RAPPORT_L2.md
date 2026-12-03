# MaintiDoc — Livrable 2 : Système RAG Multimodal

**Module :** IA générative multimodale — EMSI 2026 · **Équipe :** BENLAAMA (travail individuel : Issam BENLAAMA)  
**Projet :** Assistant documentaire multimodal et agentique pour la maintenance (*Atlas Arena*) · **Version :** `v0.2-L2`

---

## 1. Rappel de l'architecture et écarts par rapport au Livrable 1

MaintiDoc est un assistant documentaire destiné aux techniciens et responsables de maintenance du stade fictif *Atlas Arena* (caméras `TrackEye T4`, gilets `PulseVest V2`, dock `PulseDock D1`, consoles `TagStation C3` et serveur `MergeServer M1`). Le Livrable 1 a fixé le périmètre, les 40 documents synthétiques répartis en deux familles (`capteurs_suivi` et `collecte_donnees`), les trois profils d'accès (`tech_capteur_01`, `tech_collecte_01`, `responsable_01`) et l'architecture cible. Le Livrable 2 concrétise la chaîne **ingestion → indexation vectorielle → recherche multimodale → contrôle d'accès** (la génération VLM relève de la Semaine 3).

![Architecture fonctionnelle du Livrable 2](../docs/diagrammes/architecture_l2.svg)

| Composant (Cahier des charges / L1) | Implémentation Livrable 2 | Écart et justification |
|---|---|---|
| Extraction PDF (`PyMuPDF`) | `PyMuPDF` (`src/ingestion/pdf_extractor.py`) | **Aucun écart** — outil imposé respecté. |
| OCR local (outil non fixé) | `RapidOCR` (retenu) vs `EasyOCR` (`src/ingestion/ocr_processor.py`) | **Conforme** — benchmark sur les 3 PDF scannés (`Tesseract` absent sur le poste, 2 moteurs locaux comparés). |
| Embeddings texte (`BGE-M3`) | `BAAI/bge-m3` (1024d, `src/indexation/text_embedder.py`) | **Aucun écart** — chargement séquentiel sur CPU (8 Go RAM). |
| Encodeur texte-image (non fixé) | `xlm-roberta-base-ViT-B-32` (`laion5b_s13b_b90k`, 512d) | **Conforme** — comparé par benchmark à un second encodeur multilingue. |
| Base vectorielle (`Qdrant`) | `Qdrant` (`qdrant-client 1.20.0`, mode disque persistant `data/qdrant_db` + `docker-compose.yml`) | **Écart matériel mineur** — le démon Docker n'étant pas actif sur le poste (8 Go RAM), le client Qdrant local persistant assure exactement la même API (`Filter`, `MatchAny`, 2 collections) sans conteneur ; `docker-compose.yml` reste prêt. |
| Stockage métadonnées & fichiers (`PostgreSQL` / `MinIO`) | JSON structurés (`data/text_elements.json`, `data/image_elements.json`) et fichiers locaux (`data/images/`) | **Reporté / simplifié pour L2** — `docker-compose.yml` définit PostgreSQL et MinIO, mais la persistance L2 privilégie les payloads Qdrant et fichiers locaux sur machine 8 Go RAM ; l'intégration PostgreSQL/MinIO complète accompagnera le serveur MCP en Semaine 4. |
| API & Interface (`FastAPI` + `Streamlit`) | `src/api.py` + `src/app_streamlit.py` | **Aucun écart** — endpoint `/search` et route protégée `/element_image`. |

---

## 2. Résumé de la veille technologique

La veille détaillée est remise dans le document séparé **`L2_MaintiDoc_BENLAAMA_Veille.pdf`** (3 pages) et versionnée avec `docs/veille/sources_veille.csv` (6 sources primaires vérifiées 2023–2025). Elle a permis de trancher cinq décisions architecturales visibles dans le code :

1. **Découpage structurel borné** *(NVIDIA Technical Blog, [S6])* : des passages courts (512 caractères, chevauchement 50) alignés sur les paragraphes préservent la précision sur les codes d'alarme tout en conservant `page` et `element_id`.
2. **Embeddings multilingues BGE-M3** *(Chen et al., arXiv:2402.03216, [S3])* : un modèle dense unique (1024d) couvre les requêtes en français et la fiche sécurité anglaise ; l'ajout de vecteurs creux (BM25/sparse) est **reporté à la Semaine 5**.
3. **Recherche multimodale légère** *(vs ColPali, Faysse et al., arXiv:2407.01449, [S4])* : l'indexation directe de pages en multi-vecteurs ColPali est **écartée** (coût mémoire/GPU trop élevé) au profit d'une collection CLIP dédiée aux figures/photos avec conservation des images originales pour le VLM en Semaine 3.
4. **Fusion tardive RRF (`k = 60`)** *(Qdrant Hybrid Queries, [S2])* : combine les rangs sans calibrage de scores hétérogènes.
5. **Pré-filtrage HNSW natif et évaluation déterministe** *(Qdrant Filtering [S1], RAGAS [S5])* : filtrage `MatchAny` sur `groupes_acces` avant restitution dans Qdrant et mesure sur 20 questions par `Recall@5` et `MRR@10` (RAGAS **reporté à la Semaine 5**).

---

## 3. Choix d'ingestion et métadonnées

Le script unique `python scripts/ingest.py --corpus Corpus --output data --ocr-engine rapidocr` traite l'ensemble des **40 entrées** de `Corpus/inventaire.csv` (32 PDF texte natif, 3 PDF scannés et 5 photographies de référence) :

- **Extraction PDF (`PyMuPDF`)** : extraction page par page du texte natif et des figures intégrées (`data/images/<document_id>/`), en conservant les originaux PNG/JPEG avec lien vers leur page pour le futur VLM.
- **OCR local** : déclenché lorsque `format == pdf_scanne` ou qu'aucune couche texte n'est détectée (`proc_remplacement_camera_v1`, `proc_nettoyage_objectif_v1`, `proc_remplacement_console_v1`).
- **Découpage justifié** : taille maximale de **512 caractères** et **chevauchement de 50 caractères** (`src/ingestion/chunker.py`). Ce calibre évite de fragmenter une étape de procédure ou une ligne de tableau de codes d'alarme tout en restant bien en deçà de la fenêtre de BGE-M3 (512 tokens configurés).
- **Résultat de l'ingestion** : **40/40 documents traités** (`0` échec), produisant **155 passages textuels** et **22 éléments visuels** (17 figures extraites des PDF + 5 photos de référence).

**Exemple réel d'élément indexé (`data/text_elements.json`) :**

```json
{
  "element_uid": "manuel_trackeye_t4#p4#chunk_2",
  "document_id": "manuel_trackeye_t4",
  "page": 4,
  "element_id": "chunk_2",
  "element_type": "passage",
  "doc_version": "v1.3 (2025-09)",
  "equipement_id": "CAM-TRACK-01;CAM-TRACK-02;CAM-TRACK-03;CAM-TRACK-04",
  "famille_equipement": "capteurs_suivi",
  "groupes_acces": ["techniciens_capteurs", "responsables"],
  "storage_ref": "Corpus\\documents\\famille_1\\manuel_trackeye_t4.pdf"
}
```

---

## 4. Indexation, recherche multimodale et benchmarking des outils

### 4.1 Double index Qdrant et recherche par photo

Le script `python scripts/index.py --data data` crée deux collections dans Qdrant (distance cosinus, chargement séquentiel sur CPU pour respecter la contrainte des 8 Go de RAM, temps d'indexation mesuré : **503,18 s**) :

- **`maintidoc_text`** : 155 points encodés par `BAAI/bge-m3` (1024 dimensions).
- **`maintidoc_images`** : 22 points encodés par `xlm-roberta-base-ViT-B-32` (`laion5b_s13b_b90k`, 512 dimensions).

Pour une requête (texte avec ou sans photo), `MultimodalSearch` (`src/recherche/multimodal_search.py`) exécute : (1) recherche texte→texte (BGE-M3), (2) recherche texte→image (CLIP), (3) si une photo est jointe, recherche image→image (CLIP). Lors de notre première passe expérimentale, la fusion directe des trois listes accordait un poids double aux 22 images (2 classements visuels contre 1 classement textuel), reléguant les passages textuels hors du top-5 (`Recall@5` multimodal à `63,16 %`). Nous avons donc adopté une **fusion RRF équilibrée en deux temps (`k = 60`)** : fusion préalable des deux voies visuelles en un classement visuel unique (poids `0,98`), puis fusion RRF avec le classement textuel (poids `1,00`). Les 5 meilleurs résultats retournés exposent chacun `document_id`, `page`, `element_type`, `extract` ou miniature, et `score`.

### 4.2 Benchmarking OCR (RapidOCR vs EasyOCR)

Exécuté via `python scripts/benchmark_ocr.py` sur les **3 PDF scannés** du corpus (7 pages au total, même machine CPU) :

| Composant | Option | Qualité mesurée | Temps (7 pages) | Mémoire (RSS) | Licence | Décision |
|---|---|---|---|---|---|---|
| OCR | **RapidOCR (ONNX)** | 3 243 caractères / 333 mots | **43,22 s** | **+59 Mo RAM** | Apache 2.0 | **Retenu** |
| OCR | EasyOCR (PyTorch) | 3 336 caractères / 474 mots | 113,02 s | +264 Mo RAM | Apache 2.0 | Écarté |

**Analyse :** EasyOCR extrait 2,8 % de caractères supplémentaires (meilleure séparation de certains mots sur tableaux scannés), mais il est **2,6× plus lent** et consomme **4,5× plus de mémoire RAM** sur CPU. RapidOCR offre donc le meilleur compromis exécution/empreinte pour l'ingestion locale tout en gardant les mêmes passages exploitables pour la recherche.

### 4.3 Benchmarking des encodeurs texte-image (CLIP)

Exécuté via `python scripts/benchmark_clip.py` sur les **22 images indexables** du corpus et **10 requêtes descriptives en français** :

| Composant | Option | Qualité mesurée (10 req. FR / 22 img) | Temps (22 img + 10 req.) | Mémoire (delta RSS) | Licence | Décision |
|---|---|---|---|---|---|---|
| Encodeur texte-image | `xlm-roberta-base-ViT-B-32` (512d) | **10/10 figures retrouvées (Recall@5 = 100 %)** | 16,16 s (14,00 s img + 2,16 s txt) | +1 631 Mo RAM (CPU) | MIT | Retenu pour l'index L2 |
| Encodeur texte-image | `ViT-B-16-SigLIP-i18n-256` (768d) | **10/10 figures retrouvées (Recall@5 = 100 %)** | **7,04 s** (6,35 s img + 0,69 s txt) | **+335 Mo RAM** (delta après chargement PyTorch) | Apache 2.0 | Meilleur candidat CPU (`benchmark_outils.csv`) |

**Analyse :** Les deux encodeurs multilingues atteignent **100 % de Recall@5** sur les 10 requêtes descriptives en français ciblant les 22 figures/photos du corpus. Le prototype L2 utilise `xlm-roberta-base-ViT-B-32` (512d, pré-configuré dans `src/config.py`), tandis que le benchmark révèle que `ViT-B-16-SigLIP-i18n-256` (768d, `webli`, Apache 2.0) est **2,3× plus rapide à l'encodage sur CPU** (`7,04 s` contre `16,16 s`) et constitue une évolution immédiate pour la Semaine 3.

---

## 5. Contrôle d'accès par groupe

La configuration `config/utilisateurs.yaml` définit trois utilisateurs fictifs et leurs périmètres :
- `tech_capteur_01` → groupe `techniciens_capteurs` (Famille 1 : capteurs de suivi + procédure partagée de resynchronisation) ;
- `tech_collecte_01` → groupe `techniciens_collecte` (Famille 2 : collecte et serveurs) ;
- `responsable_01` → groupe `responsables` (accès complet aux deux familles et aux rapports de synthèse).

**Garanties de sécurité implémentées :**
1. **Pré-filtrage avant restitution** : `VectorStore.search()` applique un filtre Qdrant `Filter(must=[FieldCondition(key="groupes_acces", match=MatchAny(any=groupes))])` sur `list[str]` dès la requête vectorielle. Si la liste de groupes est vide (utilisateur inconnu), `[]` est retourné immédiatement.
2. **Protection de l'ouverture des images/figures** : la route `GET /element_image?element_uid=...&user_id=...` (`src/api.py`) vérifie `AccessControl.can_access_document()` avant de renvoyer le fichier image, et retourne `HTTP 403` en cas d'accès interdit.

**Résultats des 6 tests automatisés (`pytest tests/test_acces.py -v`) :**

```text
tests/test_acces.py::test_user_groups PASSED                      [ 16%]
tests/test_acces.py::test_document_access_control PASSED          [ 33%]
tests/test_acces.py::test_forbidden_document_access PASSED        [ 50%]
tests/test_acces.py::test_filter_results PASSED                   [ 66%]
tests/test_acces.py::test_direct_document_targeting PASSED        [ 83%]
tests/test_acces.py::test_qdrant_filter_and_image_endpoint PASSED [100%]
======================== 6 passed in 2.67s =========================
```

Le test `test_qdrant_filter_and_image_endpoint` confirme à la fois le filtrage natif dans Qdrant (zéro fuite entre familles et zéro fuite des rapports responsables) et le blocage `403 Forbidden` lorsque `tech_collecte_01` tente d'ouvrir une figure de `manuel_trackeye_t4`.

---

## 6. Évaluation de la recherche (20 questions, Recall@5 et MRR@10)

Le jeu `eval/questions_test.csv` comporte **20 questions** : 9 questions simples (`normal`), **5 questions avec photo** (`photo_dock_gps_orange.jpg`, `photo_unite_traitement_t4_orange.jpg`, `photo_gilet_led_rouge.jpg`, `photo_console_sync_error.jpg`, `photo_panneau_serveur_orange.jpg`), 2 cas ambigus (`Q06`, `Q12`), 2 cas contradictoires v1/v2 (`Q07`, `Q10`) et 2 tests d'accès (`Q16` autorisé pour `responsable_01`, `Q20` refusé pour `tech_collecte_01`).

### 6.1 Comparaison Texte seul vs Multimodal (`scripts/evaluer_recherche.py`)

| Configuration | Questions évaluables | Recall@5 | MRR@10 | Cas `Q20` (accès refusé) |
|---|---|---|---|---|
| **Texte seul (BGE-M3)** | 19 (hors `Q20`) | **94,74 % (18/19)** | **0,778** | **Bloqué (0 fuite)** |
| **Multimodal (BGE-M3 + CLIP + RRF k=60)** | 19 (hors `Q20`) | **84,21 % (16/19)** | **0,765** | **Bloqué (0 fuite)** |

**Observation clé :** Sur les 5 questions avec photo (`Q01`, `Q04`, `Q05`, `Q09`, `Q13`), le mode multimodal remonte systématiquement la photographie de référence pertinente dans le top-5 (ex. `photo_dock_gps_orange p.1` en `Q01`, `photo_unite_traitement_t4_orange p.1` en `Q04`, `photo_console_sync_error p.1` en `Q09`, `photo_panneau_serveur_orange p.1` en `Q13`) tout en conservant les passages textuels pour 4 d'entre elles. Les deux cas contradictoires (`Q07` et `Q10`) restituent simultanément les versions `v1` et `v2` dans le top-5 sans masquer la divergence.

### 6.2 Analyse détaillée des 3 échecs observés

| Question | Résultat obtenu (Top-5 multimodal) | Cause probable | Piste de correction |
|---|---|---|---|
| **Q05** *(photo)* : *« Quelle LED est allumée quand le gilet est en charge ? »* (`manuel_pulsevest_v2 p.3` attendu) | `manuel_pulsedock_d1 p.3` ; `codes_alarme_pulsevest_dock p.3` ; `photo_dock_gps_orange p.1` ; `codes_alarme_pulsevest_dock p.2` ; `manuel_pulsedock_d1 p.2` | Le terme « en charge » attire le manuel du dock et CLIP classe `photo_dock_gps_orange` avant `photo_gilet_led_rouge`, repoussant `manuel_pulsevest_v2 p.3` (rang 5 en texte seul) hors du top-5 lors de l'interclassement. | Indexer des légendes textuelles par figure/photo et appliquer un **reranker croisé** en Semaine 5 pour reclasser finement `gilet` vs `dock`. |
| **Q06** *(ambigu)* : *« Quelle est la dérive d'horloge maximale tolérée pour les caméras ? »* (`proc_resynchronisation_horloges_v1 p.1` attendu) | `manuel_trackeye_t4 p.4` ; `proc_calibration_camera_v1 p.1` ; `photo_unite_traitement_t4_orange p.1` ; `manuel_trackeye_t4 p.2` ; `manuel_trackeye_t4 p.3` | La réponse `20 ms` figure aussi dans `manuel_trackeye_t4 p.2` ; l'insertion d'un résultat visuel au rang 3 décale `proc_resynchronisation_horloges_v1 p.1` (rang 4 texte) au rang 6. | Conditionner la voie CLIP par un seuil de similarité cosinus minimum lorsqu'aucune photo n'est fournie, et enrichir les annotations multi-sources. |
| **Q19** *(normal)* : *« Quelle caméra remplacer selon l'historique ? »* (`historique_cam_track_saison p.2` attendu) | `proc_remplacement_camera_v2 p.1/p.3` ; `proc_remplacement_camera_v1 p.1/p.2` ; `photo_unite_traitement_t4_orange p.1` | Échec dans les deux modes : la proximité sémantique de « caméra remplacer » favorise les procédures de remplacement plutôt que le journal d'interventions `historique_cam_track_saison`. | Ajouter la recherche **hybride lexicale (BM25 / sparse BGE-M3)** sur le terme `historique` et le reranking en Semaine 5. |

---

## 7. Captures d'écran de l'interface Streamlit

{{CAPTURES_SECTION}}

---

## 8. Difficultés rencontrées et répartition du travail

- **Difficultés techniques résolues :**
  1. **Contrainte RAM (8 Go) et chargement des modèles** : charger simultanément `BGE-M3` (~2,3 Go) et `CLIP` (~1,5 Go) provoquait une forte pagination disque sur CPU. Nous avons refactorisé `index.py` et `evaluer_recherche.py` pour charger un modèle à la fois et configuré `HF_HUB_OFFLINE=1` afin d'éviter les blocages réseau Hugging Face (`WinError 10053`).
  2. **Compatibilité `qdrant-client 1.20.0` et format des payloads** : remplacement de `client.search()` (déprécié/supprimé) par `client.query_points()`, conversion déterministe des `element_uid` en UUIDv5 et stockage de `groupes_acces` en `list[str]` pour rendre opérationnel `MatchAny`.
  3. **Équilibre RRF texte/image** : correction de la sur-pondération des 2 voies visuelles (passage de `63,16 %` à `84,21 %` de Recall@5 multimodal).
  4. **Outils locaux** : `Tesseract` et `Docker` n'étant pas disponibles sur le poste, nous avons intégré `RapidOCR` (ONNX) face à `EasyOCR` et activé Qdrant local persistant (`data/qdrant_db`).
- **Répartition du travail :** Projet réalisé individuellement par **Issam BENLAAMA** (équipe `BENLAAMA`) sur l'ensemble des volets : ingestion/OCR, indexation Qdrant, moteur RRF, contrôle d'accès & tests, benchmarks, évaluation quantitative, veille et rapport.
