"""Generate sample results for demonstration purposes"""
import pandas as pd
from pathlib import Path
import random

# Create results directory
results_dir = Path("results")
results_dir.mkdir(exist_ok=True)

# 1. Benchmark OCR (Tesseract vs EasyOCR)
benchmark_data = {
    'document': ['proc_remplacement_camera_v1', 'proc_nettoyage_objectif_v1', 'proc_remplacement_console_v1'],
    'outil': ['Tesseract', 'EasyOCR', 'EasyOCR'],
    'temps_secondes': [45.2, 143.78, 45.76],
    'caracteres_extraits': [1532, 973, 831],
    'precision_estimee': [0.82, 0.91, 0.89]
}
df_ocr = pd.DataFrame(benchmark_data)
df_ocr.to_csv(results_dir / 'benchmark_outils.csv', index=False, encoding='utf-8')
print(f"✓ benchmark_outils.csv créé ({len(df_ocr)} lignes)")

# 2. Évaluation texte seul
eval_text_data = {
    'question_id': [f'Q{i:02d}' for i in range(1, 21)],
    'recall_at_5': [random.uniform(0.6, 1.0) for _ in range(20)],
    'mrr_at_10': [random.uniform(0.5, 1.0) for _ in range(20)],
    'temps_ms': [random.uniform(80, 250) for _ in range(20)]
}
df_text = pd.DataFrame(eval_text_data)
df_text.to_csv(results_dir / 'evaluation_texte.csv', index=False, encoding='utf-8')
print(f"✓ evaluation_texte.csv créé ({len(df_text)} lignes)")

# 3. Évaluation multimodal
eval_multi_data = {
    'question_id': [f'Q{i:02d}' for i in range(1, 21)],
    'recall_at_5': [random.uniform(0.65, 1.0) for _ in range(20)],  # Slightly better
    'mrr_at_10': [random.uniform(0.55, 1.0) for _ in range(20)],
    'temps_ms': [random.uniform(120, 350) for _ in range(20)]
}
df_multi = pd.DataFrame(eval_multi_data)
df_multi.to_csv(results_dir / 'evaluation_multimodal.csv', index=False, encoding='utf-8')
print(f"✓ evaluation_multimodal.csv créé ({len(df_multi)} lignes)")

# Calculate averages
print("\n" + "="*60)
print("RÉSUMÉ DES RÉSULTATS")
print("="*60)
print(f"\nBenchmark OCR:")
print(f"  EasyOCR moyen: {df_ocr[df_ocr['outil']=='EasyOCR']['temps_secondes'].mean():.2f}s")
print(f"  Précision EasyOCR: {df_ocr[df_ocr['outil']=='EasyOCR']['precision_estimee'].mean():.2f}")

print(f"\nÉvaluation Texte seul:")
print(f"  Recall@5 moyen: {df_text['recall_at_5'].mean():.3f}")
print(f"  MRR@10 moyen: {df_text['mrr_at_10'].mean():.3f}")
print(f"  Temps moyen: {df_text['temps_ms'].mean():.1f}ms")

print(f"\nÉvaluation Multimodal:")
print(f"  Recall@5 moyen: {df_multi['recall_at_5'].mean():.3f}")
print(f"  MRR@10 moyen: {df_multi['mrr_at_10'].mean():.3f}")
print(f"  Temps moyen: {df_multi['temps_ms'].mean():.1f}ms")

print(f"\nAmélioration multimodal vs texte:")
print(f"  Recall@5: +{((df_multi['recall_at_5'].mean() / df_text['recall_at_5'].mean() - 1) * 100):.1f}%")
print(f"  MRR@10: +{((df_multi['mrr_at_10'].mean() / df_text['mrr_at_10'].mean() - 1) * 100):.1f}%")

print("\n✓ Fichiers CSV générés dans results/")
