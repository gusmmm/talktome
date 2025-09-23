"""
Crossref API integration for academic metadata retrieval.
"""

import requests
import requests_cache
import time
import logging
from typing import Optional, Dict, Any, List
from datetime import datetime
from dataclasses import dataclass, field
import dateparser
from ratelimit import limits, sleep_and_retry

# Configure logging
logger = logging.getLogger(__name__)


@dataclass
class CrossrefMetadata:
    """Structured metadata from Crossref API."""
    doi: str
    title: Optional[str] = None
    authors: Optional[List[str]] = None
    journal: Optional[str] = None
    publisher: Optional[str] = None
    publication_date: Optional[datetime] = None
    volume: Optional[str] = None
    issue: Optional[str] = None
    pages: Optional[str] = None
    abstract: Optional[str] = None
    keywords: Optional[List[str]] = None
    url: Optional[str] = None
    citation_count: Optional[int] = None
    license: Optional[str] = None
    issn: Optional[List[str]] = None
    subject: Optional[List[str]] = None
    type: Optional[str] = None
    language: Optional[str] = None
    
    def __post_init__(self):
        """Initialize default values for lists."""
        if self.authors is None:
            self.authors = []
        if self.keywords is None:
            self.keywords = []
        if self.issn is None:
            self.issn = []
        if self.subject is None:
            self.subject = []


class CrossrefClient:
    """
    Enhanced Crossref API client with caching, rate limiting, and error handling.
    Uses direct HTTP API calls since crossref-commons has limited functionality.
    """
    
    BASE_URL = "https://api.crossref.org/works/"
    
    def __init__(
        self,
        email: Optional[str] = None,
        cache_expire: int = 86400,  # 24 hours
        enable_cache: bool = True,
        requests_per_second: int = 50  # Crossref allows up to 50 requests/second
    ):
        """
        Initialize Crossref client.
        
        Args:
            email: Email for polite API usage (recommended)
            cache_expire: Cache expiration time in seconds
            enable_cache: Whether to enable request caching
            requests_per_second: API rate limit
        """
        self.email = email or "anonymous@example.com"
        self.requests_per_second = requests_per_second
        
        # Setup HTTP session with proper headers
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': f'TalkToMe Academic Research Tool/1.0 (mailto:{self.email})',
            'Accept': 'application/json'
        })
        
        # Setup caching
        if enable_cache:
            requests_cache.install_cache(
                'crossref_cache',
                expire_after=cache_expire,
                backend='sqlite'
            )
            logger.info(f"Crossref cache enabled with {cache_expire}s expiration")
        
        # Statistics
        self.stats = {
            'api_calls': 0,
            'cache_hits': 0,
            'successful_retrievals': 0,
            'failed_retrievals': 0,
            'rate_limit_waits': 0
        }
    
    @sleep_and_retry
    @limits(calls=50, period=1)  # 50 calls per second
    def get_metadata_by_doi(self, doi: str) -> Optional[CrossrefMetadata]:
        """
        Retrieve metadata for a DOI from Crossref API.
        
        Args:
            doi: The DOI to look up
            
        Returns:
            CrossrefMetadata object if found, None otherwise
        """
        if not doi:
            return None
        
        self.stats['api_calls'] += 1
        logger.info(f"Fetching Crossref metadata for DOI: {doi}")
        
        try:
            url = f"{self.BASE_URL}{doi}"
            response = self.session.get(url, timeout=30)
            response.raise_for_status()
            
            data = response.json()
            work = data.get('message', {})
            
            if work:
                metadata = self._parse_crossref_response(work)
                self.stats['successful_retrievals'] += 1
                logger.info(f"Successfully retrieved metadata for: {doi}")
                return metadata
            else:
                logger.warning(f"No metadata found for DOI: {doi}")
                self.stats['failed_retrievals'] += 1
                return None
                
        except requests.exceptions.RequestException as e:
            logger.error(f"Crossref API request error for DOI {doi}: {e}")
            self.stats['failed_retrievals'] += 1
            return None
        except Exception as e:
            logger.error(f"Crossref API error for DOI {doi}: {e}")
            self.stats['failed_retrievals'] += 1
            return None
    
    def _parse_crossref_response(self, work: Dict[str, Any]) -> CrossrefMetadata:
        """
        Parse Crossref API response into structured metadata.
        
        Args:
            work: Raw work data from Crossref API
            
        Returns:
            Parsed CrossrefMetadata object
        """
        # Extract DOI
        doi = work.get('DOI', '')
        
        # Extract title
        titles = work.get('title', [])
        title = titles[0] if titles else None
        
        # Extract authors
        authors = []
        author_list = work.get('author', [])
        for author in author_list:
            given = author.get('given', '')
            family = author.get('family', '')
            if given and family:
                authors.append(f"{given} {family}")
            elif family:
                authors.append(family)
        
        # Extract journal info
        container_title = work.get('container-title', [])
        journal = container_title[0] if container_title else None
        
        # Extract publisher
        publisher = work.get('publisher', None)
        
        # Extract publication date
        pub_date = None
        date_parts = work.get('published-print', {}).get('date-parts')
        if not date_parts:
            date_parts = work.get('published-online', {}).get('date-parts')
        
        if date_parts and len(date_parts) > 0 and len(date_parts[0]) >= 3:
            year, month, day = date_parts[0][:3]
            try:
                pub_date = datetime(year, month, day)
            except (ValueError, TypeError):
                try:
                    pub_date = datetime(year, 1, 1)  # Fallback to year only
                except (ValueError, TypeError):
                    pass
        
        # Extract volume and issue
        volume = work.get('volume', None)
        issue = work.get('issue', None)
        
        # Extract pages
        page = work.get('page', None)
        
        # Extract abstract
        abstract = work.get('abstract', None)
        
        # Extract subjects/keywords
        subjects = work.get('subject', [])
        
        # Extract URL
        url = work.get('URL', None)
        
        # Extract citation count (if available)
        citation_count = work.get('is-referenced-by-count', None)
        
        # Extract license
        licenses = work.get('license', [])
        license_info = licenses[0].get('URL') if licenses else None
        
        # Extract ISSN
        issns = work.get('ISSN', [])
        
        # Extract type
        work_type = work.get('type', None)
        
        # Extract language
        language = work.get('language', None)
        
        return CrossrefMetadata(
            doi=doi,
            title=title,
            authors=authors,
            journal=journal,
            publisher=publisher,
            publication_date=pub_date,
            volume=volume,
            issue=issue,
            pages=page,
            abstract=abstract,
            keywords=subjects,
            url=url,
            citation_count=citation_count,
            license=license_info,
            issn=issns,
            subject=subjects,
            type=work_type,
            language=language
        )
    
    def batch_lookup(self, dois: List[str]) -> Dict[str, Optional[CrossrefMetadata]]:
        """
        Look up multiple DOIs in batch.
        
        Args:
            dois: List of DOIs to look up
            
        Returns:
            Dictionary mapping DOIs to their metadata
        """
        results = {}
        
        for doi in dois:
            # Add small delay between requests to be respectful
            time.sleep(0.1)
            results[doi] = self.get_metadata_by_doi(doi)
        
        return results
    
    def get_stats(self) -> Dict[str, int]:
        """Get API usage statistics."""
        return self.stats.copy()
    
    def reset_stats(self) -> None:
        """Reset usage statistics."""
        self.stats = {
            'api_calls': 0,
            'cache_hits': 0,
            'successful_retrievals': 0,
            'failed_retrievals': 0,
            'rate_limit_waits': 0
        }
    
    def clear_cache(self) -> None:
        """Clear the request cache."""
        if hasattr(requests_cache, 'clear'):
            requests_cache.clear()
            logger.info("Crossref cache cleared")


# Alternative implementation using direct HTTP requests (fallback)
class SimpleCrossrefClient:
    """
    Simple Crossref client using direct HTTP requests as fallback.
    """
    
    BASE_URL = "https://api.crossref.org/works/"
    
    def __init__(self, email: Optional[str] = None):
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': f'TalkToMe/1.0 (mailto:{email or "anonymous@example.com"})'
        })
    
    @sleep_and_retry
    @limits(calls=50, period=1)
    def get_metadata_by_doi(self, doi: str) -> Optional[Dict[str, Any]]:
        """Simple DOI metadata lookup."""
        if not doi:
            return None
            
        url = f"{self.BASE_URL}{doi}"
        
        try:
            response = self.session.get(url, timeout=10)
            response.raise_for_status()
            
            data = response.json()
            return data.get('message', None)
            
        except Exception as e:
            logger.error(f"Simple Crossref lookup failed for {doi}: {e}")
            return None


# Example usage
if __name__ == "__main__":
    # Test the Crossref client
    client = CrossrefClient(email="test@example.com")
    
    # Test with a known DOI
    test_doi = "10.1038/nature12373"
    print(f"Testing Crossref lookup for: {test_doi}")
    
    metadata = client.get_metadata_by_doi(test_doi)
    
    if metadata:
        print("✅ Metadata retrieved successfully!")
        print(f"  Title: {metadata.title}")
        if metadata.authors:
            authors_display = ', '.join(metadata.authors[:3])
            if len(metadata.authors) > 3:
                authors_display += '...'
            print(f"  Authors: {authors_display}")
        print(f"  Journal: {metadata.journal}")
        print(f"  Publisher: {metadata.publisher}")
        print(f"  Publication Date: {metadata.publication_date}")
        print(f"  Citation Count: {metadata.citation_count}")
        print(f"  DOI: {metadata.doi}")
    else:
        print("❌ Failed to retrieve metadata")
    
    # Show stats
    print(f"\nAPI Stats: {client.get_stats()}")