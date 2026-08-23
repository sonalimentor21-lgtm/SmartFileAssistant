import re

def parse_command(user_input: str) -> dict:
    """Parses a user natural language input string into a structured command.
    
    Returns a dict with:
        action: str ('open', 'search', 'show', 'scan', 'organize', 'unknown')
        query: str (optional parameter, like search term or category type)
    """
    text = user_input.strip().lower()
    
    if not text:
        return {"action": "unknown", "query": ""}

    # 1. Action: scan
    if text == "scan" or text == "scan files" or text.startswith("scan "):
        return {"action": "scan"}

    # 2. Action: organize
    if text == "organize" or text == "organize files" or text.startswith("organize "):
        return {"action": "organize"}

    # Action: read
    if text.startswith("read "):
        query = user_input[5:].strip()
        query_lower = query.lower()
        if query_lower.startswith("my "):
            query = query[3:]
        elif query_lower.startswith("the "):
            query = query[4:]
        elif query_lower.startswith("a "):
            query = query[2:]
        return {"action": "read", "query": query.strip()}

    # Action: create
    if text.startswith("create "):
        query = user_input[7:].strip()
        query_lower = query.lower()
        if query_lower.startswith("file "):
            query = query[5:]
        return {"action": "create", "query": query.strip()}

    # 3. Action: open
    if text.startswith("open "):
        query = user_input[5:].strip()
        # Remove common filler words like "my", "the", "a" from search query if they start the query
        query_lower = query.lower()
        if query_lower.startswith("my "):
            query = query[3:]
        elif query_lower.startswith("the "):
            query = query[4:]
        elif query_lower.startswith("a "):
            query = query[2:]
        return {"action": "open", "query": query.strip()}

    # 4. Action: search / find
    if text.startswith("find "):
        query = user_input[5:].strip()
        return {"action": "search", "query": query}
    
    if text.startswith("search "):
        query = user_input[7:].strip()
        return {"action": "search", "query": query}

    # 5. Action: show
    if text.startswith("show "):
        query = user_input[5:].strip()
        return {"action": "show", "query": query}

    # Fallback/heuristic matches
    # e.g. user just types "physics" -> assume search
    # e.g. user types "pdfs" -> assume show pdfs
    categories_keywords = ["images", "pdfs", "documents", "videos", "audio", "archives", "others", "pdf", "image", "document", "video", "archive"]
    if text in categories_keywords:
        return {"action": "show", "query": user_input.strip()}
        
    # If it's a short phrase, treat it as a search query
    return {"action": "search", "query": user_input.strip()}
