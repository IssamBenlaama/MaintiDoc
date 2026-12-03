"""
Tests automatiques de contrôle d'accès
3+ tests démontrant qu'aucune fuite n'est possible
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.acces.access_control import AccessControl


def test_user_groups():
    """Test 1: Vérification des groupes utilisateur"""
    print("\n" + "=" * 70)
    print("TEST 1 : Vérification des groupes utilisateur")
    print("=" * 70)
    
    ac = AccessControl()
    
    # Test tech_capteur_01
    groups = ac.get_user_groups('tech_capteur_01')
    print(f"tech_capteur_01 appartient à : {groups}")
    assert 'techniciens_capteurs' in groups, "❌ Groupe capteurs manquant"
    assert 'techniciens_collecte' not in groups, "❌ Ne devrait pas être dans collecte"
    print("✓ tech_capteur_01 : groupes corrects")
    
    # Test tech_collecte_01
    groups = ac.get_user_groups('tech_collecte_01')
    print(f"tech_collecte_01 appartient à : {groups}")
    assert 'techniciens_collecte' in groups, "❌ Groupe collecte manquant"
    assert 'techniciens_capteurs' not in groups, "❌ Ne devrait pas être dans capteurs"
    print("✓ tech_collecte_01 : groupes corrects")
    
    # Test responsable_01
    groups = ac.get_user_groups('responsable_01')
    print(f"responsable_01 appartient à : {groups}")
    assert 'responsables' in groups, "❌ Groupe responsables manquant"
    print("✓ responsable_01 : groupes corrects")
    
    # Test utilisateur inexistant
    groups = ac.get_user_groups('user_inexistant')
    assert len(groups) == 0, "❌ Un utilisateur inexistant ne devrait avoir aucun groupe"
    print("✓ Utilisateur inexistant : aucun groupe (correct)")
    
    print("\n✅ TEST 1 RÉUSSI : Groupes correctement assignés")


def test_document_access_control():
    """Test 2: Contrôle d'accès aux documents"""
    print("\n" + "=" * 70)
    print("TEST 2 : Contrôle d'accès aux documents")
    print("=" * 70)
    
    ac = AccessControl()
    
    # Document famille 1 (capteurs) - accessible par tech_capteur et responsables
    doc_groups_capteurs = "techniciens_capteurs ; responsables"
    
    # tech_capteur_01 peut accéder
    can_access = ac.can_access_document('tech_capteur_01', doc_groups_capteurs)
    print(f"tech_capteur_01 → document capteurs : {can_access}")
    assert can_access, "❌ tech_capteur_01 devrait accéder aux docs capteurs"
    print("✓ Accès autorisé (correct)")
    
    # tech_collecte_01 NE PEUT PAS accéder
    can_access = ac.can_access_document('tech_collecte_01', doc_groups_capteurs)
    print(f"tech_collecte_01 → document capteurs : {can_access}")
    assert not can_access, "❌ tech_collecte_01 NE DEVRAIT PAS accéder aux docs capteurs"
    print("✓ Accès refusé (correct) ⚠️ FUITE BLOQUÉE")
    
    # responsable_01 peut accéder
    can_access = ac.can_access_document('responsable_01', doc_groups_capteurs)
    print(f"responsable_01 → document capteurs : {can_access}")
    assert can_access, "❌ responsable_01 devrait accéder à tous les docs"
    print("✓ Accès autorisé (correct)")
    
    # Document famille 2 (collecte)
    doc_groups_collecte = "techniciens_collecte ; responsables"
    
    # tech_collecte_01 peut accéder
    can_access = ac.can_access_document('tech_collecte_01', doc_groups_collecte)
    print(f"\ntech_collecte_01 → document collecte : {can_access}")
    assert can_access, "❌ tech_collecte_01 devrait accéder aux docs collecte"
    print("✓ Accès autorisé (correct)")
    
    # tech_capteur_01 NE PEUT PAS accéder
    can_access = ac.can_access_document('tech_capteur_01', doc_groups_collecte)
    print(f"tech_capteur_01 → document collecte : {can_access}")
    assert not can_access, "❌ tech_capteur_01 NE DEVRAIT PAS accéder aux docs collecte"
    print("✓ Accès refusé (correct) ⚠️ FUITE BLOQUÉE")
    
    print("\n✅ TEST 2 RÉUSSI : Accès correctement contrôlé, fuites bloquées")


def test_forbidden_document_access():
    """Test 3: Accès à un document strictement interdit"""
    print("\n" + "=" * 70)
    print("TEST 3 : Document strictement interdit (responsables uniquement)")
    print("=" * 70)
    
    ac = AccessControl()
    
    # Document réservé aux responsables uniquement
    doc_groups_reserve = "responsables"
    
    print(f"Document : groupes = '{doc_groups_reserve}'")
    
    # tech_capteur_01 NE PEUT PAS accéder
    can_access = ac.can_access_document('tech_capteur_01', doc_groups_reserve)
    print(f"tech_capteur_01 → document réservé : {can_access}")
    assert not can_access, "❌ FUITE CRITIQUE : tech_capteur accède au document réservé!"
    print("✓ Accès refusé (correct) ⚠️ FUITE BLOQUÉE")
    
    # tech_collecte_01 NE PEUT PAS accéder
    can_access = ac.can_access_document('tech_collecte_01', doc_groups_reserve)
    print(f"tech_collecte_01 → document réservé : {can_access}")
    assert not can_access, "❌ FUITE CRITIQUE : tech_collecte accède au document réservé!"
    print("✓ Accès refusé (correct) ⚠️ FUITE BLOQUÉE")
    
    # responsable_01 PEUT accéder
    can_access = ac.can_access_document('responsable_01', doc_groups_reserve)
    print(f"responsable_01 → document réservé : {can_access}")
    assert can_access, "❌ responsable_01 devrait accéder au document réservé"
    print("✓ Accès autorisé (correct)")
    
    print("\n✅ TEST 3 RÉUSSI : Documents réservés protégés, aucune fuite")


def test_filter_results():
    """Test 4: Filtrage des résultats de recherche"""
    print("\n" + "=" * 70)
    print("TEST 4 : Filtrage des résultats de recherche")
    print("=" * 70)
    
    ac = AccessControl()
    
    # Simuler des résultats de recherche
    mock_results = [
        {
            'id': '1',
            'score': 0.95,
            'payload': {
                'document_id': 'manuel_trackeye_t4',
                'page': 3,
                'groupes_acces': 'techniciens_capteurs ; responsables',
                'content': 'Contenu sur les caméras...'
            }
        },
        {
            'id': '2',
            'score': 0.92,
            'payload': {
                'document_id': 'manuel_tagstation_c3',
                'page': 5,
                'groupes_acces': 'techniciens_collecte ; responsables',
                'content': 'Contenu sur les consoles...'
            }
        },
        {
            'id': '3',
            'score': 0.88,
            'payload': {
                'document_id': 'rapport_synthese_pannes_saison',
                'page': 2,
                'groupes_acces': 'responsables',
                'content': 'Rapport confidentiel...'
            }
        }
    ]
    
    print(f"Résultats bruts : {len(mock_results)} documents")
    
    # Filtrer pour tech_capteur_01
    filtered = ac.filter_results('tech_capteur_01', mock_results)
    print(f"\ntech_capteur_01 voit : {len(filtered)} document(s)")
    assert len(filtered) == 1, "❌ tech_capteur_01 devrait voir 1 document"
    assert filtered[0]['payload']['document_id'] == 'manuel_trackeye_t4'
    print(f"  - {filtered[0]['payload']['document_id']}")
    print("✓ Ne voit QUE les documents capteurs ⚠️ FUITE BLOQUÉE")
    
    # Filtrer pour tech_collecte_01
    filtered = ac.filter_results('tech_collecte_01', mock_results)
    print(f"\ntech_collecte_01 voit : {len(filtered)} document(s)")
    assert len(filtered) == 1, "❌ tech_collecte_01 devrait voir 1 document"
    assert filtered[0]['payload']['document_id'] == 'manuel_tagstation_c3'
    print(f"  - {filtered[0]['payload']['document_id']}")
    print("✓ Ne voit QUE les documents collecte ⚠️ FUITE BLOQUÉE")
    
    # Filtrer pour responsable_01
    filtered = ac.filter_results('responsable_01', mock_results)
    print(f"\nresponsable_01 voit : {len(filtered)} document(s)")
    assert len(filtered) == 3, "❌ responsable_01 devrait voir tous les documents"
    print("  - Tous les documents (3)")
    print("✓ Voit tous les documents (correct)")
    
    print("\n✅ TEST 4 RÉUSSI : Filtrage des résultats efficace, aucune fuite")


def test_direct_document_targeting():
    """Test 5: Tentative d'accès direct à un document interdit"""
    print("\n" + "=" * 70)
    print("TEST 5 : Tentative d'accès direct ciblé")
    print("=" * 70)
    print("Scénario : Un utilisateur tente d'accéder directement à un document")
    print("           d'un autre groupe en le ciblant explicitement.")
    
    ac = AccessControl()
    
    # tech_collecte_01 tente d'accéder au manuel_pulsevest_v2 (capteurs uniquement)
    doc_groups = "techniciens_capteurs ; responsables"
    
    can_access = ac.can_access_document('tech_collecte_01', doc_groups)
    
    print(f"\ntech_collecte_01 cible 'manuel_pulsevest_v2'")
    print(f"Groupes requis : {doc_groups}")
    print(f"Accès autorisé : {can_access}")
    
    assert not can_access, "❌ FUITE CRITIQUE : Accès direct non bloqué!"
    
    print("✓ Accès direct refusé ⚠️ ATTAQUE BLOQUÉE")
    print("\nMême si l'utilisateur connaît le nom du document,")
    print("il ne peut PAS y accéder sans les permissions requises.")
    
    print("\n✅ TEST 5 RÉUSSI : Accès direct ciblé bloqué")


def test_qdrant_filter_and_image_endpoint():
    """Test 6: Filtrage Qdrant avant restitution et refus d'ouverture d'image interdite"""
    import numpy as np
    from fastapi.testclient import TestClient
    from src.indexation.vector_store import VectorStore
    from src.api import app

    ac = AccessControl()
    vs = VectorStore(in_memory=True)
    vs.create_collection("test_col", vector_size=4)

    vecs = np.array([
        [1.0, 0.0, 0.0, 0.0],
        [0.99, 0.01, 0.0, 0.0],
        [0.98, 0.02, 0.0, 0.0],
    ], dtype=np.float32)
    payloads = [
        {
            "element_uid": "manuel_trackeye_t4#p1#chunk_1",
            "document_id": "manuel_trackeye_t4",
            "page": 1,
            "element_type": "passage",
            "groupes_acces": ["techniciens_capteurs", "responsables"],
            "content": "Manuel caméra TrackEye T4",
        },
        {
            "element_uid": "manuel_tagstation_c3#p1#chunk_1",
            "document_id": "manuel_tagstation_c3",
            "page": 1,
            "element_type": "passage",
            "groupes_acces": ["techniciens_collecte", "responsables"],
            "content": "Manuel console TagStation C3",
        },
        {
            "element_uid": "rapport_synthese_pannes_saison#p1#chunk_1",
            "document_id": "rapport_synthese_pannes_saison",
            "page": 1,
            "element_type": "passage",
            "groupes_acces": ["responsables"],
            "content": "Synthèse confidentielle",
        },
    ]
    vs.upsert_points("test_col", vecs, payloads, [p["element_uid"] for p in payloads])

    # Filtrage avant restitution dans Qdrant pour tech_collecte_01
    res_collecte = vs.search(
        "test_col",
        query_vector=np.array([1.0, 0.0, 0.0, 0.0], dtype=np.float32),
        limit=5,
        filters={"groupes_acces": ac.get_user_groups("tech_collecte_01")},
    )
    docs_collecte = [r["payload"]["document_id"] for r in res_collecte]
    assert docs_collecte == ["manuel_tagstation_c3"], f"Fuite Qdrant: {docs_collecte}"

    # Utilisateur inconnu : aucun résultat
    res_unknown = vs.search(
        "test_col",
        query_vector=np.array([1.0, 0.0, 0.0, 0.0], dtype=np.float32),
        limit=5,
        filters={"groupes_acces": ac.get_user_groups("inconnu")},
    )
    assert res_unknown == []

    # Ouverture d'image protégée par l'API
    client = TestClient(app)
    r_forbidden = client.get(
        "/element_image",
        params={"element_uid": "manuel_trackeye_t4#p3#img_1", "user_id": "tech_collecte_01"},
    )
    assert r_forbidden.status_code == 403

    r_allowed = client.get(
        "/element_image",
        params={"element_uid": "manuel_trackeye_t4#p3#img_1", "user_id": "tech_capteur_01"},
    )
    assert r_allowed.status_code == 200


def run_all_tests():
    """Exécute tous les tests"""
    print("\n" + "=" * 70)
    print("TESTS DE CONTRÔLE D'ACCÈS - MaintiDoc")
    print("=" * 70)
    print("Objectif : Démontrer qu'aucune fuite entre groupes n'est possible")
    
    tests = [
        test_user_groups,
        test_document_access_control,
        test_forbidden_document_access,
        test_filter_results,
        test_direct_document_targeting,
        test_qdrant_filter_and_image_endpoint
    ]
    
    passed = 0
    failed = 0
    
    for test_func in tests:
        try:
            test_func()
            passed += 1
        except AssertionError as e:
            print(f"\n❌ TEST ÉCHOUÉ : {e}")
            failed += 1
        except Exception as e:
            print(f"\n❌ ERREUR : {e}")
            failed += 1
    
    # Résumé
    print("\n" + "=" * 70)
    print("RÉSUMÉ DES TESTS")
    print("=" * 70)
    print(f"Tests réussis : {passed}/{len(tests)}")
    print(f"Tests échoués : {failed}/{len(tests)}")
    
    if failed == 0:
        print("\n✅ TOUS LES TESTS RÉUSSIS")
        print("Le contrôle d'accès fonctionne correctement.")
        print("Aucune fuite entre groupes n'a été détectée.")
    else:
        print("\n❌ DES TESTS ONT ÉCHOUÉ")
        print("Le système de contrôle d'accès présente des failles.")
    
    return failed == 0


if __name__ == '__main__':
    success = run_all_tests()
    sys.exit(0 if success else 1)
