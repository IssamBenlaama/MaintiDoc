"""Découpage des documents en passages recherchables"""
from typing import List, Dict
import re


class DocumentChunker:
    """Découpe les documents en éléments recherchables"""
    
    def __init__(self, chunk_size: int = 512, overlap: int = 50):
        """
        Args:
            chunk_size: Taille maximale d'un chunk en caractères
            overlap: Chevauchement entre chunks
        """
        self.chunk_size = chunk_size
        self.overlap = overlap
    
    def chunk_by_structure(self, text: str, page_num: int) -> List[Dict]:
        """
        Découpe le texte en respectant la structure (titres, paragraphes)
        
        Returns:
            Liste de chunks avec métadonnées
        """
        chunks = []
        
        # Séparer par doubles retours à la ligne (paragraphes)
        paragraphs = re.split(r'\n\n+', text)
        
        current_chunk = ""
        chunk_id = 1
        
        for para in paragraphs:
            para = para.strip()
            if not para:
                continue
            
            # Si le paragraphe seul dépasse la taille max, le découper
            if len(para) > self.chunk_size:
                # Sauvegarder le chunk en cours
                if current_chunk:
                    chunks.append({
                        'chunk_id': chunk_id,
                        'page': page_num,
                        'text': current_chunk.strip(),
                        'char_count': len(current_chunk)
                    })
                    chunk_id += 1
                    current_chunk = ""
                
                # Découper le paragraphe long
                words = para.split()
                temp_chunk = ""
                
                for word in words:
                    if len(temp_chunk) + len(word) + 1 <= self.chunk_size:
                        temp_chunk += word + " "
                    else:
                        if temp_chunk:
                            chunks.append({
                                'chunk_id': chunk_id,
                                'page': page_num,
                                'text': temp_chunk.strip(),
                                'char_count': len(temp_chunk)
                            })
                            chunk_id += 1
                        
                        # Chevauchement
                        temp_words = temp_chunk.split()
                        overlap_words = temp_words[-self.overlap//10:] if len(temp_words) > self.overlap//10 else []
                        temp_chunk = " ".join(overlap_words) + " " + word + " "
                
                if temp_chunk:
                    current_chunk = temp_chunk
            
            # Ajouter le paragraphe au chunk en cours
            elif len(current_chunk) + len(para) + 2 <= self.chunk_size:
                current_chunk += para + "\n\n"
            else:
                # Sauvegarder le chunk en cours
                if current_chunk:
                    chunks.append({
                        'chunk_id': chunk_id,
                        'page': page_num,
                        'text': current_chunk.strip(),
                        'char_count': len(current_chunk)
                    })
                    chunk_id += 1
                
                # Démarrer nouveau chunk avec chevauchement
                overlap_text = current_chunk[-self.overlap:] if len(current_chunk) > self.overlap else current_chunk
                current_chunk = overlap_text + "\n\n" + para + "\n\n"
        
        # Sauvegarder le dernier chunk
        if current_chunk:
            chunks.append({
                'chunk_id': chunk_id,
                'page': page_num,
                'text': current_chunk.strip(),
                'char_count': len(current_chunk)
            })
        
        return chunks
    
    def identify_tables(self, text: str) -> List[Dict]:
        """
        Identifie les tableaux dans le texte
        
        Returns:
            Liste de tableaux trouvés
        """
        tables = []
        
        # Chercher les lignes avec beaucoup de | ou de tabs
        lines = text.split('\n')
        current_table = []
        table_id = 1
        
        for i, line in enumerate(lines):
            pipe_count = line.count('|')
            tab_count = line.count('\t')
            
            # Heuristique : ligne de tableau
            if pipe_count >= 2 or tab_count >= 2:
                current_table.append(line)
            else:
                # Fin de tableau potentiel
                if len(current_table) >= 3:  # Au moins 3 lignes
                    tables.append({
                        'table_id': table_id,
                        'line_start': i - len(current_table),
                        'line_end': i - 1,
                        'content': '\n'.join(current_table),
                        'row_count': len(current_table)
                    })
                    table_id += 1
                current_table = []
        
        # Dernière table
        if len(current_table) >= 3:
            tables.append({
                'table_id': table_id,
                'line_start': len(lines) - len(current_table),
                'line_end': len(lines) - 1,
                'content': '\n'.join(current_table),
                'row_count': len(current_table)
            })
        
        return tables
    
    def chunk_document(self, pages_data: List[Dict], document_id: str) -> List[Dict]:
        """
        Découpe un document complet en éléments recherchables
        
        Args:
            pages_data: Données extraites du PDF (liste de pages)
            document_id: Identifiant du document
        
        Returns:
            Liste d'éléments avec métadonnées complètes
        """
        elements = []
        
        for page_data in pages_data:
            page_num = page_data['page']
            text = page_data['text']
            
            # Découper en chunks
            chunks = self.chunk_by_structure(text, page_num)
            
            for chunk in chunks:
                element_id = f"{document_id}#p{page_num}#chunk_{chunk['chunk_id']}"
                
                elements.append({
                    'element_uid': element_id,
                    'document_id': document_id,
                    'page': page_num,
                    'element_id': f"chunk_{chunk['chunk_id']}",
                    'element_type': 'passage',
                    'content': chunk['text'],
                    'char_count': chunk['char_count']
                })
            
            # Identifier les tableaux
            tables = self.identify_tables(text)
            
            for table in tables:
                element_id = f"{document_id}#p{page_num}#tableau_{table['table_id']}"
                
                elements.append({
                    'element_uid': element_id,
                    'document_id': document_id,
                    'page': page_num,
                    'element_id': f"tableau_{table['table_id']}",
                    'element_type': 'tableau',
                    'content': table['content'],
                    'row_count': table['row_count']
                })
        
        return elements
