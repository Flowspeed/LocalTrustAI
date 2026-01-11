"""
HASH UTILITIES - CROSS-PLATFORM SECURITY
This module handles all cryptographic operations.

Why SHA256?
- It's a standard, secure hashing algorithm.
- It's one-way (cannot retrieve original data from hash).
- Collisions (two different inputs producing same hash) are practically impossible.

"Canonical JSON" is critical because:
`{"a": 1, "b": 2}` and `{"b": 2, "a": 1}` are the same data, but would produce
different string hashes without sorting keys. We must ensure identical data ALWAYS
produces the identical hash, regardless of how python prints the dictionary.
"""

import hashlib
import json
from typing import Any, Dict

def sha256_bytes(data: bytes) -> str:
    """Takes raw bytes (e.g., a file) and returns hex string of SHA256."""
    return hashlib.sha256(data).hexdigest()

def canonical_json(obj: Any) -> str:
    """
    Serializes a python object to a JSON string in a STABLE way.
    - separators=(",", ":") removes spaces (compact).
    - sort_keys=True ensures keys are always in alphabetical order.
    """
    return json.dumps(obj, separators=(",", ":"), sort_keys=True, ensure_ascii=False)

def sha256_str(s: str) -> str:
    """Takes a utf-8 string and returns hex string of SHA256."""
    return hashlib.sha256(s.encode("utf-8")).hexdigest()

def ledger_hash(prev_hash: str, payload: Dict[str, Any]) -> str:
    """
    THE BLOCKCHAIN MECHANISM.
    
    Calculates the hash of the current event by binding it to the previous event's hash.
    Hash = SHA256( PreviousHash + CanonicalJSON(CurrentData) )
    
    If anyone changes the 'PreviousHash' in the DB, this calculation will no longer match,
    revealing the tampering immediately.
    """
    # hash(prev + canonical(payload))
    blob = prev_hash + canonical_json(payload)
    return sha256_str(blob)
