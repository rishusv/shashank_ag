"""
OpenLibrary API Service
Handles fetching book details from OpenLibrary API.
"""
import requests
from typing import Optional, Dict, Any
import logging

logger = logging.getLogger(__name__)

OPENLIBRARY_SEARCH_URL = "https://openlibrary.org/search.json"
OPENLIBRARY_COVERS_URL = "https://covers.openlibrary.org/b/olid"


class OpenLibraryService:
    """Service class for interacting with OpenLibrary API."""
    
    @staticmethod
    def search_books(title: str, limit: int = 10) -> list[Dict[str, Any]]:
        """
        Search for books by title using OpenLibrary API.
        
        Args:
            title: Book title to search for
            limit: Maximum number of results to return
            
        Returns:
            List of book dictionaries with relevant information
        """
        try:
            params = {
                'title': title,
                'limit': limit,
                'fields': 'key,title,author_name,number_of_pages,number_of_pages_median,first_publish_year,publisher,isbn,cover_i'
            }
            
            response = requests.get(OPENLIBRARY_SEARCH_URL, params=params, timeout=10)
            response.raise_for_status()
            
            data = response.json()
            books = []
            
            for doc in data.get('docs', []):
                book_info = OpenLibraryService._parse_book_document(doc)
                if book_info:
                    books.append(book_info)
            
            return books
            
        except requests.RequestException as e:
            logger.error(f"Error fetching from OpenLibrary API: {e}")
            return []
    
    @staticmethod
    def _parse_book_document(doc: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """
        Parse OpenLibrary document into book information.
        
        Args:
            doc: Document from OpenLibrary API response
            
        Returns:
            Parsed book information dictionary
        """
        # Get number of pages (prefer exact count, fallback to median)
        number_of_pages = doc.get('number_of_pages')
        if not number_of_pages:
            number_of_pages = doc.get('number_of_pages_median', 0)
        
        # Get author(s)
        authors = doc.get('author_name', [])
        author = ', '.join(authors) if authors else ''
        
        # Get publisher(s)
        publishers = doc.get('publisher', [])
        publisher = publishers[0] if publishers else ''
        
        # Get ISBN
        isbns = doc.get('isbn', [])
        isbn = isbns[0] if isbns else ''
        
        # Get cover URL
        cover_id = doc.get('cover_i')
        cover_url = f"https://covers.openlibrary.org/b/id/{cover_id}-M.jpg" if cover_id else None
        
        return {
            'title': doc.get('title', 'Unknown Title'),
            'author': author,
            'number_of_pages': number_of_pages or 0,
            'open_library_key': doc.get('key', ''),
            'publisher': publisher,
            'publish_year': doc.get('first_publish_year'),
            'isbn': isbn,
            'cover_url': cover_url,
        }
    
    @staticmethod
    def get_book_by_title(title: str) -> Optional[Dict[str, Any]]:
        """
        Get the first/best matching book for a given title.
        
        Args:
            title: Book title to search for
            
        Returns:
            Book information dictionary or None if not found
        """
        books = OpenLibraryService.search_books(title, limit=1)
        return books[0] if books else None
    
    @staticmethod
    def search_and_select_book(title: str) -> list[Dict[str, Any]]:
        """
        Search for books and return top matches for user selection.
        
        Args:
            title: Book title to search for
            
        Returns:
            List of matching books
        """
        return OpenLibraryService.search_books(title, limit=5)
