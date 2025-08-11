"""Network utilities for ERCOT Crawler."""

import time
from urllib import robotparser
from urllib.parse import urlparse

import requests
from tenacity import retry, stop_after_attempt, wait_fixed, retry_if_exception_type


def build_session(user_agent: str, timeout: int) -> requests.Session:
    """Create a configured requests session."""
    session = requests.Session()
    session.headers.update({"User-Agent": user_agent})
    session.timeout = timeout
    return session


def load_robots_txt(base_url: str) -> robotparser.RobotFileParser:
    """Load and parse robots.txt for the given base URL."""
    parsed = urlparse(base_url)
    robots_url = f"{parsed.scheme}://{parsed.netloc}/robots.txt"
    
    rp = robotparser.RobotFileParser()
    try:
        rp.set_url(robots_url)
        rp.read()
    except Exception:
        # If robots.txt can't be read, default to allowing everything
        pass
    
    return rp


def is_allowed_by_robots(rp: robotparser.RobotFileParser, url: str, user_agent: str) -> bool:
    """Check if URL is allowed by robots.txt."""
    try:
        return rp.can_fetch(user_agent, url)
    except Exception:
        # If checking fails, default to allowing
        return True


def polite_request(session: requests.Session, url: str, delay: float) -> requests.Response:
    """Make a polite HTTP request with delay."""
    time.sleep(delay)
    response = session.get(url, stream=False)
    response.raise_for_status()
    return response


def create_retry_decorator(retries: int):
    """Create a retry decorator with the specified number of attempts."""
    return retry(
        wait=wait_fixed(2),
        stop=stop_after_attempt(retries),
        retry=retry_if_exception_type(requests.RequestException)
    )


def polite_post(session: requests.Session, url: str, data: dict, delay: float) -> requests.Response:
    """Make a polite HTTP POST request with delay."""
    time.sleep(delay)
    response = session.post(url, json=data)
    response.raise_for_status()
    return response


def upload_file(session: requests.Session, url: str, file_path, delay: float, 
                additional_data: dict = None) -> requests.Response:
    """Upload a file via multipart form data with delay."""
    time.sleep(delay)
    
    files = {'file': open(file_path, 'rb')}
    data = additional_data or {}
    
    try:
        response = session.post(url, files=files, data=data)
        response.raise_for_status()
        return response
    finally:
        files['file'].close()


def batch_upload_jsonl_records(session: requests.Session, url: str, records: list, 
                              metadata: dict, delay: float, batch_size: int = 100) -> list:
    """Upload JSONL records in batches to avoid large payloads."""
    responses = []
    total_batches = (len(records) + batch_size - 1) // batch_size
    
    for i in range(0, len(records), batch_size):
        batch = records[i:i + batch_size]
        batch_num = (i // batch_size) + 1
        
        payload = {
            'metadata': {
                **metadata,
                'batch_number': batch_num,
                'total_batches': total_batches,
                'batch_size': len(batch)
            },
            'records': batch
        }
        
        response = polite_post(session, url, payload, delay)
        responses.append(response)
        
        print(f"Uploaded batch {batch_num}/{total_batches} ({len(batch)} records)")
    
    return responses


def check_server_health(session: requests.Session, base_url: str, timeout: int = 10) -> dict:
    """Check server health and return status information."""
    health_endpoints = [
        f"{base_url}/health",
        f"{base_url}/api/health", 
        f"{base_url}/status",
        f"{base_url}/ping"
    ]
    
    for endpoint in health_endpoints:
        try:
            response = session.get(endpoint, timeout=timeout)
            if response.status_code == 200:
                return {
                    'status': 'healthy',
                    'endpoint': endpoint,
                    'response_time': response.elapsed.total_seconds(),
                    'data': response.json() if response.headers.get('content-type', '').startswith('application/json') else response.text
                }
        except Exception:
            continue
    
    return {
        'status': 'unhealthy',
        'endpoint': None,
        'error': 'No health endpoint responded'
    }


def authenticate_session(session: requests.Session, auth_url: str, credentials: dict) -> bool:
    """Authenticate session and store token if successful."""
    try:
        response = session.post(auth_url, json=credentials)
        response.raise_for_status()
        
        auth_data = response.json()
        if 'token' in auth_data:
            session.headers.update({'Authorization': f"Bearer {auth_data['token']}"})
            return True
        elif 'access_token' in auth_data:
            session.headers.update({'Authorization': f"Bearer {auth_data['access_token']}"})
            return True
        
        return False
    except Exception:
        return False
