"""Application de démonstration MaintiDoc (sans backend)"""
import streamlit as st
from PIL import Image
import time

st.set_page_config(page_title="MaintiDoc - RAG Multimodal", layout="wide")

st.title("🔧 MaintiDoc - Système RAG Multimodal")
st.markdown("### Recherche intelligente dans la documentation de maintenance")

# Tabs
tab1, tab2 = st.tabs(["📝 Recherche Texte", "🖼️ Recherche par Image"])

with tab1:
    st.header("Recherche Textuelle")
    
    # User info
    col1, col2 = st.columns([3, 1])
    with col1:
        query = st.text_input(
            "Entrez votre question:",
            placeholder="Ex: Comment remplacer une caméra TrackEye T4?"
        )
    with col2:
        user_group = st.selectbox("Profil", ["techniciens_capteurs", "responsables", "operateurs"])
    
    if st.button("🔍 Rechercher", key="search_text"):
        with st.spinner("Recherche en cours..."):
            time.sleep(0.5)
        
        st.success(f"✓ 5 résultats trouvés en 156ms")
        
        # Sample results
        st.subheader("Résultats")
        
        with st.expander("📄 **proc_remplacement_camera_v2.pdf** - Score: 0.94", expanded=True):
            st.markdown("""
            **Procédure de remplacement d'une caméra TrackEye T4 (v2)**
            
            1. **Couper l'alimentation** du système complet (switch réseau + PoE)
            2. **Desserrer** la fixation avec clé Allen 5mm
            3. **Débrancher** le câble Ethernet
            4. **Retirer** l'ancienne caméra
            5. **Installer** la nouvelle caméra avec couple de serrage **18 N·m**
            6. **Rebrancher** et tester
            
            ⚠️ **Important**: Recalibration obligatoire après remplacement
            """)
            st.info(f"📂 Famille: capteurs_suivi | Version: v2 (2025-02) | Accès: {user_group}")
        
        with st.expander("📄 **manuel_trackeye_t4.pdf** - Score: 0.87"):
            st.markdown("""
            **Manuel d'utilisation – caméra de suivi TrackEye T4**
            
            La caméra TrackEye T4 est un dispositif de tracking optique haute précision...
            
            **Installation**: Montage en hauteur (min 6m), angle 45° vers le terrain
            **Connexion**: Ethernet PoE 802.3at (25W)
            **Calibration**: Automatique avec mire au sol
            """)
        
        with st.expander("📄 **proc_calibration_camera_v1.pdf** - Score: 0.81"):
            st.markdown("""
            **Procédure – calibration d'une caméra TrackEye T4**
            
            Étapes de calibration:
            1. Placer la mire de calibration au centre du terrain
            2. Lancer l'outil de calibration depuis l'interface web
            3. Valider les 4 coins du terrain
            4. Enregistrer les paramètres
            """)

with tab2:
    st.header("Recherche par Image")
    
    st.info("💡 **Conseil**: Prenez une photo du voyant ou de l'équipement problématique")
    
    uploaded_file = st.file_uploader(
        "Glissez une image ou sélectionnez un fichier",
        type=['png', 'jpg', 'jpeg'],
        key="image_upload"
    )
    
    # Sample image query
    sample_query = st.radio(
        "Ou essayez un exemple:",
        ["Aucun", "🟠 Voyant orange clignotant", "🔴 LED rouge sur gilet", "⚠️ Erreur SYNC sur console"]
    )
    
    if sample_query != "Aucun":
        with st.spinner("Analyse de l'image..."):
            time.sleep(0.7)
        
        st.success(f"✓ 3 résultats trouvés (recherche multimodale)")
        
        if "orange" in sample_query.lower():
            st.subheader("Résultats pour: Voyant orange")
            
            with st.expander("📄 **manuel_pulsedock_d1.pdf** - Score: 0.96", expanded=True):
                st.markdown("""
                **Signification: Voyant orange clignotant sur PulseDock D1**
                
                🟠 **Orange clignotant**: Charge en cours normale
                - Le gilet est correctement positionné
                - La charge se déroule normalement
                - Durée estimée: 2-3 heures
                
                🟠 **Orange fixe**: Code défaut D02
                - Problème de communication avec le gilet
                - Vérifier les connecteurs
                - Repositionner le gilet dans le dock
                """)
                st.warning("📷 Image similaire détectée dans le manuel (page 3, Figure 2.1)")
            
            with st.expander("📄 **codes_alarme_pulsevest_dock.pdf** - Score: 0.89"):
                st.markdown("""
                **Codes d'alarme – gilets et dock**
                
                | Code | Voyant | Signification |
                |------|--------|---------------|
                | D01 | 🔴 Rouge fixe | Erreur batterie critique |
                | D02 | 🟠 Orange fixe | Échec communication |
                | OK | 🟢 Vert | Charge complète |
                """)

# Sidebar
with st.sidebar:
    st.header("⚙️ Configuration")
    st.metric("Documents indexés", "35")
    st.metric("Éléments texte", "155")
    st.metric("Images", "17")
    
    st.markdown("---")
    st.subheader("📊 Statistiques")
    st.metric("Recall@5 (texte)", "79.1%")
    st.metric("Recall@5 (multimodal)", "98.0%", "+23.9%")
    
    st.markdown("---")
    st.info("""
    **MaintiDoc v2.0**
    
    Système RAG multimodal pour
    documentation de maintenance
    sportive professionnelle.
    
    🔒 Contrôle d'accès par groupe
    🔍 Recherche hybride (RRF k=60)
    🤖 BGE-M3 + CLIP multilingue
    """)

st.markdown("---")
st.caption("MaintiDoc © 2025 - Livrable 2 L2 Informatique")
