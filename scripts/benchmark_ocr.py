"""
Benchmarking OCR : RapidOCR (ONNX Runtime) vs EasyOCR (Deep Learning)
Usage: python scripts/benchmark_ocr.py --corpus Corpus/ --output results/
"""
import sys
import json
import time
import argparse
from pathlib import Path
import pandas as pd
import psutil

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.ingestion.pdf_extractor import PDFExtractor
from src.ingestion.ocr_processor import OCRProcessor


def find_scanned_documents(corpus_dir: Path) -> list:
    """Trouve les documents scannés dans l'inventaire."""
    inventory_path = corpus_dir / "inventaire.csv"
    if not inventory_path.exists():
        print(f"Inventaire non trouvé : {inventory_path}")
        return []
    df = pd.read_csv(inventory_path)
    scanned = df[df["format"] == "pdf_scanne"]
    return scanned["document_id"].tolist()


def benchmark_ocr_engines(corpus_dir: Path, output_dir: Path):
    """Compare RapidOCR et EasyOCR sur les documents scannés du corpus."""
    print("=" * 70)
    print("BENCHMARKING OCR - RapidOCR vs EasyOCR")
    print("=" * 70)

    scanned_docs = find_scanned_documents(corpus_dir)
    if not scanned_docs:
        print("⚠ Aucun document scanné trouvé dans l'inventaire")
        return

    print(f"\nDocuments scannés trouvés : {len(scanned_docs)}")
    for doc_id in scanned_docs:
        print(f"  - {doc_id}")

    extractor = PDFExtractor()
    process = psutil.Process()
    engines = [
        {"name": "rapidocr", "label": "RapidOCR (ONNX)", "licence": "Apache 2.0"},
        {"name": "easyocr", "label": "EasyOCR (PyTorch)", "licence": "Apache 2.0"},
    ]

    results = []
    agg = {e["name"]: {"time": 0.0, "chars": 0, "words": 0, "pages": 0, "mem_mb": 0.0} for e in engines}

    for engine_info in engines:
        ename = engine_info["name"]
        print(f"\n{'=' * 70}")
        print(f"Moteur : {engine_info['label']}")
        print("=" * 70)

        mem_before = process.memory_info().rss / (1024 ** 2)
        ocr = OCRProcessor(engine=ename, lang="fra")
        mem_after_load = process.memory_info().rss / (1024 ** 2)
        peak_rss = mem_after_load

        for doc_id in scanned_docs:
            pdf_path = None
            for famille_dir in ["famille_1", "famille_2"]:
                potential_path = corpus_dir / "documents" / famille_dir / f"{doc_id}.pdf"
                if potential_path.exists():
                    pdf_path = potential_path
                    break
            if not pdf_path:
                continue

            has_text = extractor.has_text_layer(pdf_path)
            t0 = time.time()
            ocr_res = ocr.process_pdf(pdf_path)
            elapsed = time.time() - t0
            peak_rss = max(peak_rss, process.memory_info().rss / (1024 ** 2))

            chars = sum(r["char_count"] for r in ocr_res)
            words = sum(len(r["text"].split()) for r in ocr_res)
            pages = len(ocr_res)
            sample_preview = " ".join(r["text"] for r in ocr_res)[:160].replace("\n", " ")

            agg[ename]["time"] += elapsed
            agg[ename]["chars"] += chars
            agg[ename]["words"] += words
            agg[ename]["pages"] += pages

            results.append({
                "document_id": doc_id,
                "engine": engine_info["label"],
                "has_text_layer": has_text,
                "pages": pages,
                "temps_secondes": round(elapsed, 2),
                "caracteres_extraits": chars,
                "mots_extraits": words,
                "preview": sample_preview,
            })
            print(f"  {doc_id}: {chars} chars / {words} mots en {elapsed:.2f}s ({pages} p.)")

        agg[ename]["mem_mb"] = round(max(peak_rss - mem_before, 0.0), 1)

    output_dir.mkdir(parents=True, exist_ok=True)
    with open(output_dir / "benchmark_ocr.json", "w", encoding="utf-8") as f:
        json.dump({"details": results, "summary": agg}, f, ensure_ascii=False, indent=2)

    # Choisir le meilleur compromis vitesse/qualité
    fastest = min(engines, key=lambda e: agg[e["name"]]["time"])["name"]

    csv_rows = []
    for e in engines:
        s = agg[e["name"]]
        csv_rows.append({
            "Composant": "OCR",
            "Option": e["label"],
            "Qualité": f"{s['chars']} caractères / {s['words']} mots sur {s['pages']} pages",
            "Temps": f"{s['time']:.2f}s ({s['pages']} pages)",
            "Mémoire": f"+{s['mem_mb']:.0f} Mo RAM",
            "Licence": e["licence"],
            "Décision": "Retenu" if e["name"] == fastest else "Écarté",
        })

    df_new = pd.DataFrame(csv_rows)
    csv_path = output_dir / "benchmark_outils.csv"
    if csv_path.exists():
        try:
            existing = pd.read_csv(csv_path)
            if "Composant" in existing.columns:
                existing = existing[existing["Composant"] != "OCR"]
                df_new = pd.concat([existing, df_new], ignore_index=True)
        except Exception:
            pass

    df_new.to_csv(csv_path, index=False, encoding="utf-8-sig")
    print(f"\n✓ Benchmark OCR sauvegardé dans {csv_path}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Benchmarking OCR")
    parser.add_argument("--corpus", type=str, default="Corpus", help="Dossier corpus")
    parser.add_argument("--output", type=str, default="results", help="Dossier de sortie")
    args = parser.parse_args()
    benchmark_ocr_engines(Path(args.corpus), Path(args.output))
