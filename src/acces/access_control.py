"""Contrôle d'accès par groupe"""
from typing import List, Dict, Optional, Union
import yaml
from pathlib import Path


class AccessControl:
    """Gestion du contrôle d'accès par groupe"""
    
    def __init__(self, config_path: str = "config/utilisateurs.yaml"):
        """
        Args:
            config_path: Chemin vers le fichier de config utilisateurs
        """
        self.config_path = Path(config_path)
        self.users = {}
        self.groupes = {}
        
        self.load_config()
    
    def load_config(self):
        """Charge la configuration des utilisateurs et groupes"""
        if not self.config_path.exists():
            raise FileNotFoundError(f"Configuration non trouvée : {self.config_path}")
        
        with open(self.config_path, 'r', encoding='utf-8') as f:
            config = yaml.safe_load(f)
        
        self.users = config.get('users', {})
        self.groupes = config.get('groupes', {})
        
        print(f"✓ Configuration chargée : {len(self.users)} utilisateurs, {len(self.groupes)} groupes")
    
    def get_user_groups(self, user_id: str) -> List[str]:
        """
        Récupère les groupes d'un utilisateur
        
        Args:
            user_id: Identifiant de l'utilisateur
        
        Returns:
            Liste des groupes
        """
        if user_id not in self.users:
            return []
        
        return self.users[user_id].get('groupes', [])
    
    def can_access_document(self, user_id: str, document_groups: Union[str, List[str]]) -> bool:
        """
        Vérifie si un utilisateur peut accéder à un document
        
        Args:
            user_id: Identifiant utilisateur
            document_groups: Groupes autorisés pour le document (liste ou string séparé par ' ; ')
        
        Returns:
            True si autorisé
        """
        user_groups = self.get_user_groups(user_id)
        
        if not user_groups:
            return False
        
        # Parser les groupes du document (liste ou chaîne séparée par ';')
        if isinstance(document_groups, list):
            doc_groups = [str(g).strip() for g in document_groups if str(g).strip()]
        else:
            doc_groups = [g.strip() for g in str(document_groups).split(';') if g.strip()]
        
        # Vérifier l'intersection
        return any(ug in doc_groups for ug in user_groups)
    
    def filter_results(self, user_id: str, results: List[Dict]) -> List[Dict]:
        """
        Filtre les résultats selon les droits d'accès
        
        Args:
            user_id: Identifiant utilisateur
            results: Liste de résultats avec 'payload'
        
        Returns:
            Résultats filtrés
        """
        user_groups = self.get_user_groups(user_id)
        
        if not user_groups:
            return []
        
        filtered = []
        
        for result in results:
            payload = result.get('payload', {})
            doc_groups = payload.get('groupes_acces', '')
            
            if self.can_access_document(user_id, doc_groups):
                filtered.append(result)
        
        return filtered
    
    def get_access_filter(self, user_id: str) -> List[str]:
        """
        Retourne les groupes de l'utilisateur pour filtrage Qdrant
        
        Args:
            user_id: Identifiant utilisateur
        
        Returns:
            Liste des groupes pour le filtre
        """
        return self.get_user_groups(user_id)
    
    def get_user_info(self, user_id: str) -> Optional[Dict]:
        """
        Récupère les infos d'un utilisateur
        
        Returns:
            Dict avec nom, groupes, description
        """
        if user_id not in self.users:
            return None
        
        return self.users[user_id]
    
    def list_users(self) -> List[str]:
        """Liste tous les utilisateurs"""
        return list(self.users.keys())
    
    def get_groupe_info(self, groupe_name: str) -> Optional[Dict]:
        """Récupère les infos d'un groupe"""
        return self.groupes.get(groupe_name)
