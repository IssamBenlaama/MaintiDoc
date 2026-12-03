"""
Benchmarking encodeurs texte-image multilingues compatibles CLIP
Usage: python scripts/benchmark_clip.py --data data/ --output results/
"""
import sys
import json
import time
import argparse
from pathlib import Path
import numpy as np
import pandas as pd
import psutil

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.indexation.image_embedder import MultilingualCLIPEmbedder


def get_labeled_image_queries():
    """10 requêtes en français associées aux document_id attendus dans les images indexées."""
    return [
        ("voyant orange clignotant sur le dock GPS", ["manuel_pulsedock_d1", "photo_dock_gps_orange"]),
        ("écran de console affichant SYNC ERROR", ["photo_console_sync_error", "manuel_tagstation_c3"]),
        ("LED rouge allumée sur le gilet GPS", ["photo_gilet_led_rouge", "manuel_pulsevest_v2"]),
        ("face avant du serveur avec voyant SVC orange", ["photo_panneau_serveur_orange", "manuel_mergeserver_m1"]),
        ("unité de traitement caméra avec voyant TEMP orange", ["photo_unite_traitement_t4_orange", "manuel_trackeye_t4"]),
        ("schéma de la chaîne d'acquisition vidéo et capteurs", ["schema_chaine_acquisition"]),
        ("schéma d'alimentation et réseau des caméras PoE", ["schema_alimentation_reseau_cameras"]),
        ("schéma du réseau VLAN du stade", ["schema_reseau_stade"]),
        ("schéma du flux de données de collecte", ["schema_flux_donnees_collecte"]),
        ("procédure de remplacement d'une caméra TrackEye", ["proc_remplacement_camera_v1", "proc_remplacement_camera_v2"]),
    ]


def benchmark_clip_models(data_dir: Path, output_dir: Path):
    """Compare deux encodeurs texte-image multilingues sur les images réelles du corpus."""
    print("=" * 70)
    print("BENCHMARKING ENCODEURS TEXTE-IMAGE (CLIP)")
    print("=" * 70)

    image_elements_path = data_dir / "image_elements.json"
    if not image_elements_path.exists():
        print(f"❌ Fichier manquant : {image_elements_path}. Exécutez ingest.py d'abord.")
        return

    with open(image_elements_path, "r", encoding="utf-8") as f:
        image_elements = json.load(f)

    valid_elements = [e for e in image_elements if Path(e["image_path"]).exists()]
    image_paths = [e["image_path"] for e in valid_elements]
    image_docs = [e["document_id"] for e in valid_elements]
    print(f"Images indexables chargées : {len(valid_elements)}")

    labeled_queries = get_labeled_image_queries()
    queries = [q for q, _ in labeled_queries]

    models = [
        {
            "name": "xlm-roberta-base-ViT-B-32",
            "pretrained": "laion5b_s13b_b90k",
            "licence": "MIT",
        },
        {
            "name": "ViT-B-16-SigLIP-i18n-256",
            "pretrained": "webli",
            "licence": "Apache 2.0",
        },
    ]

    process = psutil.Process()
    results = []

    for model_info in models:
        print(f"\n{'=' * 70}")
        print(f"Modèle : {model_info['name']} ({model_info['pretrained']})")
        print("=" * 70)

        try:
            mem_before = process.memory_info().rss / (1024 ** 2)
            t_load = time.time()
            embedder = MultilingualCLIPEmbedder(
                model_name=model_info["name"],
                pretrained=model_info["pretrained"],
            )
            load_time = time.time() - t_load

            t_img = time.time()
            img_embs = embedder.encode_images(image_paths)
            img_time = time.time() - t_img

            t_txt = time.time()
            txt_embs = embedder.encode_text(queries)
            txt_time = time.time() - t_txt

            mem_after = process.memory_info().rss / (1024 ** 2)
            mem_delta_mb = max(mem_after - mem_before, 0.0)

            import torch
            if torch.cuda.is_available():
                mem_label = f"{torch.cuda.memory_reserved() / 1024**3:.2f} Go VRAM"
            else:
                mem_label = f"+{mem_delta_mb:.0f} Mo RAM (CPU)"

            # Calcul réel du Recall@5 texte -> image
            hits_at_5 = 0
            sims = txt_embs @ img_embs.T
            for idx, (_, expected_docs) in enumerate(labeled_queries):
                top5_idx = np.argsort(-sims[idx])[:5]
                top5_docs = [image_docs[i] for i in top5_idx]
                if any(doc in top5_docs for doc in expected_docs):
                    hits_at_5 += 1

            recall_5 = hits_at_5 / len(labeled_queries)
            total_proc_time = img_time + txt_time

            res = {
                "model": model_info["name"],
                "pretrained": model_info["pretrained"],
                "dimension": int(embedder.get_dimension()),
                "load_time_s": round(load_time, 2),
                "image_encoding_time_s": round(img_time, 2),
                "text_encoding_time_s": round(txt_time, 2),
                "total_encoding_time_s": round(total_proc_time, 2),
                "hits_at_5": hits_at_5,
                "total_queries": len(labeled_queries),
                "recall_at_5": round(recall_5, 4),
                "memory": mem_label,
                "licence": model_info["licence"],
            }
            results.append(res)
            print(f"  ✓ Dimension : {res['dimension']}")
            print(f"  ✓ Recall@5  : {hits_at_5}/{len(labeled_queries)} ({recall_5:.1%})")
            print(f"  ✓ Temps     : {total_proc_time:.2f}s (images={img_time:.2f}s, texte={txt_time:.2f}s)")
            print(f"  ✓ Mémoire   : {mem_label}")

            del embedder
            if torch.cuda.is_available():
                torch.cuda.empty_cache()

        except Exception as e:
            print(f"  ❌ Erreur pour {model_info['name']} : {e}")

    if not results:
        print("⚠ Aucun modèle CLIP benchmarké.")
        return

    output_dir.mkdir(parents=True, exist_ok=True)
    with open(output_dir / "benchmark_clip.json", "w", encoding="utf-8") as f:
        json.dump(results, f, ensure_ascii=False, indent=2)

    best = max(results, key=lambda r: (r["recall_at_5"], -r["total_encoding_time_s"]))

    csv_rows = []
    for r in results:
        csv_rows.append({
            "Composant": "Encodeur texte-image",
            "Option": f"{r['model']} ({r['dimension']}d)",
            "Qualité": f"{r['hits_at_5']}/{r['total_queries']} figures retrouvées (Recall@5={r['recall_at_5']:.0%})",
            "Temps": f"{r['total_encoding_time_s']:.2f}s ({len(valid_elements)} img + {r['total_queries']} req)",
            "Mémoire": r["memory"],
            "Licence": r["licence"],
            "Décision": "Retenu" if r["model"] == best["model"] else "Écarté",
        })

    df_new = pd.DataFrame(csv_rows)
    csv_path = output_dir / "benchmark_outils.csv"
    if csv_path.exists():
        try:
            existing = pd.read_csv(csv_path)
            if "Composant" in existing.columns:
                existing = existing[existing["Composant"] != "Encodeur texte-image"]
                df_new = pd.concat([existing, df_new], ignore_index=True)
        except Exception:
            pass

    df_new.to_csv(csv_path, index=False, encoding="utf-8-sig")
    print(f"\n✓ Benchmark CLIP sauvegardé dans {csv_path}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Benchmarking CLIP")
    parser.add_argument("--data", type=str, default="data", help="Dossier data")
    parser.add_argument("--output", type=str, default="results", help="Dossier résultats")
    args = parser.parse_args()
    benchmark_clip_models(Path(args.data), Path(args.output))
