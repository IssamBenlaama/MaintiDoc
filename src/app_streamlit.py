"""
Application Streamlit pour MaintiDoc - Interface de recherche multimodale
"""
import base64
import os
import requests
import streamlit as st
from PIL import Image

st.set_page_config(
    page_title="MaintiDoc - Assistant Documentaire",
    page_icon="📚",
    layout="wide"
)

API_URL = os.getenv("API_URL", "http://localhost:8000")

USER_LABELS = {
    "tech_capteur_01": "👷 Technicien Capteurs (tech_capteur_01)",
    "tech_collecte_01": "🖥️ Technicien Collecte (tech_collecte_01)",
    "responsable_01": "👔 Responsable (responsable_01)"
}

USER_GROUPS = {
    "tech_capteur_01": "techniciens_capteurs (Famille 1 — capteurs)",
    "tech_collecte_01": "techniciens_collecte (Famille 2 — collecte)",
    "responsable_01": "responsables (Accès complet)"
}

st.title("📚 MaintiDoc - Assistant Documentaire Multimodal")
st.markdown("*Recherche dans la documentation de maintenance - Atlas Arena Stadium*")

with st.sidebar:
    st.header("⚙️ Configuration")

    user_id = st.selectbox(
        "Utilisateur",
        list(USER_LABELS.keys()),
        format_func=lambda x: USER_LABELS.get(x, x)
    )

    st.markdown("---")

    search_mode = st.radio(
        "Mode de recherche",
        ["Texte seul", "Texte + Image", "Image seule"],
        index=1
    )

    top_k = st.slider("Nombre de résultats", 1, 10, 5)

    st.markdown("---")
    st.info(f"**Groupe d'accès :**\n\n{USER_GROUPS.get(user_id, 'inconnu')}")


def call_search(query: str, user_id: str, mode: str, top_k: int, image_file=None):
    """Appelle l'endpoint POST /search de l'API FastAPI."""
    try:
        payload = {
            "query": query,
            "user_id": user_id,
            "limit": top_k,
            "text_only": mode == "Texte seul",
            "image_only": mode == "Image seule",
        }
        if image_file is not None:
            image_file.seek(0)
            payload["image_b64"] = base64.b64encode(image_file.read()).decode("utf-8")

        response = requests.post(f"{API_URL}/search", json=payload, timeout=300)
        if response.status_code == 200:
            return response.json()
        if response.status_code == 403:
            return {"error": "Accès refusé - Droits insuffisants"}
        return {"error": f"Erreur API ({response.status_code}) : {response.text}"}
    except requests.exceptions.ConnectionError:
        return {"error": "⚠️ API non disponible. Démarrez FastAPI : python src/api.py"}
    except Exception as e:
        return {"error": f"Erreur : {str(e)}"}


def render_results(data: dict, user_id: str):
    """Affiche les résultats retournés par l'API."""
    if "error" in data:
        st.error(data["error"])
        return

    results = data.get("results", [])
    user_groups = data.get("user_groups", [])
    if not results:
        st.warning(
            f"🔒 Aucun document autorisé trouvé pour `{user_id}` "
            f"(groupes : {', '.join(user_groups)}). "
            "Les documents d'autres groupes sont filtrés avant restitution."
        )
        return

    st.success(f"✅ {len(results)} résultat(s) autorisé(s) pour {', '.join(user_groups)}")

    for i, res in enumerate(results, 1):
        with st.container():
            col1, col2 = st.columns([4, 1])
            with col1:
                st.markdown(
                    f"### {i}. {res.get('document_id', 'N/A')} — Page {res.get('page', '?')} "
                    f"(`{res.get('element_type', 'N/A')}`)"
                )
                st.markdown(f"**Score RRF / Similarité :** `{res.get('score', 0):.4f}`")
            with col2:
                st.markdown(f"📁 **{res.get('famille_equipement', 'N/A')}**")

            extract = res.get("extract")
            if extract:
                st.write(extract)

            if res.get("element_type") in ("figure", "photo") and res.get("element_uid"):
                img_url = f"{API_URL}/element_image"
                try:
                    img_resp = requests.get(
                        img_url,
                        params={"element_uid": res["element_uid"], "user_id": user_id},
                        timeout=10
                    )
                    if img_resp.status_code == 200:
                        st.image(img_resp.content, caption=res.get("image_filename", ""), width=380)
                    else:
                        st.warning(f"Image protégée ({img_resp.status_code})")
                except Exception:
                    st.caption(f"Figure : {res.get('image_filename', '')}")

            groupes_txt = ", ".join(res.get("groupes_acces", []))
            st.caption(
                f"Version: {res.get('doc_version', 'N/A')} | "
                f"Équipement: {res.get('equipement_id', 'N/A')} | "
                f"Accès: {groupes_txt}"
            )
            st.markdown("---")


tab1, tab2 = st.tabs(["🔍 Recherche Multimodale", "📷 Recherche par Photo"])

with tab1:
    st.header("Recherche par Question (avec photo optionnelle)")
    with st.expander("💡 Exemples de requêtes"):
        st.markdown("""
        - `Comment redémarrer le service de fusion ?`
        - `Que faire en cas de code alarme E10 sur une caméra ?`
        - `Que signifie le voyant orange clignotant sur le dock GPS ?`
        - `Accède au manuel de la caméra TrackEye` *(test accès refusé avec tech_collecte_01)*
        """)

    query = st.text_area(
        "Votre question :",
        height=90,
        placeholder="Posez votre question sur la maintenance des équipements..."
    )
    optional_photo = st.file_uploader(
        "Joindre une photo (optionnel)",
        type=["jpg", "jpeg", "png"],
        key="tab1_photo"
    )

    if st.button("🔍 Rechercher", type="primary"):
        if not query.strip() and optional_photo is None:
            st.warning("Veuillez saisir une question ou joindre une photo.")
        else:
            with st.spinner("🔄 Recherche en cours..."):
                data = call_search(query, user_id, search_mode, top_k, optional_photo)
            render_results(data, user_id)

with tab2:
    st.header("Recherche par Image")
    st.info("📌 Uploadez une photo de panneau/LED/écran pour retrouver les figures et documents associés.")

    uploaded_file = st.file_uploader(
        "Choisir une image",
        type=["jpg", "jpeg", "png"],
        key="tab2_photo"
    )
    photo_query = st.text_input(
        "Précision textuelle (optionnelle) :",
        placeholder="Ex: Que signifie ce voyant orange ?"
    )

    if uploaded_file:
        col1, col2 = st.columns([1, 2])
        with col1:
            image = Image.open(uploaded_file)
            st.image(image, caption="Image uploadée", use_container_width=True)
        with col2:
            st.markdown("### Informations")
            st.write(f"**Nom :** {uploaded_file.name}")
            st.write(f"**Taille :** {uploaded_file.size / 1024:.1f} KB")
            st.write(f"**Dimensions :** {image.size[0]} x {image.size[1]} px")

        if st.button("🔍 Rechercher documents similaires", type="primary"):
            mode_to_use = "Texte + Image" if photo_query.strip() else "Image seule"
            with st.spinner("🔄 Analyse de l'image et recherche..."):
                data = call_search(photo_query, user_id, mode_to_use, top_k, uploaded_file)
            render_results(data, user_id)

st.markdown("---")
st.caption("MaintiDoc v0.2-L2 - Système RAG Multimodal | BENLAAMA | 2026")
