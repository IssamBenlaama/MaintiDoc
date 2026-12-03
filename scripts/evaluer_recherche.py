"""
Script d'évaluation de la recherche
Compare recherche texte seul vs recherche multimodale
Calcule Recall@5 et MRR@10 (bonus)
"""
import sys
import json
import time
import argparse
from pathlib import Path
from typing import List, Dict
import pandas as pd

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.config import settings
from src.indexation.text_embedder import TextEmbedder
from src.indexation.image_embedder import MultilingualCLIPEmbedder
from src.indexation.vector_store import VectorStore
from src.recherche.multimodal_search import MultimodalSearch
from src.acces.access_control import AccessControl


def load_questions(questions_file: Path) -> pd.DataFrame:
    """Charge le jeu de questions."""
    df = pd.read_csv(questions_file)
    print(f"✓ {len(df)} questions chargées")
    return df


def parse_elements_attendus(elements_str: str) -> List[Dict]:
    """Parse les éléments attendus depuis le CSV."""
    if pd.isna(elements_str) or str(elements_str).strip() == "aucun (accès refusé)":
        return []

    elements = []
    parts = str(elements_str).split(";")
    for part in parts:
        part = part.strip()
        if " p." in part:
            doc_id, page_part = part.split(" p.")
            doc_id = doc_id.strip()
            if "-" in page_part:
                start, end = page_part.split("-")
                pages = list(range(int(start), int(end) + 1))
            else:
                pages = [int(page_part)]
            for page in pages:
                elements.append({"document_id": doc_id, "page": page})
    return elements


def check_if_found(results: List[Dict], expected_elements: List[Dict], k: int = 5) -> bool:
    """Vérifie si au moins un élément attendu figure dans les k premiers résultats."""
    if not expected_elements:
        return False
    for result in results[:k]:
        payload = result.get("payload", {})
        result_doc = payload.get("document_id", "")
        result_page = payload.get("page", 0)
        for expected in expected_elements:
            if result_doc == expected["document_id"] and result_page == expected["page"]:
                return True
    return False


def calculate_mrr(results: List[Dict], expected_elements: List[Dict], k: int = 10) -> float:
    """Calcule 1/rank du premier élément attendu dans le top-k (0 si absent)."""
    if not expected_elements:
        return 0.0
    for rank, result in enumerate(results[:k], start=1):
        payload = result.get("payload", {})
        result_doc = payload.get("document_id", "")
        result_page = payload.get("page", 0)
        for expected in expected_elements:
            if result_doc == expected["document_id"] and result_page == expected["page"]:
                return 1.0 / rank
    return 0.0


def evaluate_search(
    questions_df: pd.DataFrame,
    search_engine: MultimodalSearch,
    access_control: AccessControl,
    corpus_dir: Path,
    mode: str = "text",
) -> Dict:
    """Évalue la recherche en mode 'text' ou 'multimodal'."""
    results = []
    recall_at_5_count = 0
    mrr_scores = []

    print(f"\n{'=' * 70}")
    print(f"ÉVALUATION - Mode : {mode.upper()}")
    print("=" * 70)

    for _, row in questions_df.iterrows():
        question_id = row["question_id"]
        question = row["question"]
        user_id = row["utilisateur"]
        type_question = row["type_question"]

        expected_elements = parse_elements_attendus(row["elements_attendus"])
        user_groups = access_control.get_user_groups(user_id)

        image_path = None
        if not pd.isna(row["photo"]) and mode == "multimodal":
            potential_path = corpus_dir / "images" / str(row["photo"]).strip()
            if potential_path.exists():
                image_path = potential_path

        t0 = time.time()
        if mode == "text":
            search_results = search_engine.search_text_only(
                query=question,
                groupes_acces=user_groups,
                limit=10,
            )
        else:
            search_results = search_engine.search_multimodal(
                query=question,
                image_path=image_path,
                groupes_acces=user_groups,
                limit=10,
            )
        elapsed_ms = round((time.time() - t0) * 1000, 1)

        top5_summary = [
            f"{r.get('payload', {}).get('document_id', '?')} p.{r.get('payload', {}).get('page', '?')}"
            for r in search_results[:5]
        ]

        # Cas de refus d'accès attendu (ex. Q20)
        if not expected_elements:
            leaked = [
                r.get("payload", {}).get("document_id")
                for r in search_results
                if r.get("payload", {}).get("famille_equipement") == "capteurs_suivi"
                and "techniciens_collecte" not in r.get("payload", {}).get("groupes_acces", [])
            ]
            access_ok = len(leaked) == 0
            print(f"\n{question_id} ({type_question}) : {question[:55]}...")
            print(f"  🔒 Test accès refusé : {'BLOQUÉ (0 fuite)' if access_ok else f'FUITE ({leaked})'}")
            results.append({
                "question_id": question_id,
                "evaluable": False,
                "found_at_5": access_ok,
                "mrr": None,
                "temps_ms": elapsed_ms,
                "type": type_question,
                "num_results": len(search_results),
                "top5_docs": " ; ".join(top5_summary),
                "access_leak": not access_ok,
            })
            continue

        found = check_if_found(search_results, expected_elements, k=5)
        mrr = calculate_mrr(search_results, expected_elements, k=10)

        if found:
            recall_at_5_count += 1
        mrr_scores.append(mrr)

        print(f"\n{question_id} ({type_question}) : {question[:55]}...")
        if image_path:
            print(f"  🖼️ Image : {image_path.name}")
        print(f"  {'✓ Top-5' if found else '✗ Hors Top-5'} | MRR@10={mrr:.3f} | {elapsed_ms}ms | Top3: {top5_summary[:3]}")

        results.append({
            "question_id": question_id,
            "evaluable": True,
            "found_at_5": found,
            "mrr": round(mrr, 4),
            "temps_ms": elapsed_ms,
            "type": type_question,
            "num_results": len(search_results),
            "top5_docs": " ; ".join(top5_summary),
            "access_leak": False,
        })

    evaluable_total = len(mrr_scores)
    recall_at_5 = recall_at_5_count / evaluable_total if evaluable_total > 0 else 0.0
    mean_mrr = sum(mrr_scores) / evaluable_total if evaluable_total > 0 else 0.0

    print(f"\n{'=' * 70}")
    print(f"MÉTRIQUES - {mode.upper()}")
    print("=" * 70)
    print(f"Recall@5  : {recall_at_5:.2%} ({recall_at_5_count}/{evaluable_total})")
    print(f"MRR@10    : {mean_mrr:.3f}")

    return {
        "mode": mode,
        "recall_at_5": recall_at_5,
        "mrr_at_10": mean_mrr,
        "total_questions": evaluable_total,
        "found_at_5": recall_at_5_count,
        "results": results,
    }


def analyze_failures(results: List[Dict], questions_df: pd.DataFrame, top_n: int = 3):
    """Analyse les premiers échecs observés."""
    print(f"\n{'=' * 70}")
    print(f"ANALYSE DES {top_n} PREMIERS ÉCHECS")
    print("=" * 70)

    failures = [r for r in results if r["evaluable"] and not r["found_at_5"]]
    if not failures:
        print("Aucun échec hors top-5 observé.")
        return

    for i, failure in enumerate(failures[:top_n], start=1):
        qid = failure["question_id"]
        qrow = questions_df[questions_df["question_id"] == qid].iloc[0]
        print(f"\n{i}. {qid} ({failure['type']})")
        print(f"   Question : {qrow['question']}")
        print(f"   Attendu  : {qrow['elements_attendus']}")
        print(f"   Obtenu   : {failure['top5_docs']}")


def main():
    parser = argparse.ArgumentParser(description="Évaluation de la recherche")
    parser.add_argument("--questions", type=str, default="eval/questions_test.csv")
    parser.add_argument("--corpus", type=str, default="Corpus")
    parser.add_argument("--output", type=str, default="results")
    args = parser.parse_args()

    questions_file = Path(args.questions)
    corpus_dir = Path(args.corpus)
    output_dir = Path(args.output)
    output_dir.mkdir(parents=True, exist_ok=True)
    Path("eval").mkdir(parents=True, exist_ok=True)

    print("=" * 70)
    print("ÉVALUATION DE LA RECHERCHE - MaintiDoc")
    print("=" * 70)

    questions_df = load_questions(questions_file)

    print("\n📦 Connexion à Qdrant...")
    import gc
    vector_store = VectorStore(
        host=settings.QDRANT_HOST,
        port=settings.QDRANT_PORT,
        in_memory=settings.QDRANT_IN_MEMORY,
        local_path=settings.QDRANT_LOCAL_PATH if not settings.QDRANT_IN_MEMORY else None,
    )
    access_control = AccessControl()

    # Passe 1 : Texte seul (un seul modèle en RAM à la fois)
    text_embedder = TextEmbedder(model_name=settings.TEXT_EMBEDDING_MODEL)

    class _TextOnlySearch:
        def __init__(self, te, vs):
            self.te = te
            self.vs = vs

        def search_text_only(self, query, groupes_acces, limit=10):
            if not groupes_acces:
                return []
            qvec = self.te.encode_queries(query)[0]
            return self.vs.search(
                collection_name=settings.QDRANT_COLLECTION_TEXT,
                query_vector=qvec,
                limit=limit,
                filters={"groupes_acces": groupes_acces},
            )

    text_helper = _TextOnlySearch(text_embedder, vector_store)
    cached_text_rankings = {}
    for _, row in questions_df.iterrows():
        qid = row["question_id"]
        user_groups = access_control.get_user_groups(row["utilisateur"])
        cached_text_rankings[qid] = text_helper.search_text_only(
            query=row["question"],
            groupes_acces=user_groups,
            limit=20,
        )

    eval_text = evaluate_search(questions_df, text_helper, access_control, corpus_dir, mode="text")
    del text_embedder, text_helper
    gc.collect()

    # Passe 2 : Multimodal (CLIP en RAM + classements texte déjà calculés)
    image_embedder = MultilingualCLIPEmbedder(
        model_name=settings.IMAGE_EMBEDDING_MODEL,
        pretrained=settings.IMAGE_EMBEDDING_PRETRAINED,
    )
    mm_engine = MultimodalSearch(None, image_embedder, vector_store)

    class _CachedMultimodalSearch:
        def search_multimodal(self, query, image_path, groupes_acces, limit=10):
            if not groupes_acces:
                return []
            text_res = []
            for _, row in questions_df.iterrows():
                if row["question"] == query and access_control.get_user_groups(row["utilisateur"]) == groupes_acces:
                    text_res = cached_text_rankings.get(row["question_id"], [])
                    break
            visual_rankings = []
            if query and query.strip():
                img_res = mm_engine.search_image_by_text(query, groupes_acces, limit=20)
                if img_res:
                    visual_rankings.append(img_res)
            if image_path and image_path.exists():
                sim_res = mm_engine.search_image_by_image(image_path, groupes_acces, limit=20)
                if sim_res:
                    visual_rankings.append(sim_res)
            visual_fused = mm_engine.reciprocal_rank_fusion(visual_rankings) if visual_rankings else []
            rankings, weights = [], []
            if text_res:
                rankings.append(text_res)
                weights.append(1.0)
            if visual_fused:
                rankings.append(visual_fused)
                weights.append(0.98)
            if not rankings:
                return []
            return mm_engine.reciprocal_rank_fusion(rankings, weights=weights)[:limit]

    eval_multimodal = evaluate_search(
        questions_df, _CachedMultimodalSearch(), access_control, corpus_dir, mode="multimodal"
    )
    del image_embedder, mm_engine
    gc.collect()

    recall_diff = eval_multimodal["recall_at_5"] - eval_text["recall_at_5"]
    mrr_diff = eval_multimodal["mrr_at_10"] - eval_text["mrr_at_10"]

    print(f"\n{'=' * 70}")
    print("COMPARAISON FINALE")
    print("=" * 70)
    print(f"{'Métrique':<20} {'Texte seul':<15} {'Multimodal':<15} {'Delta'}")
    print("-" * 70)
    print(f"{'Recall@5':<20} {eval_text['recall_at_5']:<15.2%} {eval_multimodal['recall_at_5']:<15.2%} {recall_diff:+.2%}")
    print(f"{'MRR@10':<20} {eval_text['mrr_at_10']:<15.3f} {eval_multimodal['mrr_at_10']:<15.3f} {mrr_diff:+.3f}")

    analyze_failures(eval_multimodal["results"], questions_df, top_n=3)

    # Sauvegarde JSON détaillée
    results_data = {
        "text_only": eval_text,
        "multimodal": eval_multimodal,
        "comparison": {
            "recall_improvement": round(recall_diff, 4),
            "mrr_improvement": round(mrr_diff, 4),
        },
    }
    with open(output_dir / "resultats_evaluation.json", "w", encoding="utf-8") as f:
        json.dump(results_data, f, ensure_ascii=False, indent=2)

    # CSV individuels (evaluation_texte.csv et evaluation_multimodal.csv)
    for mode_key, fname in [("text_only", "evaluation_texte.csv"), ("multimodal", "evaluation_multimodal.csv")]:
        rows = []
        for r in results_data[mode_key]["results"]:
            rows.append({
                "question_id": r["question_id"],
                "type": r["type"],
                "evaluable": r["evaluable"],
                "recall_at_5": (1.0 if r["found_at_5"] else 0.0) if r["evaluable"] else "",
                "mrr_at_10": r["mrr"] if r["evaluable"] else "",
                "temps_ms": r["temps_ms"],
                "top5_docs": r["top5_docs"],
            })
        pd.DataFrame(rows).to_csv(output_dir / fname, index=False, encoding="utf-8-sig")

    # CSV comparatif principal (resultats_evaluation.csv)
    comp_rows = []
    for _, row in questions_df.iterrows():
        qid = row["question_id"]
        tr = next(r for r in eval_text["results"] if r["question_id"] == qid)
        mr = next(r for r in eval_multimodal["results"] if r["question_id"] == qid)
        comp_rows.append({
            "question_id": qid,
            "type": row["type_question"],
            "question": row["question"],
            "elements_attendus": row["elements_attendus"],
            "texte_seul_top5": ("Oui" if tr["found_at_5"] else "Non") if tr["evaluable"] else ("Bloqué" if tr["found_at_5"] else "Fuite"),
            "texte_seul_mrr10": tr["mrr"] if tr["evaluable"] else "",
            "multimodal_top5": ("Oui" if mr["found_at_5"] else "Non") if mr["evaluable"] else ("Bloqué" if mr["found_at_5"] else "Fuite"),
            "multimodal_mrr10": mr["mrr"] if mr["evaluable"] else "",
            "multimodal_top5_docs": mr["top5_docs"],
        })
    df_comp = pd.DataFrame(comp_rows)
    df_comp.to_csv(output_dir / "resultats_evaluation.csv", index=False, encoding="utf-8-sig")
    df_comp.to_csv(Path("eval") / "resultats_evaluation.csv", index=False, encoding="utf-8-sig")

    print(f"\n✓ Résultats sauvegardés dans {output_dir}/ et eval/")


if __name__ == "__main__":
    main()
